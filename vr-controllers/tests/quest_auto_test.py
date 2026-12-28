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
            with patch.object(a,'foreground_pid',return_value=0),patch.dict(sys.modules,openvr=Mock()),patch.object(a,'TouchSource',return_value=src),patch.object(a,'Keyboard') as keyboard:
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
        with patch.object(a,'foreground_pid',return_value=0),patch.dict(sys.modules,openvr=Mock()),patch.object(a,'TouchSource',return_value=src),patch.object(a,'Keyboard') as keyboard:
            a.session(stop,status,launch,testing=True)
            launch.assert_not_called();keyboard.assert_not_called()
    def test_tool_layer(self):
        for stick,code in [((0,1),4),((-1,0),5),((1,0),6),((0,-1),35)]:
            f=q.map_sample(q.Sample(left_stick=stick,pressed=frozenset(['left_click','right_click'])))
            self.assertEqual(a.keyboard_state(f),({code},0,0))
    def test_attach_meta_scene_mismatch_and_focus_loss(self):
        stop=threading.Event()
        src=Mock();src.controllers.return_value=True;src.dashboard.return_value=False
        src.scene.return_value=999;src.diagnostic='SteamVR'
        src.sample.side_effect=[(q.Sample(),'')]*18+[(q.Sample(pressed=frozenset(['a'])),'')]
        reports=[];launch=Mock()
        def tick(t):
            if len(reports)>2 or (reports and reports[-1][3]>=1):stop.set()
        stop.wait=tick
        with patch.object(a,'foreground_pid',return_value=123),patch.object(q,'scene_is_elite',side_effect=lambda pid:pid==123),patch.dict(sys.modules,openvr=Mock()),patch.object(a,'TouchSource',return_value=src),patch.object(a,'send') as send:
            a.session(stop,lambda *args:None,launch,attach=True,report=reports.append)
            launch.assert_not_called()
            self.assertEqual(reports[-1][:5],(True,True,1,1,'a'))
            self.assertEqual(send.call_count,2)
    def test_no_commands_outside_game(self):
        stop=threading.Event();src=Mock();src.controllers.return_value=True;src.dashboard.return_value=False
        src.scene.return_value=123
        with patch.object(a,'foreground_pid',return_value=999),patch.object(q,'scene_is_elite',side_effect=lambda pid:pid==123),patch.dict(sys.modules,openvr=Mock()),patch.object(a,'TouchSource',return_value=src),patch.object(a,'send') as send:
            a.session(stop,lambda *args:stop.set(),attach=True)
            send.assert_not_called();src.sample.assert_not_called()
class TestLink(unittest.TestCase):
    def setUp(self):
        from types import SimpleNamespace as N
        self.s=a.TouchSource.__new__(a.TouchSource)
        s=self.s
        s.vr=N(TrackedControllerRole_LeftHand=1,TrackedControllerRole_RightHand=2,k_unTrackedDeviceIndexInvalid=999,k_unMaxTrackedDeviceCount=3,TrackedDeviceClass_Controller=2,Prop_ControllerRoleHint_Int32=3007,Prop_ControllerType_String=7000,Prop_Axis0Type_Int32=3002)
        s.system=Mock()
        s.system.getTrackedDeviceIndexForControllerRole.side_effect=lambda role:role
        s.system.isTrackedDeviceConnected.side_effect=lambda i:i in (1,2)
        s.system.getTrackedDeviceClass.return_value=2
        s.system.getInt32TrackedDeviceProperty.side_effect=lambda i,prop:i if prop==3007 else {3002:3,3003:2}.get(prop,0)
        s.system.getStringTrackedDeviceProperty.return_value='oculus_touch'
        s.system.getControllerState.side_effect=lambda i:(True,N(ulButtonPressed=128,rAxis=[N(x=.4,y=.2),N(x=.6,y=0)]))
        s.cache={};s.handles={};s.error='';s.route=None;s.sets=[];s.input=Mock()
    def test_raw(self):
        sample,reason=self.s.sample()
        self.assertEqual(reason,'');self.assertEqual(sample.pressed,{'a','x'})
        self.assertEqual(sample.left_trigger,.6)
        self.assertEqual(sample.right_stick,(.4,.2))
    def test_roles(self):
        self.s.system.getTrackedDeviceIndexForControllerRole.side_effect=lambda role:999
        self.assertEqual(self.s.hands(),[1,2])
    def test_disconnected(self):
        self.s.system.isTrackedDeviceConnected.side_effect=lambda i:i==1
        self.assertIsNone(self.s.sample()[0])
        self.assertIn('D/R —',self.s.hand_status)
    def test_partial(self):
        self.s.handles={'left_stick':1,'right_stick':2,'x':3}
        self.s.system.getControllerState.side_effect=None
        self.s.system.getControllerState.return_value=(False,None)
        self.s.input.getAnalogActionData.return_value=Mock(bActive=True,x=.3,y=.1)
        self.s.input.getDigitalActionData.return_value=Mock(bActive=True,bState=True)
        sample,reason=self.s.sample()
        self.assertEqual(reason,'');self.assertEqual(sample.pressed,{'x'})
        self.assertEqual(sample.left_grip,0);self.assertIn('left_grip',self.s.diagnostic)
    def test_invalid_raw(self):
        self.s.system.getControllerState.side_effect=None
        self.s.system.getControllerState.return_value=(False,None)
        self.assertIsNone(self.s.sample()[0])
    def test_active_action_overrides_raw(self):
        self.s.handles={'a':3}
        self.s.input.getDigitalActionData.return_value=Mock(bActive=True,bState=False)
        self.assertEqual(self.s.sample()[0].pressed,{'x'})
if __name__=='__main__':unittest.main()
