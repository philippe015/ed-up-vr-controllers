import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import quest_gamepad as q

class QuestGamepadTests(unittest.TestCase):
    def test_face_buttons_trigger_and_grips(self):
        frame=q.map_sample(q.Sample(left_trigger=1.,right_trigger=.01,left_grip=.7,right_grip=1.,pressed=frozenset(('a','b','x','y','left_click'))))
        self.assertEqual(frame.buttons,{'a','b','x','y','l3','lb','rb'})
        self.assertEqual(frame.axes[4:6],(255,0))
    def test_sticks(self):
        frame=q.map_sample(q.Sample(left_stick=(1.,0.),right_stick=(0.,1.)))
        self.assertEqual(frame.axes[:4],(32767,0,0,-32767))
        self.assertEqual(q.map_sample(q.Sample(left_stick=(.06,.06))),q.NEUTRAL)
        frame=q.map_sample(q.Sample(left_stick=(1.,1.)))
        self.assertLessEqual((frame.axes[0]**2+frame.axes[1]**2)**.5,32768)
    def test_dpad_and_menu_layer(self):
        frame=q.map_sample(q.Sample(left_stick=(-1.,1.),right_stick=(1.,1.),left_trigger=1.,right_grip=1.,pressed=frozenset(('left_click','right_click','a','b','x'))))
        self.assertEqual(frame.axes,(0,0,0,0,0,0,-1,-1))
        self.assertEqual(frame.buttons,{'start','back'})
    def test_invalid_input_neutral(self):
        for s in (q.Sample(left_trigger=float('nan')),q.Sample(left_stick=(float('inf'),0)),q.Sample(right_trigger=2.),q.Sample(pressed=frozenset(('unknown',)))):
            self.assertEqual(q.map_sample(s),q.NEUTRAL)
    def test_gate_requires_neutral_on_start_and_after_fault(self):
        gate=q.SafetyGate()
        active=q.Sample(left_stick=(0.,1.),pressed=frozenset(('a',)))
        for _ in range(25):self.assertEqual(gate.update(active),q.NEUTRAL)
        self.assertFalse(gate.ready)
        for _ in range(18):self.assertEqual(gate.update(q.Sample()),q.NEUTRAL)
        self.assertTrue(gate.ready);self.assertEqual(gate.update(active),q.map_sample(active))
        self.assertEqual(gate.update(active,False),q.NEUTRAL);self.assertFalse(gate.ready)
        self.assertEqual(gate.update(active),q.NEUTRAL)
        for _ in range(18):gate.update(q.Sample())
        self.assertTrue(gate.ready);self.assertEqual(gate.update(None),q.NEUTRAL);self.assertFalse(gate.ready)
    def test_scene_guard(self):
        with tempfile.TemporaryDirectory() as d:
            proc=Path(d);pid=123;(proc/str(pid)).mkdir()
            cmd=proc/str(pid)/'cmdline'
            cmd.write_bytes(b'C:\\Program Files\\Elite Dangerous\\EliteDangerous64.exe\0-arg\0')
            self.assertTrue(q.scene_is_elite(pid,proc))
            cmd.write_bytes(b'/usr/bin/other-game\0')
            self.assertFalse(q.scene_is_elite(pid,proc))
            self.assertFalse(q.scene_is_elite(0,proc))
            self.assertFalse(q.scene_is_elite(555,proc))
    def test_manifest_has_each_action_bound_once(self):
        manifest=json.loads((q.ASSET_DIR/'actions.json').read_text())
        binding=json.loads((q.ASSET_DIR/'bindings_oculus_touch.json').read_text())
        expected={q.ACTION_SET+'/in/'+action for action in (*q.ANALOG,*q.DIGITAL)}
        self.assertEqual({a['name'] for a in manifest['actions']},expected)
        outputs=[entry['output'] for src in binding['bindings'][q.ACTION_SET]['sources'] for entry in src['inputs'].values()]
        self.assertEqual(set(outputs),expected);self.assertEqual(len(outputs),len(expected))
        self.assertEqual(binding['controller_type'],'oculus_touch')
        self.assertEqual(manifest['default_bindings'][0]['binding_url'],'bindings_oculus_touch.json')
    def test_mock_virtual_pad_uses_only_gamepad_events_and_releases(self):
        class Device:
            def __init__(self,caps,**kwargs):self.caps=caps;self.kwargs=kwargs;self.events=[];self.closed=False
            def write(self,*args):self.events.append(args)
            def syn(self):self.events.append(('sync',))
            def close(self):self.closed=True
        e=SimpleNamespace(EV_KEY=1,EV_ABS=3,ABS_X=0,ABS_Y=1,ABS_RX=3,ABS_RY=4,ABS_Z=2,ABS_RZ=5,
            ABS_HAT0X=16,ABS_HAT0Y=17,BTN_SOUTH=304,BTN_EAST=305,BTN_NORTH=307,BTN_WEST=308,
            BTN_TL=310,BTN_TR=311,BTN_THUMBL=317,BTN_THUMBR=318,BTN_SELECT=314,BTN_START=315,BUS_USB=3)
        ev=SimpleNamespace(ecodes=e,AbsInfo=lambda *args:args,UInput=Device)
        pad=q.VirtualPad(ev);device=pad.device
        self.assertEqual(set(device.caps),{e.EV_KEY,e.EV_ABS})
        self.assertEqual((device.kwargs['vendor'],device.kwargs['product']),(0x045e,0x028e))
        self.assertEqual(pad.buttons['x'],307);self.assertEqual(pad.buttons['y'],308)
        pad.write(q.map_sample(q.Sample(pressed=frozenset(('a',)))))
        self.assertIn((e.EV_KEY,304,1),device.events)
        pad.close();self.assertTrue(device.closed);self.assertEqual(pad.previous,q.NEUTRAL)
        self.assertIn((e.EV_KEY,304,0),device.events[-19:])

    def test_mock_steamvr_input_action_set_and_disconnect(self):
        import ctypes
        class Active(ctypes.Structure):
            _fields_=[('ulActionSet',ctypes.c_uint64),('nPriority',ctypes.c_int32)]
        class Input:
            def __init__(self):self.sets=[];self.inactive=None;self.manifest=None
            def setActionManifestPath(self,path):self.manifest=path
            def getActionSetHandle(self,name):self.action_set=name;return 12
            def getActionHandle(self,name):return name.rsplit('/',1)[-1]
            def updateActionState(self,sets):self.sets.append(sets)
            def getAnalogActionData(self,key,device):return SimpleNamespace(bActive=key!=self.inactive,x=.5 if key=='left_trigger' else 0.,y=0.)
            def getDigitalActionData(self,key,device):return SimpleNamespace(bActive=key!=self.inactive,bState=key=='a')
        class System:
            def __init__(self):self.connected=True
            def getTrackedDeviceIndexForControllerRole(self,role):return role
            def isTrackedDeviceConnected(self,index):return self.connected
            def getStringTrackedDeviceProperty(self,index,prop):return 'oculus_touch'
        class Overlay:
            def __init__(self):self.destroyed=False
            def createOverlay(self,*args):return 42
            def destroyOverlay(self,handle):self.destroyed=True
            def isDashboardVisible(self):return False
        inputs=Input();system=System();overlay=Overlay();shutdown=[]
        vr=SimpleNamespace(VRApplication_Overlay=2,init=lambda _:system,VRInput=lambda:inputs,
          VRApplications=lambda:SimpleNamespace(getCurrentSceneProcessId=lambda:123),VROverlay=lambda:overlay,
          VRActiveActionSet_t=Active,TrackedControllerRole_LeftHand=1,TrackedControllerRole_RightHand=2,
          k_unTrackedDeviceIndexInvalid=0xffffffff,Prop_ControllerType_String=7000,shutdown=lambda:shutdown.append(True))
        source=q.SteamVRSource(vr)
        try:
            self.assertEqual(inputs.action_set,q.ACTION_SET)
            self.assertEqual(source.sets[0].nPriority,0x01000000)
            self.assertTrue(Path(inputs.manifest).is_file())
            sample,reason=source.sample();self.assertEqual(reason,'');self.assertEqual(sample.left_trigger,.5)
            self.assertIn('a',sample.pressed)
            inputs.inactive='left_stick';sample,reason=source.sample()
            self.assertIsNone(sample);self.assertIn('left_stick',reason);self.assertIn('oculus_touch',reason)
            system.connected=False;sample,reason=source.sample()
            self.assertIsNone(sample);self.assertIsNone(inputs.sets[-1])
        finally:source.close()
        self.assertTrue(overlay.destroyed);self.assertEqual(shutdown,[True])

    def test_runtime_preflight_xrizer_and_explicit_steamvr(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);cfg=base/'config'
            registry=cfg/'openvr/openvrpaths.vrpath';registry.parent.mkdir(parents=True)
            wivr=cfg/'openxr/1/active_runtime.json';wivr.parent.mkdir(parents=True)
            xrizer=base/'xrizer';xrizer.mkdir()
            registry.write_text(json.dumps({'runtime':[str(xrizer)]}))
            wivr.write_text(json.dumps({'runtime':{'name':'WiVRn','library_path':'libopenxr_wivrn.so'}}))
            info=q.openvr_environment({'XDG_CONFIG_HOME':str(cfg)},base,'linux')
            self.assertEqual(info['family'],'xrizer');self.assertEqual(info['openxr'],'WiVRn')
            steam=base/'SteamVR';(steam/'bin/linux64').mkdir(parents=True)
            (steam/'bin/linux64/vrclient.so').touch()
            self.assertFalse(q.steamvr_directory(steam,'linux'))
            (steam/'bin/linux64/vrserver').touch()
            self.assertTrue(q.steamvr_directory(steam,'linux'))
            info=q.openvr_environment({'XDG_CONFIG_HOME':str(cfg),'VR_OVERRIDE':str(steam)},base,'linux')
            self.assertEqual(info['family'],'steamvr');self.assertEqual(info['registered'],str(xrizer))
            self.assertEqual(info['openxr'],'WiVRn');self.assertEqual(json.loads(registry.read_text())['runtime'],[str(xrizer)])
    def test_openvr_registry_override_and_bad_json(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);registry=base/'override.vrpath';registry.write_text('{bad')
            env={'VR_PATHREG_OVERRIDE':str(registry),'VR_OVERRIDE':'/opt/opencomposite'}
            info=q.openvr_environment(env,base,'linux')
            self.assertEqual(info['family'],'opencomposite');self.assertEqual(info['registered'],'')
            self.assertEqual(info['registry'],str(registry))
    def test_windows_backend_axes_buttons_and_neutral(self):
        class Device:
            def __init__(self):self.reports=[];self.reset()
            def reset(self):self.state={'buttons':set()}
            def left_joystick(self,**v):self.state['left']=v
            def right_joystick(self,**v):self.state['right']=v
            def left_trigger(self,value):self.state['lt']=value
            def right_trigger(self,value):self.state['rt']=value
            def press_button(self,button):self.state['buttons'].add(button)
            def update(self):self.reports.append(self.state)
        names=('A','B','X','Y','LEFT_SHOULDER','RIGHT_SHOULDER','LEFT_THUMB','RIGHT_THUMB','BACK','START','DPAD_UP','DPAD_DOWN','DPAD_LEFT','DPAD_RIGHT')
        enum=SimpleNamespace(**{'XUSB_GAMEPAD_'+n:n for n in names})
        device=Device();pad=q.WindowsPad(SimpleNamespace(VX360Gamepad=lambda:device,XUSB_BUTTON=enum))
        pad.write(q.map_sample(q.Sample(left_stick=(0.,1.),right_stick=(0.,-1.),left_trigger=1.,right_grip=1.,pressed=frozenset(('a','b','x','y','left_click')))))
        self.assertEqual(device.state['left'],{'x_value':0,'y_value':32767})
        self.assertEqual(device.state['right']['y_value'],-32767)
        self.assertEqual(device.state['lt'],255);self.assertEqual(device.state['buttons'],{'A','B','X','Y','RIGHT_SHOULDER','LEFT_THUMB'})
        pad.write(q.map_sample(q.Sample(left_stick=(-1.,1.),pressed=frozenset(('left_click','right_click','a','b')))))
        self.assertEqual(device.state['buttons'],{'DPAD_LEFT','DPAD_UP','START','BACK'})
        pad.close();self.assertIsNone(pad.device)
        self.assertEqual(device.state['buttons'],set());self.assertEqual(device.state['lt'],0)
        self.assertEqual(device.state['left'],{'x_value':0,'y_value':0})

    def test_windows_runtime_and_scene(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);cfg=base/'openvr';cfg.mkdir()
            steam=base/'SteamVR';(steam/'bin/win64').mkdir(parents=True)
            (steam/'bin/win64/vrclient_x64.dll').touch();(steam/'bin/win64/vrserver.exe').touch()
            (cfg/'openvrpaths.vrpath').write_text(json.dumps({'runtime':[str(steam)]}))
            xr=base/'steamxr_win64.json';xr.write_text(json.dumps({'runtime':{'name':'SteamVR'}}))
            info=q.openvr_environment({'LOCALAPPDATA':str(base),'XR_RUNTIME_JSON':str(xr)},base,'win32')
            self.assertEqual(info['family'],'steamvr');self.assertEqual(info['openxr'],'SteamVR')
            self.assertTrue(q.is_elite_image('C:/Games/EliteDangerous64.exe'))
            self.assertFalse(q.is_elite_image('C:/Games/EliteDangerous64.exe.bak'))

    def test_probe_does_not_initialize_openvr(self):
        from unittest.mock import patch
        from io import StringIO
        pad=SimpleNamespace(close=lambda:None)
        with patch.object(q.sys,'platform','win32'),patch.object(q,'create_pad',return_value=pad),patch.object(q,'openvr_environment',return_value={}),patch.object(q,'environment_report',return_value='probe'),patch.object(q.signal,'signal') as sig,patch.object(q.time,'sleep',side_effect=lambda _:sig.call_args_list[0].args[1]()),patch.object(q.sys,'stdout',StringIO()):
            self.assertEqual(q.main(['--probe']),0)
if __name__=='__main__':unittest.main()
