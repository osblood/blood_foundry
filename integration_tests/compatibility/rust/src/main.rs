//! Makes, changes and shows repositories with the Rust library: see ../run.sh.
use hero_foundry_core::Repository;
use hero_foundry_core::dedupestor::DedupeStore;
use hero_foundry_core::hash;
use hero_foundry_core::repo::ConflictPolicy;
use hero_foundry_core::repo::bundle::{self, Limits};

mod sync;
mod web;

const LIMITS: Limits = Limits { file_bytes: 45 << 20, unpacked_bytes: 512 << 20 };

type Res<T> = Result<T, Box<dyn std::error::Error>>;

fn main() -> Res<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    match args.as_slice() {
        ["make", path] => make(path),
        ["more", path] => more(path),
        ["show", path] => show(&Repository::open(path)?),
        ["show", path, store] => show(&with_store(Repository::open_rw(path)?, store)?),
        ["rebuild", path] => Ok(Repository::open_rw(path)?.rebuild()?),
        ["branch", path, name, from] => {
            Repository::open_rw(path)?.branches().create(name).from_commit(from).author("ada").execute()?;
            Ok(())
        }
        ["large", path, store] => large(path, store),
        ["edit", path, store] => edit(path, store),
        ["huge", path, store] => huge(path, store),
        ["identity", folder] => {
            println!("{}", hero_foundry_core::sync::SyncIdentity::load_or_create(folder.as_ref())?.fingerprint());
            Ok(())
        }
        ["export", path, store, out] => {
            let (data, _) = bundle::export(&with_store(Repository::open_rw(path)?, store)?, "interop", LIMITS)?;
            Ok(std::fs::write(out, data)?)
        }
        ["import", path, store, from] => {
            // `path` is `.../NAME/db.foundry`, and the folder NAME is made.
            let folder = std::path::Path::new(path).parent().ok_or("no folder")?;
            let name = folder.file_name().and_then(|n| n.to_str()).ok_or("no name")?;
            let store = std::sync::Arc::new(DedupeStore::open(store)?);
            bundle::restore_new(&bundle::unpack(&std::fs::read(from)?, LIMITS)?, folder.parent().ok_or("no folder")?, name, store)?;
            Ok(())
        }
        ["merge", path, store, from] => {
            bundle::merge_into(&with_store(Repository::open_rw(path)?, store)?, &bundle::unpack(&std::fs::read(from)?, LIMITS)?)?;
            Ok(())
        }
        ["sync", path, store, role, may_write, authors, owner] => sync::side(path, store, role, may_write, authors, owner),
        ["web", blood, root, work] => web::run(blood, root, work),
        ["whole", path, store] => {
            let c = hero_foundry_core::repo::completeness::evaluate(&with_store(Repository::open_rw(path)?, store)?).ok_or("no store")?;
            println!("{} {} {:?} {:?} {} {}", c.state().as_str(), c.scope_labels().join(" "), c.unsatisfied_hex(), c.unresolved_files, c.unreadable, c.unowned_present);
            Ok(())
        }
        ["lose", path, store] => lose(path, store),
        ["many", path, store, branch, n] => many(path, store, branch, n.parse()?),
        _ => Err("see ../run.sh".into()),
    }
}

fn with_store(mut r: Repository, store: &str) -> Res<Repository> {
    r.attach_dedupestor(std::sync::Arc::new(DedupeStore::open(store)?))?;
    Ok(r)
}

/// Bytes that do not pack: the same as in ../blood/main.blood.
fn noise(n: usize, seed: u64) -> Vec<u8> {
    let mut x = seed.wrapping_add(0x9e3779b97f4a7c15);
    let mut out = Vec::with_capacity(n + 8);
    while out.len() < n {
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        out.extend_from_slice(&x.to_le_bytes());
    }
    out.truncate(n);
    out
}

/// Lines that pack well.
fn prose(n: usize, seed: u64) -> Vec<u8> {
    let mut out = Vec::with_capacity(n + 32);
    let mut i = seed;
    while out.len() < n {
        out.extend_from_slice(format!("{} and {}\n", i % 7919, i * i % 104729).as_bytes());
        i += 1;
    }
    out.truncate(n);
    out
}

fn large(path: &str, store: &str) -> Res<()> {
    let r = with_store(Repository::init_with_project_code(path, Some("interop"))?, store)?;
    r.commit_builder()
        .initial()
        .message("large")
        .author("ada")
        .file("d/noise", &noise(3_000_000, 1))
        .file("d/prose", &prose(2_000_000, 1))
        .file("edge", &noise(65536, 2))
        .file("over", &noise(65537, 3))
        .file("same", &noise(3_000_000, 1))
        .file("zero", &vec![0; 600_000])
        .execute()?;
    Ok(())
}

