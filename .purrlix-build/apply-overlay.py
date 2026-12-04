"""Verify the Purrlix overlay and apply only worktree changes to this CI checkout."""
from pathlib import Path
import hashlib, json, re, subprocess
here = Path(__file__).resolve().parent
root = here.parent
m = json.loads((here / 'manifest.json').read_text())
assert all(re.fullmatch(r'[0-9a-f]{40}', m[key]) for key in ('base','source'))
head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
if head != m['base']:
    parent = subprocess.check_output(['git','rev-parse','HEAD^^^^^^^^^^^^^^^^'],cwd=root,text=True).strip()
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
