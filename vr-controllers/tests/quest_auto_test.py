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
    def test_session(self):
        for ready in (True,False):
            stop=threading.Event();stop.wait=lambda t:None
            src=Mock();src.dashboard.return_value=False;src.controllers.return_value=ready
            src.sample.return_value=(q.Sample(),'')
            src.scene.return_value=0
            launch=Mock(side_effect=lambda uri:stop.set())
            def status(fr,en):
                if not ready and 'Wake' in en:stop.set()
            with patch.dict(sys.modules,openvr=Mock()),patch.object(q,'SteamVRSource',return_value=src),patch.object(a,'Keyboard') as keyboard:
                a.session(stop,status,launch)
                self.assertEqual(launch.call_count,int(ready))
                self.assertEqual(keyboard.call_count,int(ready))
                if ready:keyboard.return_value.close.assert_called_once()
                src.close.assert_called_once()

    def test_touch_diagnostic_without_output(self):
        stop=threading.Event()
        src=Mock();src.dashboard.return_value=False;src.controllers.return_value=True
        src.sample.return_value=(q.Sample(pressed=frozenset(['a','x'])),'')
        src.scene.return_value=0
        launch=Mock()
        def status(fr,en):
            if 'a + x' in en:stop.set()
        with patch.dict(sys.modules,openvr=Mock()),patch.object(q,'SteamVRSource',return_value=src),patch.object(a,'Keyboard') as keyboard:
            a.session(stop,status,launch,testing=True)
            launch.assert_not_called();keyboard.assert_not_called()
    def test_tool_layer(self):
        for stick,code in [((0,1),4),((-1,0),5),((1,0),6),((0,-1),35)]:
            f=q.map_sample(q.Sample(left_stick=stick,pressed=frozenset(['left_click','right_click'])))
            self.assertEqual(a.keyboard_state(f),({code},0,0))
if __name__=='__main__':unittest.main()
