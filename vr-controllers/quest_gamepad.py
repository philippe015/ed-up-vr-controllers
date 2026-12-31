"""Experimental SteamVR Quest Touch -> Windows/Linux Xbox-layout virtual gamepad.

No game DLLs, no keyboard/mouse synthesis, no game binding files modified.
Optional backends: evdev/uinput on Linux, vgamepad with existing ViGEmBus on Windows.
"""
import argparse
from dataclasses import dataclass
import math
import json
import importlib.util
import os
from pathlib import Path
import signal
import sys
import time

ACTION_SET = '/actions/quest_gamepad'
ANALOG = {'left_stick':'vector2', 'right_stick':'vector2', 'left_trigger':'vector1', 'right_trigger':'vector1',
          'left_grip':'vector1','right_grip':'vector1'}
DIGITAL = ('a','b','x','y','left_click','right_click')
AXES=('lx','ly','rx','ry','lt','rt','hatx','haty')
BUTTONS=('a','b','x','y','lb','rb','l3','r3','back','start')
TICK=1/60
ASSET_DIR=Path(__file__).resolve().with_name('quest-gamepad')

@dataclass(frozen=True)
class Sample:
    left_stick: tuple=(0.,0.)
    right_stick: tuple=(0.,0.)
    left_trigger: float=0.
    right_trigger: float=0.
    left_grip: float=0.
    right_grip: float=0.
    pressed: frozenset=frozenset()

    def valid(self):
        try:
            return (len(self.left_stick)==len(self.right_stick)==2
                    and all(math.isfinite(x) and -1.01<=x<=1.01 for x in (*self.left_stick,*self.right_stick))
                    and all(math.isfinite(x) and -0.01<=x<=1.01 for x in (self.left_trigger,self.right_trigger,self.left_grip,self.right_grip))
                    and self.pressed.issubset(DIGITAL))
        except (TypeError,ValueError,AttributeError):return False

    def neutral(self):
        return (self.valid() and not self.pressed
                and math.hypot(*self.left_stick)<.15 and math.hypot(*self.right_stick)<.15
                and max(self.left_trigger,self.right_trigger,self.left_grip,self.right_grip)<.1)

@dataclass(frozen=True)
class PadFrame:
    axes: tuple=(0,)*len(AXES)
    buttons: frozenset=frozenset()

NEUTRAL=PadFrame()

def stick(x,y):
    # Circular deadzone, positive OpenVR Y (up) -> negative Linux gamepad Y.
    length=math.hypot(x,y)
    if length<=.15:return (0,0)
    magnitude=min(1.,(length-.15)/.85)
    return (round(32767*magnitude*x/length),round(-32767*magnitude*y/length))

def trigger(value):
    return round(255*max(0.,min(1.,(value-.05)/.95)))

def map_sample(s):
    if not s.valid():return NEUTRAL
    # Hold both thumbstick clicks for a D-pad / menu layer. No simultaneous
    # L3+R3 output. All other controls neutral in this layer.
    if {'left_click','right_click'}.issubset(s.pressed):
        x,y=s.left_stick
        hatx=1 if x>.55 else -1 if x<-.55 else 0
        haty=-1 if y>.55 else 1 if y<-.55 else 0
        buttons=frozenset(k for k,src in (('start','a'),('back','b')) if src in s.pressed)
        return PadFrame((0,0,0,0,0,0,hatx,haty),buttons)
    buttons=set(s.pressed.intersection(('a','b','x','y')))
    if 'left_click' in s.pressed:buttons.add('l3')
    if 'right_click' in s.pressed:buttons.add('r3')
    if s.left_grip>=.55:buttons.add('lb')
    if s.right_grip>=.55:buttons.add('rb')
    return PadFrame((*stick(*s.left_stick),*stick(*s.right_stick),trigger(s.left_trigger),trigger(s.right_trigger),0,0),frozenset(buttons))

class SafetyGate:
    """Fail closed on inactive/invalid input or lost game scene; rearm at neutral."""
    def __init__(self):self.ready=False;self.count=0
    def update(self,sample,allowed=True):
        if not allowed or sample is None or not sample.valid():
            self.ready=False;self.count=0;return NEUTRAL
        if not self.ready:
            self.count=self.count+1 if sample.neutral() else 0
            if self.count>=18:self.ready=True
            return NEUTRAL
        return map_sample(sample)

