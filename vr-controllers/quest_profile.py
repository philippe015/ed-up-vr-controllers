"""Generate an independent Odyssey on-foot profile from local game settings."""
from pathlib import Path
import os,subprocess,tempfile,xml.etree.ElementTree as ET
from control_center import steam_roots,discover_game_folders
NAME='Quest 3 Odyssey'
TOOLS={'SwitchToRechargeTool':'3','SwitchToCompAnalyser':'4','SwitchToSuitTool':'5','ToggleShieldsButton':'H'}
COMMON={'JumpButton':'Space','PrimaryInteractButton':'E','CrouchButton':'C','SprintButton':'LeftShift',
        'ReloadButton':'R','PrimaryFireButton':'Mouse_1','ZoomButton':'Mouse_2',
        'ToggleFlashlightButton':'T','SecondaryInteractButton':'F'}
LAYOUTS={
 'qwerty':{'ForwardButton':'W','BackwardButton':'S','StrafeLeftButton':'A','StrafeRightButton':'D','SwitchWeapon':'Q'},
 'azerty':{'ForwardButton':'Z','BackwardButton':'S','StrafeLeftButton':'Q','StrafeRightButton':'D','SwitchWeapon':'A'},
}
def detect_layout():
    if os.name=='nt':
        try:
            import ctypes
            lang=ctypes.windll.user32.GetKeyboardLayout(0)&0xFFFF
            if lang in (0x040C,0x080C,0x0C0C,0x100C,0x140C,0x180C):return 'azerty'
        except Exception:pass
    return 'qwerty'
def keys_for(layout=None):
    layout=layout or detect_layout()
    keys=dict(COMMON);keys.update(LAYOUTS.get(layout,LAYOUTS['qwerty']));keys.update(TOOLS);return keys
KEYS=keys_for('qwerty')
def directory():
    return Path(os.environ['LOCALAPPDATA'])/'Frontier Developments/Elite Dangerous/Options/Bindings'
def closed():
    info=subprocess.check_output(['tasklist.exe','/FI','IMAGENAME eq EliteDangerous64.exe','/FO','CSV','/NH'],creationflags=subprocess.CREATE_NO_WINDOW)
    if b'elitedangerous64.exe' in info.lower():raise RuntimeError('Fermez Elite Dangerous avant de modifier le profil / Close Elite first')
def atomic(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name);f.write(data)
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
def selection(folder):
    file=folder/'StartPreset.4.start'
    if not file.is_file():raise RuntimeError('Ouvrez Odyssey une fois, enregistrez les commandes puis quittez / Save Odyssey controls once and exit')
    raw=file.read_bytes()
    lines=raw.decode('utf-8-sig').splitlines(keepends=True)
    if len(lines)!=4 or not all(l.strip() for l in lines):raise RuntimeError('Format StartPreset inattendu, aucun changement / Unexpected preset format')
    return file,raw,lines
def replace_foot(raw,lines,name):
    old=lines[3].rstrip('\r\n')
    return raw[:len(raw)-len(lines[3].encode())]+name.encode()+lines[3][len(old):].encode()
def build(root,layout=None):
    keys=keys_for(layout)
    if root.tag!='Root' or root.get('MajorVersion')!='4':raise ValueError('version')
    root.set('PresetName',NAME)
    for node in list(root.iter()):
        if node.get('Device') not in (None,'Keyboard','Mouse','{NoDevice}'):
            node.clear();node.attrib.update(Device='{NoDevice}',Key='')
    for axis,mode in [('X','Yaw'),('Y','Pitch')]:
        node=root.find('MouseHumanoid'+axis+'Mode')
        if node is None:raise ValueError('mouse')
        node.set('Value','Bindings_Mouse'+mode)
    sensitivity=root.find('MouseHumanoidSensitivity')
    if sensitivity is not None and float(sensitivity.get('Value','0'))<=0:sensitivity.set('Value','3.00000000')
    # Remove conflicting button assignments only in the generated on-foot section.
    for node in root:
        if not node.tag.startswith('Humanoid'):continue
        for slot in node:
            if slot.tag not in ('Primary','Secondary'):continue
            key=slot.get('Key','')
            if (slot.get('Device')=='Keyboard' and key.removeprefix('Key_') in keys.values()) or (slot.get('Device')=='Mouse' and key in keys.values()):
                slot.clear();slot.attrib.update(Device='{NoDevice}',Key='')
    for action,key in keys.items():
        node=root.find('Humanoid'+action)
        if node is None:
            if action in TOOLS:continue
            raise ValueError(action)
        slot=node.find('Primary')
        if slot is None:slot=ET.Element('Primary');node.insert(0,slot)
        if node.find('Secondary') is None:ET.SubElement(node,'Secondary',Device='{NoDevice}',Key='')
        slot.clear()
        slot.attrib.update(Device='Mouse' if key.startswith('Mouse') else 'Keyboard',Key=key if key.startswith('Mouse') else 'Key_'+key)
        if node.find('ToggleOn') is not None:node.find('ToggleOn').set('Value','0')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)
