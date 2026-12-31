"""ED-UP VR Control Center — local configuration only, no game input."""
import configparser
import json
import locale
import os
import re
from pathlib import Path
import shutil
import tempfile

# Section, key, French action, physical scan code / mouse code.
ACTIONS = [
 ('Bindings','Forward','Avancer',0x11),('Bindings','Back','Reculer',0x1f),('Bindings','Left','Pas à gauche',0x1e),('Bindings','Right','Pas à droite',0x20),
 ('Bindings','Jump','Sauter',0x39),('Bindings','Interact','Interagir',0x12),('Bindings','Crouch','Accroupissement',0x2e),('Bindings','Sprint','Courir',0x2a),
 ('Bindings','CycleTool','Changer d’équipement',0x10),('Bindings','Reload','Recharger',0x13),('Bindings','Primary','Action principale',256),('Bindings','Secondary','Action secondaire',257),
 ('Tools','EnergyLink','Transfert d’énergie',0),('Tools','ProfileAnalyser','Analyseur de profil',0),('Tools','SuitTool','Outil de combinaison',0),('Tools','Holster','Ranger équipement',0),('Tools','Flashlight','Lampe',0),('Tools','ToolMode','Mode de l’outil',0),
 ('Weapons','SelectPrimaryWeapon','Sortir arme principale',0),('Weapons','SelectSecondaryWeapon','Sortir arme secondaire',0)]
OPTIONS = [('Core','Enabled','Activer le module manettes (F10 ensuite)',1,0,1),('MotionAim','Enabled','Visée par mouvement',1,0,1),('MotionAim','TwoHandEnabled','Visée à deux mains (expérimentale)',0,0,1),('Movement','LeftHanded','Profil gaucher (inverse les manettes)',0,0,1),('MotionAim','PixelsPerDegree','Sensibilité main (px/degré)',10,1,30),('MotionAim','InvertY','Inverser axe vertical',0,0,1),('Movement','SnapMode','Rotation : 0 fluide, 1/2/3 = 15/30/45° indicatifs',0,0,3),('Movement','SnapPixelsPerDegree','Calibration rotation (px/degré)',10,1,30),('Movement','ExtraLookDeadzonePercent','Zone morte supplémentaire visée (%)',0,0,40),('Movement','LookPixelsPerSecond','Sensibilité stick (px/s)',900,0,3000),('Movement','ToolLayer','Couche outils (grip non dominant)',1,0,1),('Movement','EquipmentGestures','Gestes équipements (grip soutien puis grip dominant)',0,0,1),('Movement','EquipmentScalePercent','Échelle zones corporelles (%)',100,70,130),('Movement','WristMenu','Menu radial au poignet de soutien (option)',0,0,1),('Movement','RadialMenu','Menu radial (grip soutien + stick dominant + A)',0,0,1),('Movement','WeaponSelect','Sélection armes : grip soutien + stick dominant',0,0,1),('Movement','StrictTools','Sélection outils sécurisée (retour au neutre)',0,0,1),('Visual','ObjectLab','Laboratoire 3D (exclusif, sans commandes jeu)',0,0,1),('Visual','Hands','Canal visualiseur local',0,0,1),('Visual','Overlay','Mains dans le casque',0,0,1),('Visual','Laser','Pointeur visuel',0,0,1),('Visual','Haptics','Vibrations',0,0,1),('Visual','HapticPercent','Intensité vibration (%)',25,0,100)]
# Physical scan codes are layout-independent; their displayed key names are not.
LANGUAGES = {'Français':'fr', 'English':'en'}
LAYOUTS = ('AZERTY','QWERTY')
ACTION_EN = dict(zip((k for _,k,_,_ in ACTIONS), (
 'Move forward','Move backward','Strafe left','Strafe right','Jump','Interact','Crouch','Sprint',
 'Cycle equipment','Reload','Primary action','Secondary action','Energy link','Profile analyser',
 'Suit tool','Holster equipment','Flashlight','Tool mode','Draw primary weapon','Draw secondary weapon')))
OPTION_EN = dict(zip(((s,k) for s,k,_,_,_,_ in OPTIONS), (
 'Enable controller module (then press F10)','Motion aiming','Two-handed aiming (experimental)','Left-handed profile (swap controllers)',
 'Hand sensitivity (px/degree)','Invert vertical axis','Turning: 0 smooth, 1/2/3 = nominal 15/30/45°',
 'Turn calibration (px/degree)','Extra look deadzone (%)','Stick look sensitivity (px/s)',
 'Tool layer (non-dominant grip)','Equipment gestures (support grip then dominant grip)',
 'Body zone scale (%)','Support wrist menu (optional)','Radial menu (support grip + dominant stick + A)',
 'Weapon selection: support grip + dominant stick','Safe tool selection (return to neutral)',
 '3D object lab (exclusive, no game input)','Local hand viewer channel','Hands in headset',
 'Visual pointer','Haptics','Haptic intensity (%)')))
def tr(language, fr, en):
 return en if language == 'en' else fr

def initial_language():
 try: return 'fr' if (locale.getlocale()[0] or '').lower().startswith('fr') else 'en'
 except (ValueError,TypeError):return 'fr'

def default_layout(language):return 'QWERTY' if language=='en' else 'AZERTY'

