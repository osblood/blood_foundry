//! Web sync: the client of Rust against the foundry of Blood, which this starts as its child. They
//! speak over pipes, and what goes through them can be lost, come twice or in another order.
//! Each message is two lengths, the topic and the bytes.
use std::collections::{BTreeMap, VecDeque};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use hero_foundry_websync::bus::{BusFuture, Inbound, WebSyncBus};
use hero_foundry_websync::client::{ClientConflictPolicy, ClientSyncDirection as Way, ClientSyncRequest, WebSyncClient};
use hero_foundry_websync::proto::{MsgKind, WebSyncEnvelope};
use hero_foundry_websync::stream::StreamTiming;

const MIB: usize = 1 << 20;

#[derive(Default)]
struct Came {
    waiting: VecDeque<Vec<u8>>,
    blocks: usize,
    count: usize,
}

struct Pipes {
    to: Mutex<ChildStdin>,
    came: Arc<Mutex<Came>>,
    /// Lose every 7th message each way, bring every 5th twice, and turn pairs round.
    bad: bool,
    /// After so many blocks of files nothing goes through any more.
    cut: Option<usize>,
    sent: Mutex<(usize, usize, Option<Vec<u8>>)>,
}

impl Pipes {
    fn put(&self, topic: &str, m: &[u8]) -> Result<(), String> {
        let mut to = self.to.lock().unwrap();
        let mut out = ((topic.len() + m.len()) as u32).to_be_bytes().to_vec();
        out.extend((topic.len() as u32).to_be_bytes());
        out.extend(topic.as_bytes());
        out.extend(m);
        to.write_all(&out).and_then(|_| to.flush()).map_err(|e| e.to_string())
    }
}

fn is_block(m: &[u8]) -> bool {
    WebSyncEnvelope::decode(m).is_ok_and(|(e, _)| e.msg_kind == MsgKind::FileBlock)
}

impl WebSyncBus for Pipes {
    fn publish<'a>(&'a self, _: &'a str, topic: &'a str, m: &'a [u8]) -> BusFuture<'a, ()> {
        Box::pin(async move {
            let mut s = self.sent.lock().unwrap();
            s.0 += 1;
            s.1 += is_block(m) as usize;
            if self.cut.is_some_and(|n| s.1 > n) || (self.bad && s.0 % 7 == 0) {
                return Ok(());
            }
            if self.bad && s.0 % 4 == 0 && s.2.is_none() {
                s.2 = Some(m.to_vec());
                return Ok(());
            }
            self.put(topic, m)?;
            if self.bad && s.0 % 5 == 0 {
                self.put(topic, m)?;
            }
            if let Some(late) = s.2.take() {
                self.put(topic, &late)?;
            }
            Ok(())
        })
    }
    fn next<'a>(&'a self, _: &'a str, wait: Duration) -> BusFuture<'a, Option<Inbound>> {
        Box::pin(async move {
            let end = std::time::Instant::now() + wait;
            loop {
                {
                    let mut c = self.came.lock().unwrap();
                    if let Some(m) = c.waiting.pop_front() {
                        c.count += 1;
                        c.blocks += is_block(&m) as usize;
                        if self.cut.is_some_and(|n| c.blocks > n) || (self.bad && c.count % 7 == 0) {
                            continue;
                        }
                        if self.bad && c.count % 4 == 0 && !c.waiting.is_empty() {
                            c.waiting.insert(1, m);
                            continue;
                        }
                        if self.bad && c.count % 5 == 0 {
                            c.waiting.push_back(m.clone());
                        }
                        return Ok(Some(Inbound { source_pubkey: "f".repeat(64), payload: m }));
                    }
                }
                if std::time::Instant::now() >= end {
                    return Ok(None);
                }
                tokio::time::sleep(Duration::from_millis(1)).await;
            }
        })
    }
}

/// The program of Blood, with the pipes to it.
fn start(blood: &str, root: &str, limit: &str, bad: bool, cut: Option<usize>) -> (Child, Arc<Pipes>) {
    let mut child = Command::new(blood).args(["web", root, limit]).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().expect("the program of Blood");
    let (to, mut from) = (child.stdin.take().unwrap(), child.stdout.take().unwrap());
    let came = Arc::new(Mutex::new(Came::default()));
    let there = came.clone();
    std::thread::spawn(move || {
        let mut n = [0u8; 4];
        while from.read_exact(&mut n).is_ok() {
            let mut m = vec![0; u32::from_be_bytes(n) as usize];
            if from.read_exact(&mut m).is_err() {
                return;
            }
            there.lock().unwrap().waiting.push_back(m);
        }
    });
    (child, Arc::new(Pipes { to: Mutex::new(to), came, bad, cut, sent: Mutex::new((0, 0, None)) }))
}

