import sys,tempfile,unittest,json,os
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import control_center as c
class ConfigTests(unittest.TestCase):
 def test_roundtrip_backup(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'edup-vr-tools.ini';v=c.defaults();v['Tools','EnergyLink']=4;c.save(p,v);self.assertEqual(c.read(p),v);old=p.read_bytes();v['Visual','Overlay']=1;c.save(p,v);self.assertEqual(p.with_suffix('.ini.bak').read_bytes(),old);self.assertEqual(c.read(p),v)
 def test_invalid(self):
  for key,value in [(('Bindings','Jump'),0x11),(('Tools','EnergyLink'),256),(('Bindings','Jump'),0x44),(('Visual','HapticPercent'),101),(('MotionAim','PixelsPerDegree'),0)]:
   v=c.defaults();v[key]=value
   with self.assertRaises(ValueError):c.validate(v)
 def test_legacy_example(self):
  v=c.read(Path(c.__file__).with_name('edup-vr-tools.ini'));self.assertEqual(v['Tools','EnergyLink'],4);self.assertEqual(v['Bindings','Primary'],256)
 def test_tool_preset(self):
  v=c.defaults();p=c.tool_preset(v);self.assertEqual(p['Tools','EnergyLink'],4);self.assertEqual(v['Tools','EnergyLink'],0)
  v['Bindings','Jump']=4
  with self.assertRaises(ValueError):c.tool_preset(v)
 def test_weapon_config(self):
  v=c.defaults();self.assertEqual(v['Movement','WeaponSelect'],0)
  v['Movement','WeaponSelect']=1;v['Weapons','SelectPrimaryWeapon']=2;v['Weapons','SelectSecondaryWeapon']=3
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'edup-vr-tools.ini';c.save(p,v);self.assertEqual(c.read(p),v)
  v['Weapons','SelectSecondaryWeapon']=256
  with self.assertRaises(ValueError):c.validate(v)
  v['Weapons','SelectSecondaryWeapon']=2
  with self.assertRaises(ValueError):c.validate(v)
 def test_runtime_detection(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);p=base/'steamxr_win64.json';lib=base/'vrclient_x64.dll'
   p.write_text(json.dumps({'file_format_version':'1.0.0','runtime':{'library_path':lib.name}}),encoding='utf-8')
   r=c.inspect_runtime(p,'test');self.assertEqual(r['provider'],'SteamVR');self.assertTrue(r['manifest_ok']);self.assertFalse(r['library_ok'])
   lib.touch();self.assertTrue(c.inspect_runtime(p,'test')['library_ok'])
   p.write_text('invalid');self.assertFalse(c.inspect_runtime(p,'test')['manifest_ok'])
   self.assertFalse(c.inspect_runtime(None,'test')['library_ok'])
   self.assertEqual(c.runtime_family('oculus_openxr_64.json'),'Meta / Oculus')
   self.assertEqual(c.runtime_family('vdxr.json'),'Virtual Desktop / VDXR')
   self.assertEqual(c.runtime_family('unknown.json'),'Autre / inconnu')
 def test_runtime_malformed_and_size(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'runtime.json'
   for payload in (b'[]',b'{"runtime":[]}',b'{"runtime":{"library_path":"x"},"file_format_version":""}',b'{}'+b' '*(1024*1024),b'\xff'):
    p.write_bytes(payload);r=c.inspect_runtime(p,'test')
    self.assertFalse(r['manifest_ok']);self.assertFalse(r['library_ok']);self.assertTrue(r['error'])
 def test_preserve_unknown(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'edup-vr-tools.ini';p.write_text('[Other]\nFoo=bar\n');c.save(p,c.defaults());self.assertIn('Foo = bar',p.read_text())
 def test_automatic_profile(self):
  v=c.automatic_profile();self.assertEqual(v['MotionAim','Enabled'],0)
  self.assertEqual(v['Movement','StrictTools'],1)
  self.assertEqual(v['Tools','EnergyLink'],4)
  self.assertEqual(v['Visual','Overlay'],0)
  self.assertEqual(v['Movement','WeaponSelect'],0)
 def test_automatic_create_and_preserve(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d);(folder/'EliteDangerous64.exe').touch()
   p,v,existing=c.prepare_automatic(folder)
   self.assertFalse(existing);self.assertFalse(p.exists())
   c.save(p,v,overwrite=False);self.assertEqual(c.read(p),v)
   p.write_text(p.read_text()+'\n[Other]\nPreserve=abc\n')
   old=p.read_bytes()
   p2,v2,existing=c.prepare_automatic(folder)
   self.assertTrue(existing);self.assertEqual(p,p2);self.assertEqual(v2,v)
   with self.assertRaises(FileExistsError):c.save(p,v,overwrite=False)
   self.assertEqual(p.read_bytes(),old);self.assertFalse(p.with_suffix('.ini.bak').exists())
   p.write_text('broken config')
   with self.assertRaises(Exception):c.prepare_automatic(folder)
   self.assertEqual(p.read_text(),'broken config')
 def test_automatic_requires_game(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):c.prepare_automatic(Path(d))
 def test_linux_steam_detection_separate_disk(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);steam=base/'disque4/Steam';other=base/'Jeux Steam'
   library=steam/'steamapps';library.mkdir(parents=True)
   vr=library/'common/SteamVR/bin/linux64/vrclient.so';vr.parent.mkdir(parents=True);vr.touch()
   config=base/'config/openxr/1';config.mkdir(parents=True)
   manifest=config/'active_runtime.json';manifest.write_text(json.dumps({'file_format_version':'1.0.0','runtime':{'name':'SteamVR','library_path':str(vr)}}))
   with patch.dict(os.environ,{'XDG_CONFIG_HOME':str(base/'config'),'XR_RUNTIME_JSON':''}):
    if os.name!='nt':
     r=c.active_runtime();self.assertEqual(r['provider'],'SteamVR');self.assertTrue(r['library_ok'])
    else:r=c.inspect_runtime(manifest,'fixture')
   self.assertIn(steam.resolve(),c.steam_roots(r))
   (library/'libraryfolders.vdf').write_text('"libraryfolders" { "1" { "path" "'+str(other).replace(chr(92),chr(92)*2)+'" } }')
   odyssey=other/'steamapps/common/Elite on disk/Products/elite-dangerous-odyssey-64'
   odyssey.mkdir(parents=True);(odyssey/'EliteDangerous64.exe').touch()
   (other/'steamapps/appmanifest_359320.acf').write_text('"AppState" { "installdir" "Elite on disk" }')
   self.assertEqual(c.discover_game_folders([steam]),[odyssey.resolve()])
   second=other/'steamapps/common/Elite Dangerous/Products/elite-dangerous-odyssey-64';second.mkdir(parents=True);(second/'EliteDangerous64.exe').touch()
   self.assertEqual(set(c.discover_game_folders([steam])),{odyssey.resolve(),second.resolve()})
 def test_wivrn_runtime(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);lib=base/'libopenxr_wivrn.so';lib.touch();m=base/'active_runtime.json'
   m.write_text(json.dumps({'file_format_version':'1.0.0','runtime':{'library_path':lib.name}}))
   r=c.inspect_runtime(m,'fixture');self.assertEqual(r['provider'],'WiVRn');self.assertTrue(r['library_ok'])
if __name__=='__main__':unittest.main()