def key_names(language='fr', layout='AZERTY'):
 names={
  0:tr(language,'Désactivé','Disabled'),256:tr(language,'Souris gauche','Left mouse'),
  257:tr(language,'Souris droite','Right mouse'),0x01:tr(language,'Échap','Esc'),
  0x0e:tr(language,'Retour arrière','Backspace'),0x0f:'Tab',0x1c:tr(language,'Entrée','Enter'),
  0x1d:tr(language,'Ctrl gauche','Left Ctrl'),0x2a:tr(language,'Maj gauche','Left Shift'),
  0x36:tr(language,'Maj droite','Right Shift'),0x38:tr(language,'Alt gauche','Left Alt'),
  0x39:tr(language,'Espace','Space')}
 if layout not in LAYOUTS:raise ValueError('Unknown keyboard layout: '+str(layout))
 rows=('QWERTYUIOP','ASDFGHJKL;', 'ZXCVBNM') if layout=='QWERTY' else ('AZERTYUIOP','QSDFGHJKLM','WXCVBN,')
 for start,labels in zip((2,0x10,0x1e,0x2c),('1234567890',*rows)):
  for offset,key in enumerate(labels):names[start+offset]=key
 for i in range(1,13):
  if i!=10:names[0x3a+i if i<=10 else 0x57+i-11]='F'+str(i)
 return names

# F10 reserved by ED-UP; uncommon codes remain readable.
KEYS=key_names()
def label(v,language='fr',layout='AZERTY'):
 return f'{key_names(language,layout).get(v,tr(language,"Code physique","Physical key"))} [0x{v:02X}]'
def defaults():
 return {(s,k):v for s,k,_,v in ACTIONS}|{(s,k):v for s,k,_,v,_,_ in OPTIONS}
def tool_preset(values, layout='AZERTY', language='fr'):
 # Explicit example, not detected game bindings. Validate before altering the form.
 if layout not in LAYOUTS:raise ValueError('Unknown keyboard layout: '+str(layout))
 proposed=dict(values)
 # M is 0x27 on French AZERTY; 0x32 on English QWERTY.
 for key,code in zip(('EnergyLink','ProfileAnalyser','SuitTool','Holster','Flashlight','ToolMode'),(4,5,6,0x23,0x14,0x27 if layout=='AZERTY' else 0x32)):
  proposed['Tools',key]=code
 return validate(proposed,language)

def validate(values,language='fr'):
 seen={}
 for s,k,title,_ in ACTIONS:
  v=values[s,k];title=tr(language,title,ACTION_EN[k])
  if type(v) is not int or not (0<=v<=127 or (s=='Bindings' and v in (256,257))) or v==0x44: raise ValueError(tr(language,f'{title} : code invalide ou F10 réservé.',f'{title}: invalid code or reserved F10.'))
  if v and v in seen: raise ValueError(tr(language,f'Affectation en double : {title} / {seen[v]}',f'Duplicate assignment: {title} / {seen[v]}'))
  if v: seen[v]=title
 for s,k,title,_,lo,hi in OPTIONS:
  v=values[s,k];title=tr(language,title,OPTION_EN[s,k])
  if type(v) is not int or not lo<=v<=hi: raise ValueError(tr(language,f'{title} : valeur attendue entre {lo} et {hi}.',f'{title}: expected a value between {lo} and {hi}.'))
 return values

def read(path,language='fr'):
 values=defaults(); cfg=configparser.ConfigParser(interpolation=None); cfg.optionxform=str.lower
 if path.exists():
  with path.open('r',encoding='utf-8-sig') as f: cfg.read_file(f)
  sections={s.lower():s for s in cfg.sections()}
  for s,k,_,_ in ACTIONS:
   if s.lower() in sections and cfg.has_option(sections[s.lower()],k): values[s,k]=int(cfg.get(sections[s.lower()],k),0)
  for s,k,_,_,_,_ in OPTIONS:
   if s.lower() in sections and cfg.has_option(sections[s.lower()],k): values[s,k]=int(cfg.get(sections[s.lower()],k),10)
 return validate(values,language)

def save(path,values, *, overwrite=True, language='fr'):
 validate(values,language)
 if path.name.lower()!='edup-vr-tools.ini': raise ValueError(tr(language,'Nom du fichier INI incorrect.','Incorrect INI filename.'))
 if not path.parent.is_dir(): raise ValueError(tr(language,'Dossier inexistant.','Folder does not exist.'))
 # Preserve unrelated INI settings. ConfigParser rewrites formatting and comments.
 cfg=configparser.ConfigParser(interpolation=None);cfg.optionxform=str
 if path.is_symlink(): raise ValueError(tr(language,'Lien symbolique refusé pour le fichier INI.','Symbolic links are not allowed for the INI file.'))
 if path.exists():
  if not overwrite: raise FileExistsError(tr(language,'Configuration existante conservée.','Existing configuration preserved.'))
  with path.open('r',encoding='utf-8-sig') as f: cfg.read_file(f)
 for s,k,v in [(s,k,f'0x{values[s,k]:X}') for s,k,_,_ in ACTIONS]+[(s,k,str(values[s,k])) for s,k,_,_,_,_ in OPTIONS]:
  section=next((x for x in cfg.sections() if x.lower()==s.lower()),s)
  if not cfg.has_section(section): cfg.add_section(section)
  for old in list(cfg[section]):
   if old.lower()==k.lower() and old!=k: cfg.remove_option(section,old)
  cfg.set(section,k,v)
 fd,tmp=tempfile.mkstemp(prefix='.edup-',suffix='.ini',dir=path.parent)
 try:
  with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f: cfg.write(f);f.flush();os.fsync(f.fileno())
  if overwrite:
   if path.is_symlink(): raise ValueError(tr(language,'Lien symbolique refusé pour le fichier INI.','Symbolic links are not allowed for the INI file.'))
   if path.exists():
    backup=path.with_suffix('.ini.bak')
    if backup.is_symlink(): raise ValueError(tr(language,'Lien symbolique refusé pour la sauvegarde.','Symbolic links are not allowed for the backup.'))
    shutil.copy2(path,backup)
   os.replace(tmp,path)
  else:
   # Atomic creation without clobbering a file created while the dialog was open.
   os.link(tmp,path)
 finally:
  if os.path.exists(tmp): os.unlink(tmp)