fn noise(len: usize, seed: u64) -> Vec<u8> {
    let mut x = seed.wrapping_mul(0x9e37_79b9_7f4a_7c15) | 1;
    let mut out = Vec::with_capacity(len + 8);
    while out.len() < len {
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        out.extend(x.to_le_bytes());
    }
    out.truncate(len);
    out
}

fn files(at: &Path) -> BTreeMap<String, Vec<u8>> {
    fn walk(top: &Path, at: &Path, out: &mut BTreeMap<String, Vec<u8>>) {
        for e in std::fs::read_dir(at).unwrap().map(|e| e.unwrap().path()) {
            let name = e.strip_prefix(top).unwrap().to_str().unwrap().to_string();
            if name.starts_with(".websync") {
            } else if e.is_dir() {
                walk(top, &e, out)
            } else {
                out.insert(name, std::fs::read(&e).unwrap());
            }
        }
    }
    let mut out = BTreeMap::new();
    walk(at, at, &mut out);
    out
}

fn ask(at: &Path, way: Way) -> ClientSyncRequest {
    ClientSyncRequest {
        foundry_pubkey: "f".repeat(64),
        repo_name: "r".into(),
        branch: String::new(),
        rel_path: String::new(),
        local_path: at.to_path_buf(),
        direction: way,
        commit: true,
        commit_message: Some("from Rust".into()),
        expected_head: None,
        delete_extra: false,
        dry_run: false,
        conflict_policy: ClientConflictPolicy::Fail,
        compression_level: 3,
        includes: vec![],
        excludes: vec![],
    }
}

/// `row`: with the stream, as clients of today; without, as those of before.
fn client(bus: &Arc<Pipes>, row: bool) -> WebSyncClient<Pipes> {
    let t = StreamTiming {
        window: if row { 16 } else { 0 },
        ack_delay: Duration::from_millis(10),
        gap: Duration::from_millis(40),
        resend: Duration::from_millis(80),
        max_wait: Duration::from_millis(400),
        keepalive: Duration::from_millis(100),
        ..StreamTiming::default()
    };
    WebSyncClient::new(bus.clone(), "interop").with_timing(t).with_topic("foundry.websync.blood").with_timeout(Duration::from_secs(10))
}

macro_rules! must {
    ($ok:expr, $($why:tt)*) => { if !$ok { return Err(format!($($why)*).into()); } };
}