def verify(path,layout=None):
    keys=keys_for(layout)
    root=ET.parse(path).getroot()
    if root.get('PresetName')!=NAME:raise ValueError('PresetName')
    count=0
    for action,key in keys.items():
        node=root.find('Humanoid'+action)
        if node is None and action in TOOLS:continue
        slot=root.find('Humanoid'+action+'/Primary')
        mouse=key.startswith('Mouse')
        if (slot is None or slot.get('Device')!=('Mouse' if mouse else 'Keyboard')
            or slot.get('Key')!=(key if mouse else 'Key_'+key) or len(slot)):
            raise ValueError('Liaison invalide / Invalid binding: '+action)
        count+=1
    for axis,mode in [('X','Yaw'),('Y','Pitch')]:
        if root.find('MouseHumanoid'+axis+'Mode').get('Value')!='Bindings_Mouse'+mode:raise ValueError(axis)
    return count

def install(folder,games):
    file,raw,lines=selection(folder)
    backup=folder.parent/'Quest3-Backup'
    previous=lines[3].strip()
    existing=list(folder.glob(NAME+'.4.*.binds'))
    candidates=sorted(existing,key=lambda p:-p.stat().st_mtime)
    for game in games:
        for path in (game/'ControlSchemes').glob('*.binds'):
            if 'keyboard' in path.stem.lower() and 'mouse' in path.stem.lower():candidates.append(path)
    candidates+=sorted(folder.glob('*.4.*.binds'),key=lambda p:(not p.name.startswith(previous+'.'),-p.stat().st_mtime))
    for src in candidates:
        try:
            if src.stat().st_size>4000000:continue
            root=ET.parse(src).getroot()
            minor=root.get('MinorVersion','0')
            if not minor.isdigit():continue
            data=build(root,detect_layout());break
        except (ValueError,ET.ParseError,OSError):continue
    else:raise RuntimeError('Aucun profil Odyssey compatible. Enregistrez vos commandes à pied dans Elite puis quittez. / Save on-foot controls first.')
    target=folder/(NAME+'.4.'+minor+'.binds')
    backup.mkdir(exist_ok=True)
    if file.read_bytes()!=raw:raise RuntimeError('Réglages modifiés en parallèle / Settings changed')
    if previous!=NAME:atomic(backup/file.name,raw)
    # Back up all versions of this specific profile before repairing the active one.
    import hashlib
    for path in existing:
        old=path.read_bytes()
        if path==target and old==data:continue
        if previous!=NAME and path==target and src!=target:
            raise RuntimeError('Profil personnel existant conservé / Existing custom profile preserved')
        save=backup/(path.name+'.'+hashlib.sha256(old).hexdigest()[:16]+'.bak')
        if not save.exists():atomic(save,old)
        if save.read_bytes()!=old:raise RuntimeError('Sauvegarde non vérifiée / Backup failed')
    if not target.exists() or target.read_bytes()!=data:atomic(target,data)
    count=verify(target,detect_layout())
    if previous!=NAME:atomic(file,replace_foot(raw,lines,NAME))
    if selection(folder)[2][3].strip()!=NAME:raise RuntimeError('Sélection du profil non confirmée')
    return count
def restore(folder):
    file,raw,lines=selection(folder)
    if lines[3].strip()!=NAME:return
    old=selection(folder.parent/'Quest3-Backup')[2][3].strip()
    atomic(file,replace_foot(raw,lines,old))
def setup():
    closed()
    return install(directory(),discover_game_folders(steam_roots({})))