def runtime_family(manifest, library=''):
 # Identify known filename conventions only; do not infer headset connectivity.
 names=[str(x).replace('\\','/').rsplit('/',1)[-1].lower() for x in (manifest,library)]
 if any(n in ('steamxr_win64.json','steamxr_linux64.json','vrclient_x64.dll','vrclient.dll','vrclient.so') for n in names): return 'SteamVR'
 if any(n in ('oculus_openxr_64.json','oculus_openxr_32.json','oculus_openxr_64.dll','oculus_openxr_32.dll') for n in names): return 'Meta / Oculus'
 if any(n in ('virtualdesktop-openxr.json','vdxr.json','vdxr.dll') for n in names): return 'Virtual Desktop / VDXR'
 if any(n in ('wivrn.json','wivrn_openxr.json','libopenxr_wivrn.so') for n in names): return 'WiVRn'
 if any(n in ('monado.json','libopenxr_monado.so') for n in names): return 'Monado'
 return 'Autre / inconnu'

def inspect_runtime(manifest, source):
 report={'source':source,'manifest':str(manifest or ''),'provider':'Non détecté','manifest_ok':False,'library_ok':False,'library':'','error':''}
 if not manifest: return report
 report['provider']=runtime_family(manifest)
 try:
  p=Path(manifest)
  with p.open('rb') as f: raw=f.read(1024*1024+1)
  if len(raw)>1024*1024: raise ValueError('Manifest trop volumineux (limite 1 Mio)')
  data=json.loads(raw.decode('utf-8-sig'))
  if not isinstance(data,dict) or not isinstance(data.get('runtime'),dict): raise ValueError('Structure du manifest invalide')
  lib=data['runtime']['library_path']
  if not isinstance(lib,str) or not lib.strip() or not isinstance(data.get('file_format_version'),str) or not data['file_format_version'].strip(): raise ValueError('Manifest OpenXR invalide')
  report['manifest_ok']=True
  report['provider']=runtime_family(manifest,lib)
  target=Path(lib)
  if not target.is_absolute():
   original=p.parent/target
   resolved=p.resolve().parent/target
   target=original if original.is_file() else resolved
  report['library']=str(target);report['library_ok']=target.is_file()
 except (OSError,ValueError,KeyError,TypeError) as e:report['error']=str(e)
 return report

def active_runtime():
 override=os.environ.get('XR_RUNTIME_JSON')
 if override:return inspect_runtime(override,'XR_RUNTIME_JSON')
 if os.name!='nt':
  home=Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')
  dirs=[home]+[Path(x) for x in (os.environ.get('XDG_CONFIG_DIRS') or '/etc/xdg').split(os.pathsep) if x]+[Path('/etc')]
  for directory in dirs:
   candidate=directory/'openxr/1/active_runtime.json'
   if candidate.exists() or candidate.is_symlink():return inspect_runtime(candidate,'OpenXR Linux')
  return inspect_runtime(None,'OpenXR Linux')
 import winreg
 try:
  with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Khronos\OpenXR\1',0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as k:
   value,_=winreg.QueryValueEx(k,'ActiveRuntime')
  return inspect_runtime(value,'HKLM 64 bits')
 except OSError as e:
  report=inspect_runtime(None,'HKLM 64 bits');report['error']=str(e);return report

def bounded_text(path):
 try:
  with path.open('rb') as f: raw=f.read(1024*1024+1)
  if len(raw)<=1024*1024:return raw.decode('utf-8-sig')
 except (OSError,UnicodeError):pass
 return ''

def unique_paths(paths):
 seen=set(); result=[]
 for path in paths:
  try:
   p=Path(path).expanduser()
   if not p.is_absolute():continue
   p=p.resolve(); key=os.path.normcase(str(p))
   if key not in seen:seen.add(key);result.append(p)
  except (OSError,RuntimeError,ValueError):continue
 return result

def steam_roots(runtime):
 home=Path.home()
 roots=[home/'.steam/steam',home/'.local/share/Steam',home/'.var/app/com.valvesoftware.Steam/.local/share/Steam']
 roots.extend(os.environ[k] for k in ('STEAM_DIR','STEAM_COMPAT_CLIENT_INSTALL_PATH') if os.environ.get(k))
 if runtime.get('provider')=='SteamVR' and runtime.get('library_ok'):
  # SteamVR can be installed on a separate disk, as on Manjaro.
  for parent in Path(runtime['library']).parents:
   if parent.name.lower()=='steamapps':roots.append(parent.parent);break
 if os.name=='nt':
  for k in ('ProgramFiles(x86)','ProgramFiles'):
   if os.environ.get(k):roots.append(Path(os.environ[k])/'Steam')
  import winreg
  for hive,key in ((winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam'),(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\WOW6432Node\Valve\Steam')):
   try:
    with winreg.OpenKey(hive,key) as handle:
     for field in ('SteamPath','InstallPath'):
      try:roots.append(winreg.QueryValueEx(handle,field)[0])
      except OSError:pass
   except OSError:pass
 return unique_paths(roots)

