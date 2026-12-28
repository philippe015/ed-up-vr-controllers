"""Generate an independent Odyssey on-foot profile from local game settings."""
from pathlib import Path
import os,subprocess,tempfile,xml.etree.ElementTree as ET
from control_center import steam_roots,discover_game_folders
NAME='Quest 3 Odyssey'
KEYS={'ForwardButton':'W','BackwardButton':'S','StrafeLeftButton':'A','StrafeRightButton':'D',
      'JumpButton':'Space','PrimaryInteractButton':'E','CrouchButton':'C','SprintButton':'LeftShift',
      'ReloadButton':'R','PrimaryFireButton':'Mouse_1','ZoomButton':'Mouse_2',
      'SwitchWeapon':'Q','ToggleFlashlightButton':'T','SecondaryInteractButton':'F'}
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
def build(root):
    if root.tag!='Root' or root.get('MajorVersion')!='4':raise ValueError('version')
    root.set('PresetName',NAME)
    for node in root.iter():
        if node.get('Device') not in (None,'Keyboard','Mouse','{NoDevice}'):
            node.clear();node.attrib.update(Device='{NoDevice}',Key='')
    for axis,mode in [('X','Yaw'),('Y','Pitch')]:
        node=root.find('MouseHumanoid'+axis+'Mode')
        if node is None:raise ValueError('mouse')
        node.set('Value','Bindings_Mouse'+mode)
    # Remove conflicting button assignments only in the generated on-foot section.
    for node in root:
        if not node.tag.startswith('Humanoid'):continue
        for slot in node:
            if slot.tag not in ('Primary','Secondary'):continue
            key=slot.get('Key','')
            if (slot.get('Device')=='Keyboard' and key.removeprefix('Key_') in KEYS.values()) or (slot.get('Device')=='Mouse' and key in KEYS.values()):
                slot.clear();slot.attrib.update(Device='{NoDevice}',Key='')
    for action,key in KEYS.items():
        node=root.find('Humanoid'+action)
        if node is None:
            if action in ('SwitchWeapon','SecondaryInteractButton','ToggleFlashlightButton'):continue
            raise ValueError(action)
        slot=node.find('Primary')
        if slot is None:raise ValueError(action)
        slot.clear()
        slot.attrib.update(Device='Mouse' if key.startswith('Mouse') else 'Keyboard',Key=key if key.startswith('Mouse') else 'Key_'+key)
        if node.find('ToggleOn') is not None:node.find('ToggleOn').set('Value','0')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)
def install(folder,games):
    file,raw,lines=selection(folder)
    backup=folder.parent/'Quest3-Backup'
    previous=lines[3].strip()
    if previous==NAME:
        if not any(folder.glob(NAME+'.4.*.binds')):raise RuntimeError('Profil absent. Restaurez le profil précédent.')
        return
    candidates=[]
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
            data=build(root);break
        except (ValueError,ET.ParseError,OSError):continue
    else:raise RuntimeError('Aucun profil Odyssey compatible. Enregistrez vos commandes à pied dans Elite puis quittez. / Save on-foot controls first.')
    target=folder/(NAME+'.4.'+minor+'.binds')
    backup.mkdir(exist_ok=True)
    if target.exists() and target.read_bytes()!=data:
        raise RuntimeError('Profil Quest déjà modifié, conservé / Existing edited profile preserved')
    if not target.exists():
        with target.open('xb') as f:f.write(data)
    if file.read_bytes()!=raw:raise RuntimeError('Réglages modifiés en parallèle / Settings changed')
    atomic(backup/file.name,raw)
    atomic(file,replace_foot(raw,lines,NAME))
def restore(folder):
    file,raw,lines=selection(folder)
    if lines[3].strip()!=NAME:return
    old=selection(folder.parent/'Quest3-Backup')[2][3].strip()
    atomic(file,replace_foot(raw,lines,old))
def setup():
    closed()
    install(directory(),discover_game_folders(steam_roots({})))