def windows_process_image(pid):
    """Query the image name only; no memory access or elevated privileges."""
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=(wintypes.DWORD,wintypes.BOOL,wintypes.DWORD)
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes=(wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD))
    kernel.QueryFullProcessImageNameW.restype=wintypes.BOOL
    kernel.CloseHandle.argtypes=(wintypes.HANDLE,)
    kernel.CloseHandle.restype=wintypes.BOOL
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:return ''
    try:
        name=ctypes.create_unicode_buffer(32768)
        size=wintypes.DWORD(len(name))
        return name.value if kernel.QueryFullProcessImageNameW(handle,0,name,ctypes.byref(size)) else ''
    finally:kernel.CloseHandle(handle)

def is_elite_image(path):
    return path.strip('"').replace(chr(92),'/').rsplit('/',1)[-1].casefold()=='elitedangerous64.exe'

def scene_is_elite(pid,proc=None):
    """Require the actual EliteDangerous64.exe command line on the scene PID."""
    if type(pid) is not int or pid<=0:return False
    if proc is None and sys.platform=='win32':
        try:return is_elite_image(windows_process_image(pid))
        except (OSError,ValueError):return False
    if proc is None:proc=Path('/proc')
    try:
        # Only read this single PID; no broad process/disk polling.
        with (proc/str(pid)/'cmdline').open('rb') as f:raw=f.read(131073)
        if len(raw)>131072:return False
        for part in raw.split(b'\0'):
            name=part.decode('utf-8','replace').strip('"').replace('\\','/').rsplit('/',1)[-1]
            if name.casefold()=='elitedangerous64.exe':return True
    except OSError:pass
    return False

def bounded_json(path):
    try:
        with Path(path).open('rb') as f:raw=f.read(1024*1024+1)
        if len(raw)>1024*1024:return {}
        data=json.loads(raw.decode('utf-8-sig'))
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError,TypeError):return {}

def openvr_environment(env=None,home=None,platform_name=None):
    """Report the selected OpenVR runtime without loading or changing it."""
    if env is None:env=os.environ
    if home is None:home=Path.home()
    platform_name=platform_name or sys.platform
    windows=platform_name=='win32'
    config=Path(env.get('LOCALAPPDATA') or Path(home)/'AppData/Local') if windows else Path(env.get('XDG_CONFIG_HOME') or Path(home)/'.config')
    registry=Path(env.get('VR_PATHREG_OVERRIDE') or config/'openvr/openvrpaths.vrpath')
    runtime=bounded_json(registry).get('runtime')
    registered=runtime[0] if isinstance(runtime,list) and runtime and isinstance(runtime[0],str) else ''
    override=env.get('VR_OVERRIDE','')
    selected=override or registered
    family='unknown'
    if selected:
        # A symlink can hide the actual compatibility runtime's name.
        try:resolved=str(Path(selected).resolve())
        except (OSError,RuntimeError,ValueError):resolved=selected
        description=(selected+' '+resolved).casefold()
        if 'xrizer' in description:family='xrizer'
        elif 'opencomposite' in description or 'openovr' in description:family='opencomposite'
        elif steamvr_directory(selected,platform_name):family='steamvr'
    manifest=env.get('XR_RUNTIME_JSON')
    if not manifest and windows and sys.platform=='win32':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Khronos\OpenXR\1',0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
                manifest=winreg.QueryValueEx(key,'ActiveRuntime')[0]
        except OSError:pass
    if not manifest and not windows:manifest=str(config/'openxr/1/active_runtime.json')
    xr=bounded_json(manifest).get('runtime') if manifest else None
    xr=xr if isinstance(xr,dict) else {}
    name=xr.get('name') or xr.get('library_path') or 'unknown'
    return {'registry':str(registry),'registered':registered,'override':override,'selected':selected,
            'family':family,'openxr_manifest':str(manifest or 'unknown'),'openxr':str(name),'platform':platform_name}

def steamvr_directory(path,platform_name=None):
    try:
        root=Path(path).expanduser().resolve()
        if (platform_name or sys.platform)=='win32':
            return (root.is_dir() and (root/'bin/win64/vrclient_x64.dll').is_file()
                    and (root/'bin/win64/vrserver.exe').is_file())
        return (root.is_dir() and (root/'bin/linux64/vrclient.so').is_file()
                and (root/'bin/linux64/vrserver').is_file())
    except (OSError,RuntimeError,ValueError,TypeError):return False