def discover_game_folders(roots):
 """Read-only Steam discovery; no whole-disk scans and no guessed target."""
 libraries=unique_paths(roots)[:32]
 for root in list(libraries):
  raw=bounded_text(root/'steamapps/libraryfolders.vdf')
  matches=re.findall(r'"path"\s*"([^"\r\n]+)"',raw,re.I)
  libraries.extend(Path(x.replace('\\\\','\\')) for x in matches[:64])
 candidates=[]
 for library in unique_paths(libraries)[:96]:
  common=library/'steamapps/common'
  folders=[common/'Elite Dangerous']
  raw=bounded_text(library/'steamapps/appmanifest_359320.acf')
  match=re.search(r'"installdir"\s*"([^"\\/:\r\n]+)"',raw,re.I)
  if match and match.group(1) not in ('.','..'):folders.append(common/match.group(1))
  for folder in folders:
   for suffix in ('Products/elite-dangerous-odyssey-64','elite-dangerous-odyssey-64',''):
    candidate=folder/suffix
    if (candidate/'EliteDangerous64.exe').is_file():candidates.append(candidate)
 return unique_paths(candidates)

def automatic_profile(layout='AZERTY',language='fr'):
 """Conservative layout-specific examples, not imported game bindings."""
 values=tool_preset(defaults(),layout,language)
 values['MotionAim','Enabled']=0
 values['Movement','StrictTools']=1
 return validate(values,language)

def prepare_automatic(folder,layout='AZERTY',language='fr'):
 folder=Path(folder)
 if not (folder/'EliteDangerous64.exe').is_file():raise ValueError(tr(language,'EliteDangerous64.exe est absent.','EliteDangerous64.exe is missing.'))
 p=folder/'edup-vr-tools.ini'
 if p.is_symlink():raise ValueError(tr(language,'Lien symbolique refusé pour le fichier INI.','Symbolic links are not allowed for the INI file.'))
 if p.exists():return p,read(p,language),True
 return p,automatic_profile(layout,language),False

