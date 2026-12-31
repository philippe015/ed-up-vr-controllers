import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import quest_profile as p
class TestProfile(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.d=Path(self.temp.name)/'Bindings';self.d.mkdir()
        self.start=self.d/'StartPreset.4.start'
        self.raw=b'\xef\xbb\xbfGeneral\r\nX52\r\nSRV\r\nCustom\r\n';self.start.write_bytes(self.raw)
        self.source=self.d/'Custom.4.1.binds'
        self.xml='<Root MajorVersion="4" MinorVersion="1" PresetName="Custom"><MouseHumanoidXMode/><MouseHumanoidYMode/>'+''.join('<Humanoid'+k+'><Primary Device="Keyboard" Key="Key_0"/><Secondary Device="SaitekX52Pro" Key="Joy_1"/></Humanoid'+k+'>' for k in p.KEYS)+'</Root>'
        self.source.write_text(self.xml)
    def test_select_restore(self):
        p.install(self.d,[]);p.install(self.d,[])
        self.assertEqual(self.start.read_bytes(),self.raw.replace(b'Custom',p.NAME.encode()))
        self.assertEqual(self.source.read_text(),self.xml)
        root=p.ET.parse(self.d/(p.NAME+'.4.1.binds')).getroot()
        self.assertEqual(root.get('PresetName'),p.NAME)
        self.assertEqual(root.find('HumanoidForwardButton/Primary').get('Key'),'Key_W')
        self.assertEqual(root.find('HumanoidPrimaryFireButton/Primary').get('Key'),'Mouse_1')
    def test_azerty_keys(self):
        keys=p.keys_for('azerty')
        self.assertEqual(keys['ForwardButton'],'Z')
        self.assertEqual(keys['StrafeLeftButton'],'Q')
        self.assertEqual(keys['SwitchWeapon'],'A')
        root=p.ET.fromstring(self.xml)
        built=p.build(root,'azerty')
        parsed=p.ET.fromstring(built)
        self.assertEqual(parsed.find('HumanoidForwardButton/Primary').get('Key'),'Key_Z')
        self.assertEqual(parsed.find('HumanoidSwitchWeapon/Primary').get('Key'),'Key_A')
        p.restore(self.d);self.assertEqual(self.start.read_bytes(),self.raw)
    def test_bad_profile(self):
        self.source.write_text('<Root/>')
        with self.assertRaises(RuntimeError):p.install(self.d,[])
        self.assertEqual(self.start.read_bytes(),self.raw)
    def test_unknown_selection(self):
        self.start.write_bytes(b'Custom')
        with self.assertRaises(RuntimeError):p.install(self.d,[])
        self.assertEqual(self.start.read_bytes(),b'Custom')
    def test_existing(self):
        target=self.d/(p.NAME+'.4.1.binds');target.write_bytes(b'personal')
        with self.assertRaises(RuntimeError):p.install(self.d,[])
        self.assertEqual(target.read_bytes(),b'personal')
    def test_selected_but_empty(self):
        p.install(self.d,[])
        target=self.d/(p.NAME+'.4.1.binds')
        root=p.ET.parse(target).getroot()
        for key in p.KEYS:
            node=root.find('Humanoid'+key)
            node.remove(node.find('Primary'))
        target.write_bytes(p.ET.tostring(root))
        damaged=target.read_bytes()
        self.assertEqual(p.install(self.d,[]),18)
        self.assertEqual(p.verify(target),18)
        self.assertTrue(any(f.read_bytes()==damaged for f in (self.d.parent/'Quest3-Backup').glob('*.bak')))
        p.restore(self.d);self.assertEqual(self.start.read_bytes(),self.raw)
    def test_selected_but_missing_file(self):
        p.install(self.d,[])
        target=self.d/(p.NAME+'.4.1.binds')
        target.unlink()
        self.assertEqual(p.install(self.d,[]),18)
        self.assertTrue(target.is_file())
if __name__=='__main__':unittest.main()
