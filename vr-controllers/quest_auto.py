"""Portable Quest Touch launcher for Elite Dangerous (SteamVR, Windows x64)."""
import ctypes as c
from ctypes import wintypes as w
import os, sys, time, threading, queue
import quest_gamepad as q

class Mouse(c.Structure):
    _fields_=[('dx',w.LONG),('dy',w.LONG),('data',w.DWORD),('flags',w.DWORD),('time',w.DWORD),('extra',c.c_size_t)]
class Key(c.Structure):
    _fields_=[('vk',w.WORD),('scan',w.WORD),('flags',w.DWORD),('time',w.DWORD),('extra',c.c_size_t)]
class Payload(c.Union):
    _fields_=[('mouse',Mouse),('key',Key)]
class Input(c.Structure):
    _fields_=[('kind',w.DWORD),('data',Payload)]

def send(event):
    if c.windll.user32.SendInput(1,c.byref(event),c.sizeof(Input))!=1:
        raise RuntimeError('Entrée Windows refusée / Windows input rejected')

def foreground(pid):
    user=c.windll.user32
    user.GetForegroundWindow.restype=w.HWND
    user.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
    current=w.DWORD()
    user.GetWindowThreadProcessId(user.GetForegroundWindow(),c.byref(current))
    return pid>0 and current.value==pid

def keyboard_state(frame):
    x,y,rx,ry,lt,rt,hx,hy=frame.axes
    keys={code for name,code in [('a',57),('b',46),('x',18),('y',19),('l3',42),('lb',16),('rb',20),('start',1)] if name in frame.buttons}
    for down,code in [(x<-10500,30),(x>10500,32),(y<-10500,17),(y>10500,31),(lt>75,257),(rt>75,256)]:
        if down:keys.add(code)
    return keys,round(rx*15/32767),round(ry*15/32767)

class Keyboard:
    def __init__(self):self.held=set()
    def change(self,code,down):
        event=Input()
        if code>=256:event.data.mouse.flags=(2 if code==256 else 8)*(1 if down else 2)
        else:
            event.kind=1
            event.data.key=Key(0,code,8 if down else 10,0,0)
        send(event)
        if down:self.held.add(code)
        else:self.held.discard(code)
    def write(self,frame):
        keys,x,y=keyboard_state(frame)
        for code in self.held-keys:self.change(code,False)
        for code in keys-self.held:self.change(code,True)
        if x or y:send(Input(0,Payload(mouse=Mouse(x,y,0,1,0,0))))
    def close(self):
        for code in list(self.held):
            try:self.change(code,False)
            except RuntimeError:pass

def xinput_slots():
    lib=c.WinDLL('xinput1_4.dll')
    return {i for i in range(4) if lib.XInputGetState(i,c.create_string_buffer(16))==0}

def xbox(stop):
    before=xinput_slots()
    pad=q.create_pad()
    try:
        for _ in range(40):
            if xinput_slots()-before:return pad
            if stop.wait(.1):break
        raise RuntimeError('Aucune nouvelle manette Xbox détectée / No new XInput device')
    except BaseException:
        pad.close()
        raise

def session(stop,status,keyboard=False,launch=os.startfile if os.name=='nt' else None):
    import openvr
    pad=source=None
    try:
        status('Connexion à SteamVR…','Connecting to SteamVR…')
        source=q.SteamVRSource(openvr)
        gate=q.SafetyGate()
        started=False
        while not stop.is_set():
            pid=source.scene()
            elite=q.scene_is_elite(pid)
            reason=''
            sample=None
            if source.dashboard():reason='Fermez le tableau de bord SteamVR / Close SteamVR dashboard'
            elif not source.controllers():reason='Réveillez les deux manettes Quest / Wake both Quest controllers'
            elif started and not elite:reason='En attente d’Elite en VR / Waiting for Elite in SteamVR'
            elif keyboard and elite and not foreground(pid):reason='Sélectionnez la fenêtre Elite / Focus the Elite window'
            else:sample,reason=source.sample()
            if reason:
                if pad is not None:pad.write(q.NEUTRAL)
                gate.update(None,False)
                source.deactivate()
                status(reason,reason)
            else:
                frame=gate.update(sample)
                if not gate.ready:
                    if pad is not None:pad.write(q.NEUTRAL)
                    status('Relâchez les boutons et sticks…','Release buttons and sticks…')
                elif not started:
                    status('Vérification des commandes…','Checking controls…')
                    pad=Keyboard() if keyboard else xbox(stop)
                    if stop.is_set():break
                    if not q.scene_is_elite(source.scene()):launch('steam://rungameid/359320')
                    started=True
                    gate=q.SafetyGate()
                    status('Lancement Steam. Choisissez VR si demandé.','Starting Steam. Choose VR if prompted.')
                elif elite:
                    pad.write(frame)
                    status('Commandes actives • '+('clavier / souris' if keyboard else 'Xbox virtuelle'),
                           'Controls active • '+('keyboard / mouse' if keyboard else 'Virtual Xbox'))
            stop.wait(q.TICK)
    finally:
        try:
            if pad is not None:pad.close()
        finally:
            if source is not None:source.close()