def main():
 import tkinter as tk
 from tkinter import ttk,filedialog,messagebox
 root=tk.Tk();bridge_script=Path(__file__).with_name('quest_gamepad.py')
 bridge_available=bridge_script.is_file()
 simple_geometry='800x620' if bridge_available else '800x560'
 root.geometry(simple_geometry);root.minsize(700,520)
 initial=initial_language()
 language=tk.StringVar(value='English' if initial=='en' else 'Français')
 keyboard=tk.StringVar(value=default_layout(initial))
 manual_layout=False
 def lang():return LANGUAGES[language.get()]
 def t(fr,en):return tr(lang(),fr,en)
 # Retain message pairs so switching languages never reloads or mutates a profile.
 static=[];messages={};tab_names=[]
 def display(var,fr,en):
  messages[str(var)]=(var,fr,en);var.set(t(fr,en))
 def localized(widget,fr,en):
  static.append((widget,fr,en));widget.configure(text=t(fr,en));return widget
 def lbl(parent,fr,en,**kw):return localized(ttk.Label(parent,**kw),fr,en)
 def btn(parent,fr,en,**kw):return localized(ttk.Button(parent,**kw),fr,en)
 def register_tab(notebook,tab,fr,en):
  notebook.add(tab,text=t(fr,en));tab_names.append((notebook,tab,fr,en))
 def error(fr,en,exc):messagebox.showerror(t(fr,en),str(exc),parent=root)
 def confirm(fr,en,body_fr,body_en):return messagebox.askyesno(t(fr,en),t(body_fr,body_en),parent=root)
 def title():root.title(t('ED-UP VR Control Center — Configuration automatique','ED-UP VR Control Center — Automatic setup'))
 title()
 style=ttk.Style(root);style.theme_use('clam');style.configure('Header.TLabel',font=('Segoe UI',18,'bold'));style.configure('TButton',padding=6)
 body=ttk.Frame(root,padding=16);body.pack(fill='both',expand=True)
 ttk.Label(body,text='ED-UP VR CONTROL CENTER',style='Header.TLabel').pack(anchor='w')
 lbl(body,'Odyssey à pied • Meta Quest / OpenXR • Configuration locale','Odyssey on foot • Meta Quest / OpenXR • Local configuration').pack(anchor='w',pady=(0,8))
 preferences=ttk.Frame(body);preferences.pack(fill='x',pady=(0,10))
 ttk.Label(preferences,text='Language / Langue').pack(side='left',padx=(0,8))
 lang_choice=ttk.Combobox(preferences,textvariable=language,values=tuple(LANGUAGES),state='readonly',width=12);lang_choice.pack(side='left')
 lbl(preferences,'Clavier','Keyboard').pack(side='left',padx=(18,8))
 layout_choice=ttk.Combobox(preferences,textvariable=keyboard,values=LAYOUTS,state='readonly',width=10);layout_choice.pack(side='left')
 path=tk.StringVar();status=tk.StringVar();display(status,'Aucun fichier modifié.','No files changed.')
 row=ttk.Frame(body);row.pack(fill='x');ttk.Entry(row,textvariable=path,state='readonly').pack(side='left',fill='x',expand=True)
 footer=ttk.Frame(body);footer.pack(side='bottom',fill='x')
 ttk.Label(footer,textvariable=status,wraplength=730,justify='left').pack(anchor='w',pady=(10,0))
 mode=ttk.Frame(body);mode.pack(fill='both',expand=True,pady=12)
 simple=ttk.Frame(mode,padding=14);simple.pack(fill='both',expand=True)
 advanced=ttk.Frame(mode)
 tabs=ttk.Notebook(advanced);tabs.pack(fill='both',expand=True,pady=(0,12));vars={};comboboxes={}
 runtime_summary=tk.StringVar();target_summary=tk.StringVar();profile_summary=tk.StringVar()
 display(runtime_summary,'Recherche du runtime OpenXR…','Looking for the OpenXR runtime…')
 display(target_summary,'Recherche du dossier Steam…','Looking for the Steam game folder…')
 style.configure('Auto.TButton',font=('Segoe UI',13,'bold'),padding=12)
 lbl(simple,'Configuration automatique','Automatic setup',font=('Segoe UI',16,'bold')).pack(anchor='w')
 ttk.Label(simple,textvariable=runtime_summary,wraplength=650).pack(anchor='w',pady=(12,4))
 ttk.Label(simple,textvariable=target_summary,wraplength=650,justify='left').pack(anchor='w',pady=4)
 ttk.Label(simple,textvariable=profile_summary,wraplength=650,justify='left').pack(anchor='w',pady=(12,4))
 lbl(simple,'Les touches sont des exemples à faire correspondre dans le jeu. Aucun changement de SteamVR, du jeu ou de ses DLL.',
  'Key bindings are examples to match in-game. No changes to SteamVR, the game or its DLLs.',wraplength=650,justify='left').pack(anchor='w',pady=(0,12))
 binding_hint=tk.StringVar()
 def layout_text():
  layout=keyboard.get()
  display(profile_summary,f'Profil initial : Quest / {layout} droitier • commandes à pied et outils • fonctions expérimentales désactivées.',
   f'Initial profile: Quest / {layout} right-handed • on-foot controls and tools • experimental features disabled.')
  display(binding_hint,f'Codes physiques {layout} ; reproduire les mêmes liaisons dans le jeu.',
   f'{layout} physical key codes; match the same bindings in-game.')
 layout_text()
 def key_label(code):return label(code,lang(),keyboard.get())
 def choices(section):return [key_label(k) for k in sorted(key_names(lang(),keyboard.get())) if section=='Bindings' or k<256]
 for fr,en,section in [('Déplacements / actions','Movement / actions','Bindings'),('Outils / combinaison','Tools / suit','Tools'),('Armes','Weapons','Weapons')]:
  tab=ttk.Frame(tabs,padding=14);register_tab(tabs,tab,fr,en)
  ttk.Label(tab,textvariable=binding_hint).grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,8))
  tab.columnconfigure(1,weight=1)
  for i,(s,k,fr,v) in enumerate([a for a in ACTIONS if a[0]==section],1):
   lbl(tab,fr,ACTION_EN[k]).grid(row=i,column=0,sticky='w',padx=(0,20),pady=3)
   var=tk.StringVar(value=key_label(v));vars[s,k]=var
   c=ttk.Combobox(tab,textvariable=var,values=choices(section),state='readonly');c.grid(row=i,column=1,sticky='ew',pady=3);comboboxes[s,k]=c
 settings=ttk.Frame(tabs,padding=14);register_tab(tabs,settings,'Sensibilité / affichage','Sensitivity / display');settings.columnconfigure(1,weight=1)
 comfort=ttk.Frame(tabs,padding=14);register_tab(tabs,comfort,'Confort VR','VR comfort');comfort.columnconfigure(1,weight=1)
 for i,(s,k,fr,v,lo,hi) in enumerate(OPTIONS):
  pane=comfort if s=='Movement' else settings
  var=tk.IntVar(value=v);vars[s,k]=var
  if hi==1:localized(ttk.Checkbutton(pane,variable=var),fr,OPTION_EN[s,k]).grid(row=i,column=0,columnspan=2,sticky='w',pady=5)
  else:
   lbl(pane,fr,OPTION_EN[s,k]).grid(row=i,column=0,sticky='w',pady=5);ttk.Spinbox(pane,from_=lo,to=hi,textvariable=var,width=10).grid(row=i,column=1,sticky='w')
 diag=ttk.Frame(tabs,padding=14);register_tab(tabs,diag,'Diagnostic / aide','Diagnostics / help')
 result=tk.StringVar();display(result,'Aucun dossier sélectionné.','No folder selected.')
 ttk.Label(diag,textvariable=result,wraplength=680,justify='left').pack(anchor='w',pady=(0,12))
 lbl(diag,'Ce panneau ne communique pas directement avec le casque.\nPour calibrer : en jeu à pied, F10 puis contrôleurs au neutre ;\nmaintenir le grip dominant pour recaler la visée relative.\nPour deux mains : grip dominant, puis grip non dominant.\nFermer le jeu avant de modifier le fichier. Redémarrage obligatoire.\nEDUP_VR_ONFOOT=1 reste nécessaire dans l’environnement du jeu.\nLes variables EDUP_VR_HANDS/OVERLAY/LASER/HAPTICS à 0 ou 1\nont priorité sur les choix de ce panneau.',
  'This panel does not communicate directly with your headset.\nTo calibrate: on foot in-game, press F10 with controllers neutral;\nhold the dominant grip to re-center relative aiming.\nFor two-handed aiming: dominant grip, then non-dominant grip.\nClose the game before editing the file. A restart is required.\nEDUP_VR_ONFOOT=1 is still required in the game environment.\nEDUP_VR_HANDS/OVERLAY/LASER/HAPTICS environment variables\nset to 0 or 1 override this panel.',justify='left').pack(anchor='w')
 runtime_tab=ttk.Frame(tabs,padding=14);register_tab(tabs,runtime_tab,'SteamVR / OpenXR','SteamVR / OpenXR')
 runtime_text=tk.StringVar();display(runtime_text,'Cliquez sur Détecter le runtime.','Click Detect runtime.')
 ttk.Label(runtime_tab,textvariable=runtime_text,wraplength=680,justify='left').pack(anchor='w',pady=(0,12))
 def refresh_runtime():
  try:
   r=active_runtime()
   provider=r['provider'];provider_en={'Non détecté':'Not detected','Autre / inconnu':'Other / unknown'}.get(provider,provider)
   err=r['error'];err_en={'Manifest trop volumineux (limite 1 Mio)':'Manifest too large (1 MiB limit)','Structure du manifest invalide':'Invalid manifest structure','Manifest OpenXR invalide':'Invalid OpenXR manifest'}.get(err,err)
   display(runtime_summary,'OpenXR : '+provider+(' — bibliothèque présente' if r['library_ok'] else ' — bibliothèque non confirmée')+' (casque non testé)',
    'OpenXR: '+provider_en+(' — library found' if r['library_ok'] else ' — library not confirmed')+' (headset not tested)')
   display(runtime_text,'Runtime : '+provider+'\nSource : '+r['source']+'\nManifest : '+(r['manifest'] or 'absent')+'\nManifest valide : '+('oui' if r['manifest_ok'] else 'non')+'\nBibliothèque : '+(r['library'] or 'inconnue')+'\nFichier présent : '+('oui' if r['library_ok'] else 'non')+('\nErreur : '+err if err else ''),
    'Runtime: '+provider_en+'\nSource: '+r['source'].replace('bits','bit')+'\nManifest: '+(r['manifest'] or 'missing')+'\nValid manifest: '+('yes' if r['manifest_ok'] else 'no')+'\nLibrary: '+(r['library'] or 'unknown')+'\nFile found: '+('yes' if r['library_ok'] else 'no')+('\nError: '+err_en if err_en else ''))
   return r
  except Exception as e:
   display(runtime_text,'Diagnostic indisponible : '+str(e),'Diagnostics unavailable: '+str(e));display(runtime_summary,'OpenXR : diagnostic indisponible','OpenXR: diagnostics unavailable');return {}
 btn(runtime_tab,'Détecter le runtime','Detect runtime',command=refresh_runtime).pack(anchor='w',pady=8)
 lbl(runtime_tab,'SteamVR : ouvrir ses paramètres OpenXR et choisir SteamVR comme runtime si souhaité.\nMeta : utiliser les réglages OpenXR de Meta Quest Link.\nRelancer le jeu après changement. Aucun changement automatique.\nLe diagnostic ne démarre pas une session XR et ne valide pas les manettes.',
  'SteamVR: use its OpenXR settings to select SteamVR as your runtime if desired.\nMeta: use the Meta Quest Link OpenXR settings.\nRestart the game after changing the runtime. No automatic changes are made.\nDiagnostics do not start an XR session or validate controllers.',wraplength=680,justify='left').pack(anchor='w')
 def code_from_var(var):return int(var.get().rsplit('[0x',1)[1][:-1],16)
 def apply(values):
  for s,k,_,_ in ACTIONS:
   val=key_label(values[s,k]);available=choices(s)
   if val not in available:available.append(val)
   comboboxes[s,k].configure(values=available);vars[s,k].set(val)
  for s,k,_,_,_,_ in OPTIONS: vars[s,k].set(values[s,k])
 def collect():
  vals={(s,k):code_from_var(vars[s,k]) for s,k,_,_ in ACTIONS}
  vals.update({(s,k):vars[s,k].get() for s,k,_,_,_,_ in OPTIONS});return validate(vals,lang())
 def preset_tools():
  try:
   if not confirm('Préréglage Odyssey','Odyssey preset','Appliquer les six touches exemples 3, 4, 5, H, T, M ? Reproduisez ces liaisons dans le jeu. Aucun fichier ne sera écrit avant Enregistrer.',
    'Apply the six example keys 3, 4, 5, H, T, M? Match these bindings in-game. No files are written until Save.'):return
   apply(tool_preset(collect(),keyboard.get(),lang()));display(status,'Préréglage outils chargé, non enregistré.','Tool preset loaded, not saved.');check()
  except Exception as e:error('Préréglage impossible','Preset failed',e)
 def choose_folder(folder):
  try:
   p,values,existing=prepare_automatic(folder,keyboard.get(),lang())
   path.set(str(p));apply(values)
   if existing:
    display(target_summary,'Profil existant détecté et conservé.','Existing profile detected and preserved.')
    display(status,'Profil existant chargé sans modification.','Existing profile loaded without changes.')
   else:
    display(target_summary,'Elite Dangerous détecté ; nouveau profil disponible.','Elite Dangerous detected; new profile available.')
    display(status,'Profil automatique prêt, non enregistré.','Automatic profile ready, not saved.')
   check();return True
  except Exception as e:error('Configuration impossible','Setup failed',e);return False
 def browse():
  folder=filedialog.askdirectory(title=t('Dossier contenant EliteDangerous64.exe','Folder containing EliteDangerous64.exe'),parent=root)
  if not folder:return False
  return choose_folder(folder)
 def discover():
  found=discover_game_folders(steam_roots(refresh_runtime()))
  if len(found)==1:choose_folder(found[0])
  elif len(found)>1:display(target_summary,'Plusieurs installations détectées : choisissez le dossier Odyssey.','Multiple installations detected: choose the Odyssey folder.')
  else:display(target_summary,'Dossier du jeu non détecté. Sélectionnez-le si nécessaire.','Game folder not detected. Select it if needed.')
  return found
 def auto_setup():
  try:
   if not path.get():
    discover()
    if not path.get() and not browse():return
   p,values,existing=prepare_automatic(Path(path.get()).parent,keyboard.get(),lang())
   if existing:
    apply(values);display(status,'Configuration existante conservée et chargée. Aucun fichier modifié.','Existing configuration preserved and loaded. No files changed.');check();return
   layout=keyboard.get()
   if not confirm('Configuration automatique','Automatic setup',f'Elite Dangerous est-il fermé ?\n\nCréer un profil Quest / {layout} droitier dans :\n{p}\n\nLes liaisons sont des exemples ; vérifiez leur correspondance dans Odyssey. Aucun fichier existant ne sera remplacé.',
    f'Is Elite Dangerous closed?\n\nCreate a Quest / {layout} right-handed profile in:\n{p}\n\nBindings are examples; check that they match in Odyssey. No existing file will be overwritten.'):return
   save(p,values,overwrite=False,language=lang());apply(values)
   display(status,'Profil automatique enregistré. Vérifiez les touches dans Odyssey avant de tester.','Automatic profile saved. Verify key bindings in Odyssey before testing.')
   display(target_summary,'Profil automatique enregistré.','Automatic profile saved.');check()
  except Exception as e:error('Configuration impossible','Setup failed',e)
 def check():
  try:
   collect();p=Path(path.get()) if path.get() else None
   fr=f'Fichier : {p}\nINI présent : {p.exists()}\nSauvegarde : {p.with_suffix(".ini.bak").exists()}' if p else 'Aucun dossier sélectionné.'
   en=f'File: {p}\nINI present: {p.exists()}\nBackup: {p.with_suffix(".ini.bak").exists()}' if p else 'No folder selected.'
   display(result,'Réglages valides.\n'+fr+'\nCasque et DLL : non testés par cette interface.','Valid settings.\n'+en+'\nHeadset and DLLs: not tested by this interface.')
  except Exception as e:display(result,'Configuration invalide : '+str(e),'Invalid configuration: '+str(e))
 def write():
  try:
   if not path.get():raise ValueError(t('Sélectionnez d’abord le dossier du jeu.','Select the game folder first.'))
   if not confirm('Enregistrement','Save','Le jeu est-il fermé ? Les réglages seront lus au prochain démarrage.','Is the game closed? Settings will be read on the next launch.'):return
   if not (Path(path.get()).parent/'EliteDangerous64.exe').is_file():raise ValueError(t('Dossier du jeu devenu indisponible.','Game folder is no longer available.'))
   save(Path(path.get()),collect(),language=lang());display(status,'Profil enregistré ; ancienne version sauvegardée si présente.','Profile saved; previous version backed up if present.');check()
  except Exception as e:error('Enregistrement impossible','Save failed',e)
 btn(row,'Choisir dossier…','Choose folder…',command=browse).pack(side='left',padx=(8,0))
 btn(simple,'Configuration automatique','Automatic setup',style='Auto.TButton',command=auto_setup).pack(anchor='w',pady=(4,8))
 # The separate SteamVR virtual gamepad bridge is opt-in.
 bridge_window=None;bridge_process=None
 def stop_bridge():
  nonlocal bridge_process
  import subprocess
  child=bridge_process
  if child is None:return
  if child.poll() is None:
   try:
    if child.stdin:child.stdin.close()
    child.wait(timeout=3)
   except subprocess.TimeoutExpired:child.kill();child.wait()
   except OSError:pass
  bridge_process=None
 def open_bridge():
  nonlocal bridge_window,bridge_process
  import subprocess,sys,threading,queue
  if bridge_window is not None and bridge_window.winfo_exists():
   bridge_window.lift();return
  window=tk.Toplevel(root);bridge_window=window
  window.title(t('Quest 3 → Xbox (expérimental)','Quest 3 → Xbox (experimental)'));window.geometry('850x540')
  frame=ttk.Frame(window,padding=14);frame.pack(fill='both',expand=True)
  ttk.Label(frame,text=t('Profil manette Xbox virtuelle','Virtual Xbox controller profile'),font=('Segoe UI',15,'bold')).pack(anchor='w')
  ttk.Label(frame,text=t('Les sticks, boutons A/B/X/Y, gâchettes et grips Quest deviennent les commandes d’une manette Xbox virtuelle. Maintenir les deux clics de stick pour la croix directionnelle ; A = Start, B = Back.',
   'Quest sticks, A/B/X/Y buttons, triggers and grips map to a virtual Xbox controller. Hold both thumbstick clicks for the D-pad; A = Start, B = Back.'),wraplength=680,justify='left').pack(anchor='w',pady=8)
  ttk.Label(frame,text=t('SteamVR requis : activer manuellement les entrées globales des overlays dans les paramètres développeur. La manette virtuelle n’émet que dans la scène VR Elite reconnue. Déconnecter la manette Xbox physique pour le premier essai.',
   'SteamVR required: manually enable global overlay input in developer settings. The virtual gamepad outputs only in a recognized Elite VR scene. Disconnect the physical Xbox controller for the first test.'),wraplength=680,justify='left').pack(anchor='w',pady=(0,8))
  if os.name=='nt':
   ttk.Label(frame,text=t('Windows : préparez les dépendances Python avec quest-gamepad/prepare-windows.cmd. ViGEmBus doit déjà être installé (pilote archivé, non fourni). Tester la détection crée une manette neutre ; ouvrez joy.cpl.', 'Windows: prepare Python dependencies with quest-gamepad/prepare-windows.cmd. An existing ViGEmBus driver is required (archived, not included). Test detection creates a neutral pad; open joy.cpl.'),wraplength=790,justify='left').pack(anchor='w',pady=(0,8))
  toolbar=ttk.Frame(frame);toolbar.pack(fill='x')
  log=tk.Text(frame,height=9,wrap='word',state='disabled');log.pack(fill='both',expand=True,pady=8)
  lines=queue.Queue(maxsize=256)
  def append(message):
   log.configure(state='normal');log.insert('end',message+'\n')
   if int(log.index('end-1c').split('.')[0])>150:log.delete('1.0','20.0')
   log.see('end');log.configure(state='disabled')
  def reader(child):
   try:
    for line in child.stdout:
     try:lines.put_nowait(line.rstrip())
     except queue.Full:pass
   finally:child.stdout.close()
  def launch(mode):
   nonlocal bridge_process
   if bridge_process is not None and bridge_process.poll() is None:
    append(t('Arrêtez le pont avant de changer de mode.','Stop the bridge before switching modes.'));return
   if mode in ('--run','--probe') and not messagebox.askyesno(t('Activer la manette virtuelle','Enable virtual gamepad'),
    t('Créer une manette Xbox virtuelle expérimentale ? Déconnecter la Xbox physique. Aucun pilote ne sera installé. Le test de détection reste neutre.','Create an experimental virtual Xbox gamepad? Disconnect the physical Xbox controller. No driver will be installed. The detection test stays neutral.'),parent=window):return
   # Use the project-local optional venv if installed, otherwise current interpreter.
   relative=Path('.venv-quest/Scripts/python.exe' if os.name=='nt' else '.venv-quest/bin/python')
   interpreter=next((base/relative for base in (bridge_script.parent,bridge_script.parent.parent) if (base/relative).is_file()),Path(sys.executable))
   try:
    bridge_process=subprocess.Popen([str(interpreter),'-u',str(bridge_script),mode,'--stop-on-stdin'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',bufsize=1,env=dict(os.environ,PYTHONIOENCODING='utf-8'))
    threading.Thread(target=reader,args=(bridge_process,),daemon=True).start()
    append(t('Démarrage…','Starting…'))
   except OSError as e:append(str(e))
  def stop():
   try:stop_bridge();append(t('Pont arrêté.','Bridge stopped.'))
   except subprocess.TimeoutExpired:
    if bridge_process is not None:bridge_process.kill();bridge_process.wait()
    append(t('Pont arrêté de force.','Bridge force-stopped.'))
  ttk.Button(toolbar,text=t('Vérifier le runtime','Check runtime'),command=lambda:launch('--environment')).pack(side='left',padx=(0,8))
  ttk.Button(toolbar,text=t('Diagnostiquer','Diagnose'),command=lambda:launch('--diagnose')).pack(side='left')
  ttk.Button(toolbar,text=t('Tester la détection','Test detection'),command=lambda:launch('--probe')).pack(side='left',padx=8)
  ttk.Button(toolbar,text=t('Activer la manette','Enable gamepad'),command=lambda:launch('--run')).pack(side='left',padx=8)
  ttk.Button(toolbar,text=t('Arrêter','Stop'),command=stop).pack(side='left')
  def poll():
   if not window.winfo_exists():return
   for _ in range(60):
    try:append(lines.get_nowait())
    except queue.Empty:break
   window.after(100,poll)
  def close_window():
   stop();window.destroy()
  window.protocol('WM_DELETE_WINDOW',close_window);poll()
 if bridge_available:
  btn(simple,'Quest 3 → Xbox (expérimental)','Quest 3 → Xbox (experimental)',command=open_bridge).pack(anchor='w',pady=(0,8))
 def close_root():
  try:stop_bridge()
  except Exception:
   if bridge_process is not None and bridge_process.poll() is None:bridge_process.kill()
  finally:root.destroy()
 root.protocol('WM_DELETE_WINDOW',close_root)

 buttons=ttk.Frame(advanced);buttons.pack(fill='x')
 btn(buttons,'Vérifier','Check',command=check).pack(side='left')
 btn(buttons,'Préréglage outils','Tool preset',command=preset_tools).pack(side='left',padx=8)
 def reset_form():
  apply(defaults());display(status,'Valeurs par défaut non enregistrées.','Default values loaded, not saved.');check()
 btn(buttons,'Réinitialiser le formulaire','Reset form',command=reset_form).pack(side='left',padx=8)
 btn(buttons,'Enregistrer','Save',command=write).pack(side='right')
 def mode_caption():
  mode_button.configure(text=t('Retour au mode simple','Back to simple mode') if advanced.winfo_manager() else t('Paramètres avancés','Advanced settings'))
 def toggle_mode():
  if advanced.winfo_manager():
   advanced.pack_forget();simple.pack(fill='both',expand=True);root.minsize(700,520);root.geometry(simple_geometry)
  else:
   simple.pack_forget();advanced.pack(fill='both',expand=True);root.minsize(760,680);root.geometry('880x800')
  mode_caption()
 mode_button=ttk.Button(footer,command=toggle_mode);mode_button.pack(anchor='w',before=footer.winfo_children()[0]);mode_caption()
 def refresh_labels():
  # Relabel numeric physical codes only; preserve unsaved options and existing INIs.
  for s,k,_,_ in ACTIONS:
   code=code_from_var(vars[s,k]);value=key_label(code);available=choices(s)
   if value not in available:available.append(value)
   comboboxes[s,k].configure(values=available);vars[s,k].set(value)
  layout_text()
 def language_changed(_event=None):
  previous_layout=keyboard.get()
  if not manual_layout:keyboard.set(default_layout(lang()))
  title()
  for widget,fr,en in static:widget.configure(text=t(fr,en))
  for notebook,tab,fr,en in tab_names:notebook.tab(tab,text=t(fr,en))
  for var,fr,en in messages.values():var.set(t(fr,en))
  mode_caption();refresh_labels()
  if previous_layout!=keyboard.get():
   display(status,'Clavier modifié : réglages conservés ; la création automatique utilise le clavier choisi.',
    'Keyboard changed: existing settings preserved; automatic creation uses the selected layout.')
  check()
 def layout_changed(_event=None):
  nonlocal manual_layout
  manual_layout=True;refresh_labels()
  display(status,'Clavier modifié : codes des réglages conservés ; la création automatique utilise le clavier choisi.',
   'Keyboard changed: existing setting codes preserved; automatic creation uses the selected layout.')
  check()
 lang_choice.bind('<<ComboboxSelected>>',language_changed)
 layout_choice.bind('<<ComboboxSelected>>',layout_changed)
 root.after_idle(discover)
 root.mainloop()
if __name__=='__main__':main()