fn edit(path: &str, store: &str) -> Res<()> {
    let r = with_store(Repository::open_rw(path)?, store)?;
    let mut noise = r.files().on_branch("trunk").read("d/noise")?;
    noise[1_500_000] ^= 1;
    let mut prose = b"first\n".to_vec();
    prose.extend(r.files().on_branch("trunk").read("d/prose")?);
    r.fs().modify().on_branch("trunk")?.author("bob").message("edit").write("d/noise", &noise).write("d/prose", &prose).write("over", b"small now").execute()?;
    Ok(())
}

/// So many blocks that their list is large as well.
fn huge(path: &str, store: &str) -> Res<()> {
    let r = with_store(Repository::init_with_project_code(path, Some("interop"))?, store)?;
    let mut data = vec![0; 420_000_000];
    data.extend(noise(1_000_000, 7));
    r.commit_builder().initial().message("huge").author("ada").file("huge", &data).execute()?;
    Ok(())
}

/// Blocks that no commit has.
fn lose(path: &str, store: &str) -> Res<()> {
    let r = Repository::open_rw(path)?;
    let store = DedupeStore::open(store)?;
    let source = store.attach_checkout(&r, store.repo_id(&r.dedup_urls()?)?)?;
    store.put_file("lost", &noise(1_000_000, 99), &source)?;
    Ok(())
}

fn many(path: &str, store: &str, branch: &str, n: u64) -> Res<()> {
    let r = with_store(Repository::open_rw(path)?, store)?;
    for i in 0..n {
        let mut m = r.fs().modify().on_branch(branch)?.author(branch).message(&format!("{branch} {i}")).write(&format!("{branch}/{}", i % 10), format!("{i}").as_bytes());
        if i % 5 == 0 {
            m = m.write(&format!("{branch}/large"), &noise(150_000, i));
        }
        m.execute()?;
        println!("{i}");
    }
    Ok(())
}

fn make(path: &str) -> Res<()> {
    let r = Repository::init_with_project_code(path, Some("interop"))?;
    let raw: Vec<u8> = (0..=255).cycle().take(5000).collect();
    let one = r
        .commit_builder()
        .initial()
        .message("first one\nof \\ two lines")
        .author("ada l")
        .file("a b.txt", b"1\n2\n3\n4\n5\n")
        .file("d/raw", &raw)
        .file("empty", b"")
        .execute()?;
    r.branches().create("side").from_commit(&one).author("bob").execute()?;
    r.fs().modify().on_branch("side")?.author("bob").message("side").write("a b.txt", b"1\n2\n3\n4\nside\n").write("s", b"s").execute()?;
    r.fs().modify().on_branch("trunk")?.author("ada").message("trunk").write("a b.txt", b"trunk\n2\n3\n4\n5\n").execute()?;
    r.tags().create("v1").at_commit(&one).author("ada").execute()?;
    r.merge().from("side").into("trunk").author("ada").conflict_policy(ConflictPolicy::Fail).execute()?;
    Ok(())
}

fn more(path: &str) -> Res<()> {
    let r = Repository::open_rw(path)?;
    r.fs().modify().on_branch("trunk")?.author("rust").message("more").write("more/rust", b"r").delete_file("empty").execute()?;
    r.fs().modify().on_branch("side")?.author("rust").message("more").write("s", b"rust").execute()?;
    r.tags().create("rust").at_branch("trunk").author("rust").execute()?;
    r.merge().from("side").into("trunk").author("rust").conflict_policy(ConflictPolicy::Fail).execute()?;
    Ok(())
}

fn show(r: &Repository) -> Res<()> {
    println!("project {}", r.project_code()?);
    let mut branches = r.branches().list()?;
    branches.sort();
    for b in branches {
        println!("branch {b} {}", r.branches().get(&b)?.tip()?.hash);
    }
    let mut tags = r.tags().list()?;
    tags.sort();
    for t in tags {
        println!("tag {t} {}", r.tags().get(&t)?.commit_hash()?);
    }
    for c in r.history().recent(100_000)? {
        println!("commit {} {} {} {} {} {}", c.hash, c.timestamp, c.user, c.comment.replace('\n', "|"), c.branch.unwrap_or_default(), c.parents.join(","));
        let mut files = r.files().at_commit(&c.hash).list()?;
        files.sort_by(|a, b| a.name.cmp(&b.name));
        for f in files {
            let data = r.files().at_commit(&c.hash).read(&f.name)?;
            println!("  {} {} {} {}", f.name, hash::sha3_256_hex(&data), f.permissions.unwrap_or_default(), r.files().at_commit(&c.hash).size(&f.name)?);
        }
    }
    Ok(())
}
