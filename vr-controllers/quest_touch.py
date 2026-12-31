"""Quest Link through SteamVR. Never substitute one hand for the other."""
import quest_gamepad as q

def direct(state,side,stick=0,trigger=1):
    buttons=int(state.ulButtonPressed)
    def down(bit):return bool(buttons & (1<<bit))
    names=('x','y') if side=='left' else ('a','b')
    axis=state.rAxis[stick]
    return {side+'_stick':(float(axis.x),float(axis.y)),
            side+'_trigger':float(state.rAxis[trigger].x),
            side+'_grip':float(down(2)),
            names[0]:down(7),names[1]:down(1),side+'_click':down(32+stick)}

class TouchSource(q.SteamVRSource):
    def __init__(self,vr):
        self.vr=vr;self.initialized=False;self.overlay=None;self.active=False
        self.handles={};self.error='';self.cache={};self.diagnostic='';self.route=None
        try:
            # Background apps can read controllers while Elite owns the scene.
            try:self.system=vr.init(vr.VRApplication_Background)
            except Exception:self.system=vr.init(vr.VRApplication_Overlay)
            self.initialized=True
            self.apps=vr.VRApplications();self.overlays=None;self.overlay=None
            try:
                self.overlays=vr.VROverlay()
                self.overlay=self.overlays.createOverlay('io.philippe015.questtouch.v22','Quest 3 Odyssey Touch')
            except Exception as e:self.error=type(e).__name__
            try:
                self.input=vr.VRInput()
                self.input.setActionManifestPath(str(q.ASSET_DIR/'actions.json'))
                self.sets=(vr.VRActiveActionSet_t*1)()
                self.sets[0].ulActionSet=self.input.getActionSetHandle(q.ACTION_SET)
                self.sets[0].nPriority=0x01000000
                for name in (*q.ANALOG,*q.DIGITAL):
                    try:self.handles[name]=self.input.getActionHandle(q.ACTION_SET+'/in/'+name)
                    except Exception as e:self.error=type(e).__name__
            except Exception as e:self.error=type(e).__name__
        except BaseException:
            self.close();raise
    def deactivate(self):
        try:super().deactivate()
        except Exception:self.active=False
    def hands(self):
        v=self.vr;s=self.system
        roles=(v.TrackedControllerRole_LeftHand,v.TrackedControllerRole_RightHand)
        ids=[s.getTrackedDeviceIndexForControllerRole(role) for role in roles]
        ids=[i if i!=v.k_unTrackedDeviceIndexInvalid and s.isTrackedDeviceConnected(i) else None for i in ids]
        if ids[0]==ids[1]:ids=[None,None]
        if None in ids:
            for i in range(v.k_unMaxTrackedDeviceCount):
                if i in ids or not s.isTrackedDeviceConnected(i) or s.getTrackedDeviceClass(i)!=v.TrackedDeviceClass_Controller:continue
                try:role=s.getInt32TrackedDeviceProperty(i,v.Prop_ControllerRoleHint_Int32)
                except Exception:continue
                if role in roles and ids[roles.index(role)] is None:ids[roles.index(role)]=i
        self.hand_status='G/L '+('OK' if ids[0]!=None else '—')+'  •  D/R '+('OK' if ids[1]!=None else '—')
        return ids
    def controllers(self):
        self.ids=self.hands()
        if None in self.ids:self.cache.clear();return False
        return True
    def layout(self,i):
        if i not in self.cache:
            v=self.vr;s=self.system
            kind=s.getStringTrackedDeviceProperty(i,v.Prop_ControllerType_String)
            if 'touch' not in kind.lower() and 'oculus' not in kind.lower():return None
            axes=[]
            for n in range(5):
                try:axes.append(s.getInt32TrackedDeviceProperty(i,v.Prop_Axis0Type_Int32+n))
                except Exception:axes.append(0)
            stick=axes.index(3) if 3 in axes else 0
            trigger=axes.index(2) if 2 in axes else 1
            if stick==trigger:return None
            self.cache[i]=(stick,trigger)
        return self.cache[i]
    def sample(self,testing=False):
        if not self.controllers():return None,self.hand_status
        data={};fallback=set()
        if self.handles:
            try:
                self.active=True;self.input.updateActionState(self.sets)
                for k,handle in self.handles.items():
                    try:
                        if k in q.DIGITAL:
                            val=self.input.getDigitalActionData(handle,0)
                            if val.bActive:data[k]=bool(val.bState)
                        else:
                            val=self.input.getAnalogActionData(handle,0)
                            if val.bActive:data[k]=(float(val.x),float(val.y)) if q.ANALOG[k]=='vector2' else float(val.x)
                    except Exception as e:self.error=type(e).__name__
            except Exception as e:self.error=type(e).__name__
        for side,i in zip(('left','right'),self.ids):
            try:
                layout=self.layout(i)
                if layout is None:continue
                ok,raw=self.system.getControllerState(i)
                if not ok:continue
                for k,value in direct(raw,side,*layout).items():
                    if k not in data:
                        data[k]=value;fallback.add(k)
            except Exception as e:self.error=type(e).__name__
        missing=sorted((set(q.ANALOG)|set(q.DIGITAL))-data.keys())
        self.diagnostic=self.hand_status+' • '+('OpenVR direct + SteamVR' if fallback else 'SteamVR Input')
        if missing:self.diagnostic+=' • indisponible / unavailable: '+', '.join(missing)
        if self.error and missing:self.diagnostic+=' ('+self.error+')'
        if not data or (not testing and not all(name in data for name in ('left_stick','right_stick'))):
            return None,self.diagnostic
        sample=q.Sample(**{k:data[k] for k in q.ANALOG if k in data},pressed=frozenset(k for k in q.DIGITAL if data.get(k)))
        if not sample.valid():return None,'Entrée invalide / Invalid input'
        route=(tuple(self.ids),frozenset(fallback),tuple(missing))
        previous=self.route;self.route=route
        if previous is not None and previous!=route:return None,'Changement de source / Input source changed'
        return sample,''
