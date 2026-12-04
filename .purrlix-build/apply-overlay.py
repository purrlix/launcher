"""Verify the Purrlix overlay and apply only worktree changes to this CI checkout."""
from pathlib import Path
import hashlib, json, re, subprocess
here = Path(__file__).resolve().parent
root = here.parent
m = json.loads((here / 'manifest.json').read_text())
assert all(re.fullmatch(r'[0-9a-f]{40}', m[key]) for key in ('base','source'))
head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
if head != m['base']:
    parent = subprocess.check_output(['git','rev-parse','HEAD^^^^^^^^'],cwd=root,text=True).strip()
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
