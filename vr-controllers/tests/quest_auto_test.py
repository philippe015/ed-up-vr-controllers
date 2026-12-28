import sys,unittest,threading
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import quest_auto as a
q=a.q

class TestAuto(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(a.keyboard_state(q.NEUTRAL),(set(),0,0))
        f=q.map_sample(q.Sample(left_stick=(0,1),right_trigger=1,pressed=frozenset(['a'])))
        self.assertEqual(a.keyboard_state(f),({17,57,256},0,0))
    def test_xbox(self):
        with patch.object(a,'xinput_slots',side_effect=[{0},{0,1}]),patch.object(q,'create_pad') as make:
            self.assertIs(a.xbox(threading.Event()),make.return_value)
    def test_no_xbox(self):
        stop=threading.Event();stop.set()
        with patch.object(a,'xinput_slots',return_value=set()),patch.object(q,'create_pad') as make:
            with self.assertRaises(RuntimeError):a.xbox(stop)
            make.return_value.close.assert_called_once()
    def test_session(self):
        for ready in (True,False):
            stop=threading.Event();stop.wait=lambda t:None
            src=Mock();src.dashboard.return_value=False;src.controllers.return_value=ready
            src.sample.return_value=(q.Sample(),'')
            src.scene.return_value=0
            launch=Mock(side_effect=lambda uri:stop.set())
            def status(fr,en):
                if not ready and 'Wake' in en:stop.set()
            with patch.dict(sys.modules,openvr=Mock()),patch.object(q,'SteamVRSource',return_value=src),patch.object(a,'xbox') as xbox:
                a.session(stop,status,False,launch)
                self.assertEqual(launch.call_count,int(ready))
                self.assertEqual(xbox.call_count,int(ready))
                if ready:xbox.return_value.close.assert_called_once()
                src.close.assert_called_once()

if __name__=='__main__':unittest.main()
