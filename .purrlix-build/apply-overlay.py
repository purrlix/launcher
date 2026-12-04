"""Verify the Purrlix overlay and apply only worktree changes to this CI checkout."""
from pathlib import Path
import hashlib, json, re, subprocess
here = Path(__file__).resolve().parent
root = here.parent
m = json.loads((here / 'manifest.json').read_text())
assert all(re.fullmatch(r'[0-9a-f]{40}', m[key]) for key in ('base','source'))
head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
if head != m['base']:
    parent = subprocess.check_output(['git','rev-parse','HEAD^^^^^^^^^^^^^^^^^^'],cwd=root,text=True).strip()
    if parent != m['base']:
        raise SystemExit('Unexpected Purrlix base commit')
parts = sorted(p for p in here.iterdir() if re.fullmatch(r'part-[0-9]{3}',p.name))
assert parts and [p.name for p in parts] == [f'part-{i:03}' for i in range(len(parts))]
pack = b''.join(p.read_bytes() for p in parts)
if len(pack) != m['size'] or hashlib.sha256(pack).hexdigest() != m['sha256']:
    raise SystemExit('Purrlix source overlay checksum mismatch')
subprocess.run(['git','index-pack','--stdin','--fix-thin'],input=pack,cwd=root,check=True)
parents = subprocess.check_output(['git','show','-s','--format=%P',m['source']],cwd=root,text=True).strip()
if parents != m['base']:
    raise SystemExit('Unexpected source-overlay parent')
subprocess.run(['git','restore',f"--source={m['source']}",'--worktree','--','.',':(exclude).github/workflows/',':(exclude).purrlix-build/'],cwd=root,check=True)

patch = here / 'mods.patch'
subprocess.run(['git','apply','--check',str(patch)],cwd=root,check=True)
subprocess.run(['git','apply',str(patch)],cwd=root,check=True)

patch = here / 'hud.patch'
subprocess.run(['git','apply','--check',str(patch)],cwd=root,check=True)
subprocess.run(['git','apply',str(patch)],cwd=root,check=True)
jar = here / 'Purrlix-Client-Fabric-1.21.11.jar'
data = jar.read_bytes()
if hashlib.sha256(data).hexdigest() != 'e416af77f146b15e51e743db002282161c46b35c95393ba2759825cce0234191':
    raise SystemExit('Unexpected Purrlix HUD binary checksum')
resources = root / 'src-tauri' / 'resources'
resources.mkdir(parents=True,exist_ok=True)
(resources / jar.name).write_bytes(data)

patch = here / 'discord.patch'
subprocess.run(['git','apply','--check',str(patch)],cwd=root,check=True)
subprocess.run(['git','apply',str(patch)],cwd=root,check=True)

patch = here / 'wardrobe.patch'
subprocess.run(['git','apply','--check',str(patch)],cwd=root,check=True)
subprocess.run(['git','apply',str(patch)],cwd=root,check=True)
cape = here / 'purrlix-pink.png'
dst = root / 'public' / 'capes' / cape.name
dst.parent.mkdir(parents=True,exist_ok=True)
dst.write_bytes(cape.read_bytes())

# The reconnect payload initializes every Presence field explicitly.
discord = root / 'src-tauri' / 'src' / 'discord.rs'
pattern = rb'(?m)^([ \t]+)(state: "Purrlix Launcher"\.into\(\),)(\r?\n)([ \t]*\};)'
def complete_presence(match):
    indent, state, eol, closing = match.groups()
    return indent + state + eol + indent + b'playing: false,' + eol + closing
source = discord.read_bytes()
source, count = re.subn(pattern, complete_presence, source)
if count != 1:
    raise SystemExit('Unexpected Discord reconnect initializer')
discord.write_bytes(source)

# Windows UX update: applied after the previously verified wardrobe build.
polish = here / 'lobby-polish.patch'
subprocess.run(['git','apply','--ignore-space-change','--check',str(polish)],cwd=root,check=True)
subprocess.run(['git','apply','--ignore-space-change',str(polish)],cwd=root,check=True)