def main():
    import tkinter as tk
    from tkinter import ttk
    root=tk.Tk();root.title('Quest 3 • Elite Dangerous | PHILOU')
    root.geometry('640x420');root.minsize(580,400)
    box=ttk.Frame(root,padding=24);box.pack(fill='both',expand=True)
    lang=tk.StringVar(value='Français')
    picker=ttk.Combobox(box,values=('Français','English'),state='readonly',textvariable=lang,width=10)
    picker.pack(anchor='e')
    ttk.Label(box,text='Quest 3  →  Elite Dangerous',font=('Segoe UI',20,'bold')).pack(anchor='w')
    hint=ttk.Label(box,wraplength=530,justify='left');hint.pack(anchor='w',pady=12)
    mode=tk.BooleanVar(value=False)
    check=ttk.Checkbutton(box,variable=mode);check.pack(anchor='w')
    bar=ttk.Frame(box);bar.pack(fill='x',pady=15)
    out=ttk.Label(box,wraplength=535,justify='left');out.pack(anchor='w')
    events=queue.Queue();stop=threading.Event()
    state={'busy':False,'closing':False,'last':('Prêt','Ready')}
    def refresh(*_):
        fr=lang.get()=='Français'
        hint.configure(text=('Connectez le Quest à SteamVR et débranchez la manette Xbox physique. Gardez cette fenêtre ouverte. Le mode Xbox utilise le pilote ViGEmBus déjà installé.' if fr else 'Connect Quest to SteamVR and disconnect the physical Xbox controller. Keep this window open. Xbox mode needs an existing ViGEmBus driver.'))
        check.configure(text='Clavier / souris à pied sans pilote Xbox (touches standard)' if fr else 'On-foot keyboard / mouse without Xbox driver (standard keys)')
        start.configure(text='Jouer avec le Quest 3' if fr else 'Play with Quest 3')
        end.configure(text='Arrêter les commandes' if fr else 'Stop controls')
        out.configure(text=state['last'][0 if fr else 1])
    def work(use_keys):
        previous=None
        def status(fr,en):
            nonlocal previous
            if (fr,en)!=previous:events.put((fr,en));previous=(fr,en)
        try:session(stop,status,use_keys)
        except Exception as e:
            msg=(str(e) or type(e).__name__)[:300]
            status('Démarrage interrompu. '+msg,'Launch stopped. '+msg)
        finally:events.put(None)
    def play():
        if state['busy']:return
        state['busy']=True;stop.clear()
        start.configure(state='disabled');check.configure(state='disabled')
        threading.Thread(target=work,args=(mode.get(),)).start()
    start=ttk.Button(bar,command=play);start.pack(side='left',ipady=6)
    end=ttk.Button(bar,command=stop.set);end.pack(side='left',padx=10,ipady=6)
    def poll():
        while not events.empty():
            item=events.get()
            if item is None:
                state['busy']=False
                if stop.is_set():state['last']=('Commandes arrêtées','Controls stopped')
                start.configure(state='normal');check.configure(state='normal')
            else:state['last']=item
            refresh()
        if state['closing'] and not state['busy']:root.destroy()
        else:root.after(100,poll)
    def close():
        state['closing']=True;stop.set()
    root.protocol('WM_DELETE_WINDOW',close)
    picker.bind('<<ComboboxSelected>>',refresh);refresh();poll();root.mainloop()

if __name__=='__main__':
    if '--self-test' in sys.argv:
        import openvr
        assert c.sizeof(Input)==40 and (q.ASSET_DIR/'actions.json').is_file()
        assert (q.ASSET_DIR/'bindings_oculus_touch.json').is_file()
        assert keyboard_state(q.NEUTRAL)==(set(),0,0)
        xinput_slots()
    else:main()