def environment_report(info):
    backend=('Windows virtual Xbox backend (vgamepad): '
             +('installed (driver not checked)' if importlib.util.find_spec('vgamepad') else 'not installed')
             if info['platform']=='win32' else '/dev/uinput writable: '+('yes' if os.access('/dev/uinput',os.W_OK) else 'no'))
    return ('OpenVR registry: '+info['registry']+'\n'
            'OpenVR registered runtime: '+(info['registered'] or 'not found')+'\n'
            'VR_OVERRIDE: '+(info['override'] or 'not set')+'\n'
            'Effective OpenVR: '+(info['selected'] or 'unknown')+' ['+info['family']+']\n'
            'OpenXR manifest: '+info['openxr_manifest']+'\n'
            'OpenXR runtime: '+info['openxr']+'\n'
            +backend)

class SteamVRSource:
    """SteamVR Input overlay. No new OpenXR scene or game hooks."""
    def __init__(self,vr):
        self.vr=vr;self.initialized=False;self.overlay=None;self.active=False
        try:
            self.system=vr.init(vr.VRApplication_Overlay);self.initialized=True
            self.input=vr.VRInput()
            self.input.setActionManifestPath(str(ASSET_DIR/'actions.json'))
            self.apps=vr.VRApplications();self.overlays=vr.VROverlay()
            self.overlay=self.overlays.createOverlay('io.philippe015.edup.questgamepad','ED-UP Quest Gamepad')
            self.sets=(vr.VRActiveActionSet_t*1)()
            self.sets[0].ulActionSet=self.input.getActionSetHandle(ACTION_SET)
            # SteamVR's opt-in experimental global overlay input priority.
            # Do NOT modify the setting automatically.
            self.sets[0].nPriority=0x01000000
            self.handles={k:self.input.getActionHandle(ACTION_SET+'/in/'+k) for k in (*ANALOG,*DIGITAL)}
        except BaseException:
            self.close();raise
    def scene(self):return int(self.apps.getCurrentSceneProcessId())
    def dashboard(self):
        try:return bool(self.overlays and self.overlays.isDashboardVisible())
        except Exception:return False
    def controller_types(self):
        names=[]
        for role in (self.vr.TrackedControllerRole_LeftHand,self.vr.TrackedControllerRole_RightHand):
            try:
                i=self.system.getTrackedDeviceIndexForControllerRole(role)
                names.append(str(self.system.getStringTrackedDeviceProperty(i,self.vr.Prop_ControllerType_String)))
            except Exception:names.append('unknown')
        return '/'.join(names)
    def controllers(self):
        vr=self.vr
        indices=[self.system.getTrackedDeviceIndexForControllerRole(role)
                 for role in (vr.TrackedControllerRole_LeftHand,vr.TrackedControllerRole_RightHand)]
        return indices[0]!=indices[1] and all(i!=vr.k_unTrackedDeviceIndexInvalid and self.system.isTrackedDeviceConnected(i) for i in indices)
    def deactivate(self):
        if self.active:
            self.input.updateActionState(None)
            self.active=False
    def sample(self):
        if not self.controllers():self.deactivate();return None,'Deux contrôleurs non détectés / Both controllers not detected'
        self.active=True;self.input.updateActionState(self.sets)
        values={};pressed=set();missing=[]
        for k,kind in ANALOG.items():
            value=self.input.getAnalogActionData(self.handles[k],0)
            if not value.bActive:missing.append(k)
            values[k]=(float(value.x),float(value.y)) if kind=='vector2' else float(value.x)
        for k in DIGITAL:
            value=self.input.getDigitalActionData(self.handles[k],0)
            if not value.bActive:missing.append(k)
            if value.bState:pressed.add(k)
        if missing:return None,'Actions SteamVR inactives / Inactive SteamVR actions ('+self.controller_types()+'): '+', '.join(missing)
        s=Sample(**values,pressed=frozenset(pressed))
        return (s,'') if s.valid() else (None,'Entrée invalide / Invalid input')
    def close(self):
        if self.initialized:
            try:self.deactivate()
            except Exception:pass
            if self.overlay is not None:
                try:self.overlays.destroyOverlay(self.overlay)
                except Exception:pass
            self.vr.shutdown();self.initialized=False