# Apply only the verified, bundled Fabric releases.
import tarfile
fixed = here / 'fabric-matrix.patch'
subprocess.run(['git','apply','--ignore-space-change','--check',str(fixed)],cwd=root,check=True)
subprocess.run(['git','apply','--ignore-space-change',str(fixed)],cwd=root,check=True)
expected = {'Purrlix-Client-Fabric-1.21.11.jar': '3d58979b7465076faa8cf55d295a2914032cc3b017e193ca48ac053a4f3d00ee', 'Purrlix-Client-Fabric-1.21.10.jar': 'a0cd7df5aedd708a26a2cedef45d6af1b775cd3ca6972d40cc9e18a3a165c9d4', 'Purrlix-Client-Fabric-1.21.9.jar': '4de03110de2687992ccdfce42b22aff1168e2309ba55bb16102c9b619f6c8221', 'Purrlix-Client-Fabric-1.21.8.jar': '7f03fa3cb8fc6686bd0b46ccae68a67f35dfb9b41dfd884ce1a024601e435442', 'Purrlix-Client-Fabric-1.21.7.jar': '256b7ecb8a4268d8955cbd57dcb4316cd43cc5625fbce2399baace3243e28a26', 'Purrlix-Client-Fabric-1.21.6.jar': '5bfb467763038180f5faa44a7dd25e543a509fdd65a5409d965040b35f1836f5', 'Purrlix-Client-Fabric-1.21.5.jar': 'b75ab4fcb55171c7a4cd3207447cd90e192d5d7fa31cbf45ba234259676fbd6c', 'Purrlix-Client-Fabric-1.21.4.jar': '8c152225c40ffab64acfe6f804c353388ab15ffaa6dcab769eee7ff3edfec9b4', 'Purrlix-Client-Fabric-1.21.3.jar': 'e0ff4e41a15ef71865c159925e988311b89915b8f705741be94d98b86ca209a6', 'Purrlix-Client-Fabric-1.21.2.jar': '4cc96e808d84e314a30c46550ad086795507eac75e8fa0d8090f7f5961a695fb', 'Purrlix-Client-Fabric-1.21.1.jar': '932a49cffd8d9fc59b11ed174ca01c47c930eb13a54e50d9e31872aacc8c8318', 'Purrlix-Client-Fabric-1.21.jar': '4c7488c387f65beeccf2c265859f7b313cae351904137f8b37f658cda48d508c'}
matrix = json.loads((root/'src'/'lib'/'purrlixFabricBundles.json').read_text(encoding='utf-8'))
assert set(expected) == {f"Purrlix-Client-Fabric-{r['minecraft']}.jar" for r in matrix}
with tarfile.open(here/'purrlix-fabric-matrix.tar.xz','r:xz') as archive:
    members=archive.getmembers()
    if len(members)!=len(expected) or set(archive.getnames())!=set(expected):
        raise SystemExit('Unexpected Purrlix Fabric archive members')
    for item in members:
        if not item.isfile() or item.name not in expected or item.size > 2000000:
            raise SystemExit('Unexpected Purrlix Fabric archive entry')
        data=archive.extractfile(item).read()
        if hashlib.sha256(data).hexdigest() != expected[item.name]:
            raise SystemExit(f'Purrlix Fabric binary checksum mismatch: {item.name}')
        (resources / item.name).write_bytes(data)


