//! One side of a sync, with the other side at stdin and stdout: each message is its length, its
//! kind and its bytes. What came of it goes to stderr, in the words of ../../blood/sync.blood.
use std::io::{Read, Write};
use std::sync::Arc;

use hero_foundry_core::dedupestor::DedupeStore;
use hero_foundry_core::error::{HeroFoundryError, Result};
use hero_foundry_core::sync::envelope::{LogicalMessage, MsgKind};
use hero_foundry_core::sync::session::{SessionContext, SessionRole, SessionTransport, run_session};
use hero_foundry_core::sync::{BlobSync, BlobSyncOpts, SyncOutcome, WireLimits};
use tokio::sync::mpsc::{UnboundedReceiver, unbounded_channel};

struct Pipe(UnboundedReceiver<LogicalMessage>);

impl SessionTransport for Pipe {
    async fn send(&mut self, kind: MsgKind, payload: Vec<u8>) -> Result<()> {
        let mut out = std::io::stdout().lock();
        out.write_all(&(payload.len() as u32).to_be_bytes())?;
        out.write_all(&[kind as u8])?;
        out.write_all(&payload)?;
        Ok(out.flush()?)
    }
    async fn recv(&mut self) -> Result<LogicalMessage> {
        self.0.recv().await.ok_or_else(|| HeroFoundryError::SyncError("the other side is gone".into()))
    }
}

/// Reads on while this side writes, so that neither waits for the other.
fn read_all(tx: tokio::sync::mpsc::UnboundedSender<LogicalMessage>) {
    let mut from = std::io::stdin().lock();
    let mut head = [0u8; 5];
    while from.read_exact(&mut head).is_ok() {
        let mut bytes = vec![0; u32::from_be_bytes([head[0], head[1], head[2], head[3]]) as usize];
        if from.read_exact(&mut bytes).is_err() {
            return;
        }
        let Ok(kind) = MsgKind::from_wire(head[4]) else { return };
        if tx.send(LogicalMessage { kind, bytes }).is_err() {
            return;
        }
    }
}

/// `authors`: `any`, or who may be the author of what comes in, with commas; `none` is nobody.
pub fn side(path: &str, store: &str, role: &str, may_write: &str, authors: &str, owner: &str) -> crate::Res<()> {
    let store = Arc::new(DedupeStore::open(store)?);
    let mut repo = hero_foundry_core::Repository::open_rw(path)?;
    repo.attach_dedupestor(store.clone())?;
    let opts = BlobSyncOpts::new(Some(BlobSync::for_repo(store, &repo)?), None);
    let authors: Option<Vec<String>> = match authors {
        "any" => None,
        "none" => Some(vec![]),
        a => Some(a.split(',').map(str::to_string).collect()),
    };
    let ctx = SessionContext {
        repo: &repo,
        opts: &opts,
        limits: WireLimits::default(),
        peer_fingerprint: "test",
        peer_may_write: may_write == "yes",
        peer_authors: authors.as_deref(),
        peer_is_share_owner: owner == "yes",
        role: if role == "asks" { SessionRole::Initiator } else { SessionRole::Responder },
        inactivity_timeout: std::time::Duration::from_secs(20),
    };
    let (tx, rx) = unbounded_channel();
    std::thread::spawn(move || read_all(tx));
    let told = tokio::runtime::Runtime::new()?.block_on(run_session(&mut Pipe(rx), ctx, |_| {}));
    match told {
        Ok(s) => {
            let outcome = match s.outcome {
                SyncOutcome::Validated => "validated",
                SyncOutcome::Incomplete => "incomplete",
                SyncOutcome::Unverified => "unverified",
                SyncOutcome::DegradedLegacy => "?",
            };
            eprintln!("{outcome}: files {} {}, blocks {} {}", s.artifacts_sent, s.artifacts_received, s.blobs_sent, s.blobs_received);
            eprintln!("heads {:?}", s.peer_heads.iter().map(|(n, h)| format!("{n} {h}")).collect::<Vec<_>>().join(", "));
            eprintln!("declined {} {:?}", s.writes_declined, s.writes_declined_reason.unwrap_or_default());
        }
        Err(e) => eprintln!("error: sync failed: {e}"),
    }
    Ok(())
}