class VirtualPad:
    """Linux evdev/uinput Xbox 360-compatible layout. Only gamepad events."""
    def __init__(self,evdev):
        self.evdev=evdev;e=evdev.ecodes
        self.axes=dict(zip(AXES,(e.ABS_X,e.ABS_Y,e.ABS_RX,e.ABS_RY,e.ABS_Z,e.ABS_RZ,e.ABS_HAT0X,e.ABS_HAT0Y)))
        self.buttons=dict(zip(BUTTONS,(e.BTN_SOUTH,e.BTN_EAST,e.BTN_NORTH,e.BTN_WEST,e.BTN_TL,e.BTN_TR,e.BTN_THUMBL,e.BTN_THUMBR,e.BTN_SELECT,e.BTN_START)))
        # X (west) and Y (north) are Xbox's physical positions. Linux aliases
        # BTN_X/BTN_Y differ from label names; the Xbox-compatible event codes
        # are BTN_NORTH (307 = X) and BTN_WEST (308 = Y) as in xpad.
        abs_caps=[]
        for k,code in self.axes.items():
            lo,hi=(-32768,32767) if k in ('lx','ly','rx','ry') else ((0,255) if k in ('lt','rt') else (-1,1))
            abs_caps.append((code,evdev.AbsInfo(0,lo,hi,0,0,0)))
        self.device=evdev.UInput({e.EV_KEY:list(self.buttons.values()),e.EV_ABS:abs_caps},
            name='ED-UP Quest Xbox Virtual Gamepad',vendor=0x045e,product=0x028e,version=0x0114,bustype=e.BUS_USB,phys='edup/quest-gamepad')
        self.previous=None
        try:self.write(NEUTRAL)
        except BaseException:self.device.close();raise
    def write(self,frame):
        if frame==self.previous:return
        e=self.evdev.ecodes
        for k,v in zip(AXES,frame.axes):self.device.write(e.EV_ABS,self.axes[k],v)
        for k,code in self.buttons.items():self.device.write(e.EV_KEY,code,int(k in frame.buttons))
        self.device.syn();self.previous=frame
    def close(self):
        try:self.write(NEUTRAL)
        finally:self.device.close()

class WindowsPad:
    """Optional vgamepad XInput device. ViGEmBus must already be installed."""
    def __init__(self,vg):
        self.vg=vg;self.device=vg.VX360Gamepad();self.previous=None
        try:self.write(NEUTRAL)
        except BaseException:
            self.device=None
            raise
    def write(self,frame):
        if frame==self.previous:return
        device=self.device
        lx,ly,rx,ry,lt,rt,hx,hy=frame.axes
        device.reset()
        # PadFrame follows Linux coordinates; XInput positive Y means up.
        device.left_joystick(x_value=lx,y_value=max(-32768,min(32767,-ly)))
        device.right_joystick(x_value=rx,y_value=max(-32768,min(32767,-ry)))
        device.left_trigger(value=lt);device.right_trigger(value=rt)
        names=dict(zip(BUTTONS,('A','B','X','Y','LEFT_SHOULDER','RIGHT_SHOULDER','LEFT_THUMB','RIGHT_THUMB','BACK','START')))
        pressed=[names[b] for b in sorted(frame.buttons)]
        if hx:pressed.append('DPAD_RIGHT' if hx>0 else 'DPAD_LEFT')
        if hy:pressed.append('DPAD_DOWN' if hy>0 else 'DPAD_UP')
        for name in pressed:
            device.press_button(button=getattr(self.vg.XUSB_BUTTON,'XUSB_GAMEPAD_'+name))
        device.update();self.previous=frame
    def close(self):
        try:self.write(NEUTRAL)
        finally:
            # Release the vgamepad object (CPython destroys the virtual target).
            self.device=None

def create_pad():
    if sys.platform=='win32':
        try:
            import vgamepad
            return WindowsPad(vgamepad)
        except Exception as e:
            raise RuntimeError('Manette Xbox virtuelle indisponible / Virtual Xbox unavailable. '
                'Requires vgamepad and an existing working ViGEmBus driver. No driver installed automatically. '
                'Read quest-gamepad/README.md. '+type(e).__name__+': '+str(e)) from e
    import evdev
    return VirtualPad(evdev)