# Purrlix-only desktop navigation, local free cosmetics and server organizer.
desktop = here / 'servers-free-wardrobe.patch'
if hashlib.sha256(desktop.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != 'd624431fee6e994eba7850bbb411e3b087808a4f21261f4817cc7ede358e6d32':
    raise SystemExit('Unexpected Purrlix desktop update checksum')
subprocess.run(['git','apply','--ignore-space-change','--check',str(desktop)],cwd=root,check=True)
subprocess.run(['git','apply','--ignore-space-change',str(desktop)],cwd=root,check=True)
brand = (here / 'purrlix-brand.png').read_bytes()
if hashlib.sha256(brand).hexdigest() != '0858b84341c449d80b6f89973a41402f718e8f0b9f5d012de007b358b675714b':
    raise SystemExit('Unexpected Purrlix brand artwork checksum')
(root / 'public' / 'purrlix-brand.png').write_bytes(brand)


# Install the user-selected private client locally; no private archive lives in this repository.
client = here / 'private-client-setup.patch'
if hashlib.sha256(client.read_bytes().replace(b'\r\n',b'\n')).hexdigest() != 'a66eb61071b81b261390ba536d853c5eb05dc2371769cc01df3237b9169ff508':
    raise SystemExit('Unexpected private client launcher patch checksum')
subprocess.run(['git','apply','--ignore-space-change','--check',str(client)],cwd=root,check=True)
subprocess.run(['git','apply','--ignore-space-change',str(client)],cwd=root,check=True)

# Add safe defaults for fresh Fabric builds and restore only the login characters.
perf = here / 'fabric-auto-mods-login.patch'
if hashlib.sha256(perf.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != '45e17c0453ba586e4dae4c92ce55f0c85665d76a8f3a5296ffbd269a012901b6':
    raise SystemExit('Unexpected Fabric auto-mod and login patch checksum')
subprocess.run(['git','apply','--ignore-space-change','--check',str(perf)],cwd=root,check=True)
subprocess.run(['git','apply','--ignore-space-change',str(perf)],cwd=root,check=True)

servers = here / 'server-button-style.patch'
if hashlib.sha256(servers.read_bytes().replace(b'\r\n',b'\n')).hexdigest() != '45375798bd70780ef05e7529fcf99d0589ae1e9e00ab3cc34a41ed214c8a211f':
    raise SystemExit('Unexpected Servers card style patch checksum')
subprocess.run(['git','apply','--ignore-space-change','--check',str(servers)],cwd=root,check=True)
subprocess.run(['git','apply','--ignore-space-change',str(servers)],cwd=root,check=True)

capes = here / 'local-cape-upload.patch'
if hashlib.sha256(capes.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != '1803d6994808d356592763333b38ff4e035644c9757f905e6abdf9fe2c6a5d2d':
    raise SystemExit('Unexpected local cape import patch checksum')
subprocess.run(['git','apply','--ignore-space-change','--check',str(capes)],cwd=root,check=True)
subprocess.run(['git','apply','--ignore-space-change',str(capes)],cwd=root,check=True)

# Rebrand only launcher-produced pack metadata, leaving third-party mods intact.
pack_export = root / 'src-tauri/src/engine/profiles/export.rs'
pack_bytes = pack_export.read_bytes()
eol = b'\r\n' if b'\r\n' in pack_bytes else b'\n'
pack_source = pack_bytes.decode('utf-8').replace('\r\n', '\n')
edits = json.loads("[[\"/// `millida.json` beside the index: other launchers ignore an unknown root file.\",\"/// `purrlix.json` beside the index: other launchers ignore an unknown root file.\"],[\"pub const AUTHOR_META_FILE: &str = \\\"millida.json\\\";\",\"pub const AUTHOR_META_FILE: &str = \\\"purrlix.json\\\";\\nconst LEGACY_AUTHOR_META_FILE: &str = \\\"millida.json\\\";\"],[\"/// Reads `millida.json` from an unpacked archive; a missing or broken file means no wishes.\\npub(crate) fn read_author_meta(root: &Path) -> AuthorMeta {\\n    std::fs::read(root.join(AUTHOR_META_FILE))\\n        .ok()\\n        .and_then(|b| serde_json::from_slice::<AuthorMeta>(&b).ok())\\n        .unwrap_or_default()\\n        .checked()\\n}\",\"/// Read the branded filename first, falling back to older modpacks when needed.\\npub(crate) fn read_author_meta(root: &Path) -> AuthorMeta {\\n    read_author_meta_with(|name| std::fs::read(root.join(name)).ok())\\n}\\n\\nfn read_author_meta_with(mut read: impl FnMut(&str) -> Option<Vec<u8>>) -> AuthorMeta {\\n    [AUTHOR_META_FILE, LEGACY_AUTHOR_META_FILE].into_iter()\\n        .find_map(|name| read(name).and_then(|b| serde_json::from_slice::<AuthorMeta>(&b).ok()))\\n        .unwrap_or_default()\\n        .checked()\\n}\"],[\"    /// (what an archive's millida.json says) -> what the launcher accepts.\",\"    #[test]\\n    fn new_metadata_name_wins_and_old_modpacks_still_import() {\\n        let parse = |modern: Option<&str>, legacy: Option<&str>| read_author_meta_with(|name| {\\n            if name == \\\"purrlix.json\\\" { modern } else { legacy }.map(|s| s.as_bytes().to_vec())\\n        });\\n        assert_eq!(AUTHOR_META_FILE, \\\"purrlix.json\\\");\\n        let old = r#\\\"{\\\"ramMb\\\":4096,\\\"lockContent\\\":true}\\\"#;\\n        let new = r#\\\"{\\\"ramMb\\\":3072,\\\"javaMajor\\\":21}\\\"#;\\n        assert_eq!(parse(None, Some(old)).ram_mb, 4096);\\n        assert!(parse(Some(\\\"bad data\\\"), Some(old)).lock_content);\\n        assert_eq!(parse(Some(new), Some(old)).java_major, Some(21));\\n        assert_eq!(parse(Some(new), Some(old)).ram_mb, 3072);\\n        assert_eq!(parse(None, None), AuthorMeta::default());\\n    }\\n\\n    /// (what an archive's author metadata says) -> what the launcher accepts.\"]]")
for before, after in edits:
    if pack_source.count(before) != 1:
        raise SystemExit('Unexpected Purrlix modpack metadata source')
    pack_source = pack_source.replace(before, after)
pack_export.write_bytes(pack_source.encode('utf-8').replace(b'\n', eol))

# Read-only diagnostic for new and existing self-managed client builds.
guard_source = "use serde_json::Value;\nuse std::{fs::{self, File}, io::Read, path::Path};\nuse zip::ZipArchive;\n\nconst JSON_LIMIT: u64 = 128 * 1024;\nconst JAR_LIMIT: u64 = 128 * 1024 * 1024;\n\nfn small_json(z: &mut ZipArchive<File>, name: &str) -> Option<Value> {\n    let item = z.by_name(name).ok()?;\n    if item.size() > JSON_LIMIT { return None; }\n    let mut bytes = Vec::new();\n    item.take(JSON_LIMIT + 1).read_to_end(&mut bytes).ok()?;\n    if bytes.len() as u64 > JSON_LIMIT { return None; }\n    serde_json::from_slice(&bytes).ok()\n}\n\nfn purrlix_client(meta: &Value) -> bool {\n    let name = meta[\"name\"].as_str().unwrap_or(\"\");\n    let id = meta[\"id\"].as_str().unwrap_or(\"\");\n    matches!(name, \"Purrlix Launcher\" | \"Purrlix Client\" | \"Purrlix HUD\")\n        && matches!(id, \"millida\" | \"purrlix\" | \"purrlix-client\" | \"purrlix-hud\" | \"purrlix_client\" | \"purrlix_hud\")\n}\n\nfn required_minecraft(meta: &Value) -> Option<&str> {\n    let raw = meta[\"depends\"][\"minecraft\"].as_str()?;\n    if raw == \">=1.21.11 <26.1\" && meta[\"id\"] == \"millida\" && meta[\"version\"] == \"0.2.55\" {\n        // This private client is distributed and tested for the 1.21.11 baseline.\n        return Some(\"1.21.11\");\n    }\n    let version = raw.strip_prefix('=').unwrap_or(raw);\n    release_version(version).then_some(version)\n}\n\nfn release_version(s: &str) -> bool {\n    let n = s.split('.').count();\n    (2..=3).contains(&n) && s.len() <= 18\n        && s.split('.').all(|p| !p.is_empty() && p.bytes().all(|c| c.is_ascii_digit()))\n}\n\nfn missing_mixins(z: &mut ZipArchive<File>, meta: &Value) -> usize {\n    let Some(configs) = meta[\"mixins\"].as_array() else { return 0 };\n    let mut missing = 0;\n    for item in configs.iter().take(32) {\n        let name = item.as_str().or_else(|| {\n            if item[\"environment\"] == \"server\" { None } else { item[\"config\"].as_str() }\n        });\n        let Some(name) = name else { continue };\n        let Some(config) = small_json(z, name) else { continue };\n        // The Splash Fix build declares optional injection configs, but still ships all listed classes.\n        if config[\"required\"].as_bool() == Some(false)\n            && !(meta[\"id\"] == \"millida\" && meta[\"version\"] == \"0.2.55\") { continue; }\n        let Some(pkg) = config[\"package\"].as_str() else { continue };\n        let pkg = pkg.replace('.', \"/\");\n        for key in [\"mixins\", \"client\"] {\n            let Some(names) = config[key].as_array() else { continue };\n            for name in names.iter().take(1024).filter_map(Value::as_str) {\n                let class = format!(\"{pkg}/{}.class\", name.replace('.', \"/\"));\n                if z.by_name(&class).is_err() { missing += 1; }\n            }\n        }\n    }\n    missing\n}\n\n// Read-only. Never rename, remove, install or execute a mod while checking.\npub(super) fn check(game_dir: &Path, loader: &str, minecraft: &str) -> Result<(), String> {\n    let Ok(entries) = fs::read_dir(game_dir.join(\"mods\")) else { return Ok(()) };\n    let mut locals = Vec::new();\n    let mut active = Vec::new();\n    for entry in entries.flatten().filter(|e| {\n        e.path().extension().and_then(|s| s.to_str()).is_some_and(|s| s.eq_ignore_ascii_case(\"jar\"))\n            && e.file_type().is_ok_and(|t| t.is_file())\n    }).take(256) {\n        let Ok(info) = entry.metadata() else { continue };\n        if info.len() > JAR_LIMIT { continue; }\n        let Ok(file) = File::open(entry.path()) else { continue };\n        let Ok(mut jar) = ZipArchive::new(file) else { continue };\n        let Some(meta) = small_json(&mut jar, \"fabric.mod.json\") else { continue };\n        let Some(id) = meta[\"id\"].as_str() else { continue };\n        let file: String = entry.file_name().to_string_lossy().chars().filter(|c| !c.is_control()).take(100).collect();\n        if purrlix_client(&meta) {\n            locals.push((id.to_owned(), file.clone(), required_minecraft(&meta).map(str::to_owned), missing_mixins(&mut jar, &meta)));\n        }\n        active.push((id.to_owned(), file));\n    }\n    locals.sort();\n    active.sort();\n    for (id, file, version, missing) in locals {\n        let copies: Vec<_> = active.iter().filter(|(other, _)| *other == id).map(|(_, name)| name.as_str()).collect();\n        if copies.len() > 1 {\n            return Err(format!(\"Multiple copies of the same client in mods: {}. Move the extra JAR out of this build's mods folder, then press Play again.\", copies.join(\", \")));\n        }\n        if !matches!(loader, \"fabric\" | \"quilt\") {\n            return Err(format!(\"{file} is a Fabric client mod. Pick a Fabric build, or move this JAR out of this build's mods folder.\"));\n        }\n        if let Some(expected) = version {\n            if release_version(minecraft) && expected != minecraft {\n                return Err(format!(\"{file} is for Minecraft {expected}, but this build uses {minecraft}. Choose the matching Fabric build.\"));\n            }\n        }\n        if missing != 0 {\n            return Err(format!(\"{file} is incomplete: {missing} declared client classes are missing. Replace it with a complete Purrlix client JAR before pressing Play.\"));\n        }\n    }\n    Ok(())\n}\n\n#[cfg(test)]\nmod private_client_setup_tests_play_guard {\n    use super::*;\n    use std::{io::Write, path::PathBuf, sync::atomic::{AtomicUsize, Ordering}};\n    static SERIAL: AtomicUsize = AtomicUsize::new(0);\n\n    struct Build(PathBuf);\n    impl Build {\n        fn new() -> Self {\n            let root = std::env::temp_dir().join(format!(\"purrlix-guard-{}-{}\", std::process::id(), SERIAL.fetch_add(1, Ordering::Relaxed)));\n            fs::create_dir_all(root.join(\"mods\")).unwrap();\n            Self(root)\n        }\n        fn jar(&self, file: &str, name: &str, complete: bool) {\n            let out = File::create(self.0.join(\"mods\").join(file)).unwrap();\n            let mut zip = zip::ZipWriter::new(out);\n            let opts = zip::write::SimpleFileOptions::default();\n            zip.start_file(\"fabric.mod.json\", opts).unwrap();\n            write!(zip, \"{}\", serde_json::json!({\n                \"id\": \"millida\", \"name\": name, \"version\": \"0.2.55\",\n                \"depends\": {\"minecraft\": \">=1.21.11 <26.1\"}, \"mixins\":[\"test.mixins.json\"]\n            })).unwrap();\n            zip.start_file(\"test.mixins.json\", opts).unwrap();\n            zip.write_all(br#\"{\"required\":true,\"package\":\"org.test\",\"client\":[\"Client\"],\"server\":[\"Unused\"]}\"#).unwrap();\n            if complete { zip.start_file(\"org/test/Client.class\", opts).unwrap(); }\n            zip.finish().unwrap();\n        }\n    }\n    impl Drop for Build {\n        fn drop(&mut self) { let _ = fs::remove_dir_all(&self.0); }\n    }\n    #[test]\n    fn catches_duplicate_even_when_old_copy_is_named_differently() {\n        let b = Build::new();\n        b.jar(\"1.jar\", \"Purrlix Launcher\", true);\n        b.jar(\"Old copy.jar\", \"Millida\", true);\n        let err = check(&b.0, \"fabric\", \"1.21.11\").unwrap_err();\n        assert!(err.contains(\"Multiple copies\") && err.contains(\"Old copy.jar\"));\n        assert_eq!(fs::read_dir(b.0.join(\"mods\")).unwrap().count(), 2);\n    }\n    #[test]\n    fn reports_broken_jar_and_incompatible_profile() {\n        let b = Build::new();\n        b.jar(\"broken.jar\", \"Purrlix Launcher\", false);\n        assert!(check(&b.0, \"fabric\", \"1.21.11\").unwrap_err().contains(\"1 declared client classes\"));\n        assert!(check(&b.0, \"fabric\", \"1.21.4\").unwrap_err().contains(\"this build uses 1.21.4\"));\n        assert!(check(&b.0, \"forge\", \"1.21.11\").unwrap_err().contains(\"Pick a Fabric build\"));\n    }\n    #[test]\n    fn allows_complete_client_and_does_not_touch_unrelated_or_disabled_jars() {\n        let b = Build::new();\n        b.jar(\"good.JAR\", \"Purrlix Launcher\", true);\n        b.jar(\"disabled.jar.disabled\", \"Purrlix Launcher\", false);\n        assert!(check(&b.0, \"fabric\", \"1.21.11\").is_ok());\n        let other = Build::new();\n        other.jar(\"anything.jar\", \"Unrelated\", false);\n        assert!(check(&other.0, \"forge\", \"1.21.4\").is_ok());\n    }\n}\n"
pipeline = root / 'src-tauri/src/engine/game/pipeline/mod.rs'
pipeline_bytes = pipeline.read_bytes()
pipeline_eol = b'\r\n' if b'\r\n' in pipeline_bytes else b'\n'
pipeline_source = pipeline_bytes.decode('utf-8').replace('\r\n', '\n')
guard_anchor = '    let purrlix_local_mods = purrlix_mutable_profile;'
if pipeline_source.count(guard_anchor) != 1:
    raise SystemExit('Unexpected Purrlix Play preflight entry point')
pipeline_source = 'mod purrlix_play_guard;\n' + pipeline_source.replace(guard_anchor, guard_anchor + '\n    if purrlix_mutable_profile {\n        purrlix_play_guard::check(&game_dir, &loader_id, &game_version)?;\n    }')
pipeline.write_bytes(pipeline_source.encode('utf-8').replace(b'\n', pipeline_eol))
(pipeline.parent / 'purrlix_play_guard.rs').write_bytes(guard_source.encode('utf-8'))