/// `root` holds the repository `r`; all else is made below `work`.
pub fn run(blood: &str, root: &str, work: &str) -> crate::Res<()> {
    let rt = tokio::runtime::Runtime::new()?;
    let (one, two) = (PathBuf::from(work).join("one"), PathBuf::from(work).join("two"));
    std::fs::create_dir_all(one.join("sub/deep é"))?;
    std::fs::create_dir_all(&two)?;
    let big = noise(9 * MIB + 17, 1);
    std::fs::write(one.join("big.bin"), &big)?;
    std::fs::write(one.join("empty"), b"")?;
    std::fs::write(one.join("sub/deep é/long.txt"), "a line that packs well\n".repeat(100_000))?;
    for i in 0..60u64 {
        std::fs::write(one.join(format!("sub/{i}.bin")), noise(i as usize * 97, i + 2))?;
    }

    rt.block_on(async {
        // What is lost on the way changes nothing.
        let (mut child, bus) = start(blood, root, "0", true, None);
        let c = client(&bus, true);
        let told = c.sync(&ask(&one, Way::Push)).await?;
        must!(told.files_pushed + told.files_unchanged == 63 && told.committed, "a push over a bad bus: {told:?}");
        let told = c.sync(&ask(&two, Way::Pull)).await?;
        let (a, b) = (files(&one), files(&two));
        must!(a.iter().all(|(n, d)| b.get(n) == Some(d)), "what was pushed is not what was pulled");
        println!("same: {} files pushed and {} pulled over a bus that loses messages", a.len(), told.files_pulled);
        child.kill()?;

        let (mut child, bus) = start(blood, root, "0", false, None);
        let c = client(&bus, true);
        let repos = c.remote_list_repos(&"f".repeat(64)).await?;
        must!(repos.len() == 1 && repos[0].repo_name == "r" && repos[0].mode == "read_write" && repos[0].branches[0].last_commit_summary == "from Rust", "the list: {repos:?}");
        let tree = c.remote_list_tree(&"f".repeat(64), "r", None, "sub", false).await?;
        must!(tree.len() == 61 && tree[0].is_dir && tree[0].rel_path == "sub/deep é", "the tree: {tree:?}");
        let head = repos[0].branches[0].head_commit.clone();

        // Of a large file only what changed.
        let mut v2 = big.clone();
        v2[5 * MIB] ^= 1;
        v2.extend(b"longer");
        std::fs::write(one.join("big.bin"), &v2)?;
        let up = c.sync(&ask(&one, Way::Push)).await?;
        let down = c.sync(&ask(&two, Way::Pull)).await?;
        must!(std::fs::read(two.join("big.bin"))? == v2 && up.bytes_wire < MIB as u64 && down.bytes_wire < MIB as u64, "only what changed: {} up, {} down", up.bytes_wire, down.bytes_wire);
        println!("same: a change in 9 MB takes {} KB up and {} KB down", up.bytes_wire / 1024, down.bytes_wire / 1024);

        // Somebody was first.
        std::fs::write(one.join("empty"), b"no more")?;
        let mut late = ask(&one, Way::Push);
        late.expected_head = Some(head);
        let e = c.sync(&late).await.err().unwrap_or_default();
        must!(e.contains("head changed"), "a push on an old commit: {e:?}");

        // Both ways, and what one takes away.
        std::fs::write(two.join("new"), b"new")?;
        let mut both = ask(&two, Way::TwoWay);
        both.delete_extra = true;
        c.sync(&ask(&one, Way::Push)).await?;
        std::fs::remove_file(two.join("sub/7.bin"))?;
        let told = c.sync(&both).await?;
        let mut all = ask(&one, Way::Pull);
        all.delete_extra = true;
        c.sync(&all).await?;
        must!(files(&one) == files(&two) && std::fs::read(two.join("empty"))? == b"no more" && !one.join("sub/7.bin").exists(), "both ways: {told:?}");
        std::fs::write(one.join("new"), b"one")?;
        c.sync(&ask(&one, Way::Push)).await?;
        std::fs::write(two.join("new"), b"two")?;
        let told = c.sync(&ask(&two, Way::TwoWay)).await;
        must!(match &told { Ok(t) => !t.conflicts.is_empty(), Err(e) => e.contains("conflict") }, "a file that both changed: {told:?}");
        println!("same: both ways, a conflict, and a push that came late");

        // A client from before the stream.
        let old = client(&bus, false);
        std::fs::write(one.join("old.bin"), noise(3 * MIB, 99))?;
        old.sync(&ask(&one, Way::Push)).await?;
        std::fs::remove_file(two.join("new"))?;
        old.sync(&ask(&two, Way::Pull)).await?;
        must!(files(&one) == files(&two), "a client from before the stream");
        println!("same: a client without the stream");
        let mut inside = ask(&one, Way::Push);
        inside.rel_path = ".foundry".into();
        let e = c.sync(&inside).await.err().unwrap_or_default();
        must!(!e.is_empty(), "a push into .foundry was taken");
        child.kill()?;

        // Cut off in the middle, it goes on where it stopped: a pull, and a push to the same server.
        let (mut child, bus) = start(blood, root, "0", false, Some(5));
        let three = PathBuf::from(work).join("three");
        let e = client(&bus, true).sync(&ask(&three, Way::Pull)).await;
        must!(e.is_err(), "a pull that was cut off: {e:?}");
        child.kill()?;
        std::fs::write(one.join("more.bin"), noise(10 * MIB, 77))?;
        let (mut child, bus) = start(blood, root, "0", false, None);
        let mut pull = ask(&three, Way::Pull);
        let told = client(&bus, true).sync(&pull).await?;
        pull.direction = Way::Push;
        must!(files(&three).len() == files(&one).len() - 1, "after a pull that was cut off");
        println!("same: a pull that was cut off took {} KB more", told.bytes_wire / 1024);
        let Pipes { to, came, .. } = Arc::try_unwrap(bus).map_err(|_| "the bus is in use")?;
        came.lock().unwrap().blocks = 0;
        let cut = Arc::new(Pipes { to, came, bad: false, cut: Some(6), sent: Mutex::new((0, 0, None)) });
        let e = client(&cut, true).sync(&ask(&one, Way::Push)).await;
        must!(e.is_err(), "a push that was cut off: {e:?}");
        let Pipes { to, came, .. } = Arc::try_unwrap(cut).map_err(|_| "the bus is in use")?;
        let bus = Arc::new(Pipes { to, came, bad: false, cut: None, sent: Mutex::new((0, 0, None)) });
        let told = client(&bus, true).sync(&ask(&one, Way::Push)).await?;
        must!(told.committed && told.bytes_wire < 7 * MIB as u64, "a push that went on: {told:?}");
        println!("same: a push that was cut off took {} KB more", told.bytes_wire / 1024);
        child.kill()?;

        let (mut child, bus) = start(blood, root, "1000", false, None);
        std::fs::write(one.join("empty"), vec![1; 2000])?;
        let e = client(&bus, true).sync(&ask(&one, Way::Push)).await.err().unwrap_or_default();
        must!(e.contains("limit of 1000"), "a push over the limit: {e:?}");
        child.kill()?;
        Ok(())
    })
}