def main(argv=None):
    parser=argparse.ArgumentParser(description='ED-UP Quest 3 / Xbox-layout SteamVR bridge (Windows/Linux experimental)')
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--diagnose',action='store_true',help='No virtual gamepad, inspect mapped SteamVR actions')
    modes.add_argument('--run',action='store_true',help='Create a virtual Xbox-layout gamepad, only output in Elite VR scene')
    modes.add_argument('--probe',action='store_true',help='Create a neutral virtual device without VR; inspect in joy.cpl or Linux input settings')
    modes.add_argument('--environment',action='store_true',help='Read runtime paths and uinput permission without initializing VR')
    parser.add_argument('--steamvr-path',type=Path,help='Explicit SteamVR installation folder for this process only; use only with the game running through SteamVR')
    parser.add_argument('--stop-on-stdin',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args(argv)
    if sys.platform not in ('linux','win32'):parser.error('Windows and Linux only.')
    windows=sys.platform=='win32'
    if args.steamvr_path:
        if not steamvr_directory(args.steamvr_path):parser.error('SteamVR installation folder invalid (native client/server files missing).')
        os.environ['VR_OVERRIDE']=str(args.steamvr_path.expanduser().resolve())
    info=openvr_environment()
    print(environment_report(info),flush=True)
    if args.environment:return 0
    if not windows and os.geteuid()==0:parser.error('Run as your normal desktop user, not root.')
    if not args.probe and info['family'] in ('xrizer','opencomposite'):
        print('Runtime incompatible / Incompatible runtime: '+info['family']+'. Ce pont utilise SteamVR Overlay, pas XRizer/OpenComposite. Aucun changement de configuration effectué. / This bridge requires native SteamVR Overlay. No configuration changed.',flush=True)
        print('Utiliser SteamVR pour le jeu ET le pont, ou conserver WiVRn en attendant une intégration OpenXR native. / Use SteamVR for BOTH game and bridge, or keep WiVRn pending native OpenXR integration.',flush=True)
        return 5
    if (args.run or args.probe) and not windows and not os.access('/dev/uinput',os.W_OK):
        print('Accès uinput refusé / uinput permission denied. Check local-seat permissions; do not run as root.',flush=True);return 3
    try:
        if not args.probe:import openvr
    except ImportError as e:
        print('Dépendance manquante / Missing dependency:',e,'— see quest-gamepad/README.md',flush=True);return 2
    source=None;pad=None;gate=SafetyGate();stop=False;last_status=None;last_frame=None
    def request_stop(*_):
        nonlocal stop
        stop=True
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,request_stop)
    if args.stop_on_stdin:
        import threading
        def listen():
            sys.stdin.readline()
            request_stop()
        threading.Thread(target=listen,daemon=True).start()
    def report(message):
        nonlocal last_status
        if message!=last_status:print(message,flush=True);last_status=message
    try:
        if args.probe or args.run:
            pad=create_pad()
            print('Manette virtuelle créée / Virtual gamepad created. Déconnecter la manette Xbox physique pour le premier essai.',flush=True)
        if args.probe:
            print('TEST NEUTRE / NEUTRAL TEST: '+('ouvrir joy.cpl / open joy.cpl' if windows else 'check Linux input devices')+'. Aucun mouvement / No input. Ctrl+C to stop.',flush=True)
            while not stop:time.sleep(.1)
            return 0
        source=SteamVRSource(openvr)
        if args.diagnose:print('Diagnostic uniquement / Diagnostic only (no virtual device).',flush=True)
        print('SteamVR: enable global input from overlays manually if actions are inactive. Ctrl+C to stop.',flush=True)
        while not stop:
            pid=source.scene();elite=scene_is_elite(pid)
            allowed=(elite or (args.diagnose and pid==0)) and not source.dashboard()
            if not allowed:
                if pad:pad.write(gate.update(None,False))
                source.deactivate()
                report('En attente d’Elite au premier plan VR / Waiting for Elite VR scene (dashboard closed), PID '+str(pid))
            else:
                sample,reason=source.sample()
                if reason:
                    if pad:pad.write(gate.update(None,False))
                    report(reason)
                elif args.diagnose:
                    report('Actions Quest actives / Quest actions active')
                    frame=map_sample(sample)
                    if frame!=last_frame:print('Axes:',frame.axes,'Buttons:',','.join(sorted(frame.buttons)) or '-',flush=True);last_frame=frame
                else:
                    frame=gate.update(sample,True);pad.write(frame)
                    report('Quest → Xbox actif / active' if gate.ready else 'Relâchez sticks, gâchettes et boutons / Release controls to arm')
            time.sleep(TICK)
        return 0
    except PermissionError as e:
        print('Accès refusé / Access denied:',e,'— check backend permissions; do not elevate the bridge.',flush=True);return 3
    except Exception as e:
        print('Pont interrompu / Bridge stopped:',type(e).__name__+':',str(e) or repr(e),flush=True);return 4
    finally:
        try:
            if pad:pad.close()
        finally:
            if source:source.close()

if __name__=='__main__':raise SystemExit(main())
