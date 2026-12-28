//! `foundry_interop make|more|show PATH`: see ../run.sh.
use hero_foundry_core::Repository;
use hero_foundry_core::hash;
use hero_foundry_core::repo::ConflictPolicy;

type Res<T> = Result<T, Box<dyn std::error::Error>>;

fn main() -> Res<()> {
    let args: Vec<String> = std::env::args().collect();
    let [_, what, path] = args.as_slice() else {
        return Err("usage: foundry_interop make|more|show PATH".into());
    };
    match what.as_str() {
        "make" => make(path),
        "more" => more(path),
        "show" => show(path),
        _ => Err("make, more or show".into()),
    }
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

fn show(path: &str) -> Res<()> {
    let r = Repository::open(path)?;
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
    for c in r.history().recent(1000)? {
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
