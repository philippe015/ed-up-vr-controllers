"""Portable Quest Touch launcher for Elite Dangerous (SteamVR, Windows x64)."""
import ctypes as c
from ctypes import wintypes as w
import os, sys, time, threading, queue
import quest_gamepad as q
import quest_profile as profile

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
    keys={code for name,code in [('a',57),('b',46),('x',18),('y',19),('l3',42),('lb',16),('rb',20),('r3',33),('start',1)] if name in frame.buttons}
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

def session(stop,status,launch=os.startfile if os.name=='nt' else None):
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
            elif elite and not foreground(pid):reason='Sélectionnez la fenêtre Elite / Focus the Elite window'
            else:sample,reason=source.sample()
            if reason:
                if pad is not None:pad.write(q.NEUTRAL)
                gate.update(None,False)
                if sample is None and not reason.startswith("Actions SteamVR"):source.deactivate()
                status(reason,reason)
            else:
                frame=gate.update(sample)
                if not gate.ready:
                    if pad is not None:pad.write(q.NEUTRAL)
                    status('Relâchez les boutons et sticks…','Release buttons and sticks…')
                elif not started:
                    status('Vérification des commandes…','Checking controls…')
                    pad=Keyboard()
                    if stop.is_set():break
                    if not q.scene_is_elite(source.scene()):launch('steam://rungameid/359320')
                    started=True
                    gate=q.SafetyGate()
                    status('Lancement Steam. Choisissez VR si demandé.','Starting Steam. Choose VR if prompted.')
                elif elite:
                    pad.write(frame)
                    status('Quest 3 • Touch actifs','Quest 3 • Touch active')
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
    root.geometry('680x470');root.minsize(580,400)
    box=ttk.Frame(root,padding=24);box.pack(fill='both',expand=True)
    lang=tk.StringVar(value='Français')
    picker=ttk.Combobox(box,values=('Français','English'),state='readonly',textvariable=lang,width=10)
    picker.pack(anchor='e')
    ttk.Label(box,text='Quest 3  →  Elite Dangerous',font=('Segoe UI',20,'bold')).pack(anchor='w')
    hint=ttk.Label(box,wraplength=530,justify='left');hint.pack(anchor='w',pady=12)
    bar=ttk.Frame(box);bar.pack(fill='x',pady=15)
    out=ttk.Label(box,wraplength=535,justify='left');out.pack(anchor='w')
    events=queue.Queue();stop=threading.Event()
    state={'busy':False,'closing':False,'last':('Prêt','Ready')}
    def refresh(*_):
        fr=lang.get()=='Français'
        hint.configure(text=('Fermez Elite et connectez vos deux Touch à SteamVR. Le bouton installe et sélectionne Quest 3 Odyssey pour le jeu à pied puis ouvre Steam. Les autres profils sont conservés. Gardez cette fenêtre ouverte.' if fr else 'Close Elite and connect both Touch controllers in SteamVR. Install and select Quest 3 Odyssey for on-foot play, then launch Steam. Other profiles are kept. Keep this window open.'))
        undo.configure(text='Restaurer le profil' if fr else 'Restore profile')
        start.configure(text='Configurer et jouer' if fr else 'Set up and play')
        end.configure(text='Arrêter les commandes' if fr else 'Stop controls')
        out.configure(text=state['last'][0 if fr else 1])
    def work():
        previous=None
        def status(fr,en):
            nonlocal previous
            if (fr,en)!=previous:events.put((fr,en));previous=(fr,en)
        try:
            status('Création du profil à pied…','Creating on-foot profile…')
            profile.setup()
            if not stop.is_set():session(stop,status)
        except Exception as e:
            msg=(str(e) or type(e).__name__)[:300]
            status('Démarrage interrompu. '+msg,'Launch stopped. '+msg)
        finally:events.put(None)
    def play():
        if state['busy']:return
        state['busy']=True;stop.clear()
        start.configure(state='disabled');undo.configure(state='disabled')
        threading.Thread(target=work).start()
    start=ttk.Button(bar,command=play);start.pack(side='left',ipady=6)
    end=ttk.Button(bar,command=stop.set);end.pack(side='left',padx=10,ipady=6)
    def revert():
        try:
            profile.closed();profile.restore(profile.directory())
            state['last']=('Profil Quest désélectionné','Quest profile deselected')
        except Exception as e:state['last']=(str(e),str(e))
        refresh()
    undo=ttk.Button(bar,command=revert);undo.pack(side='left',ipady=6)
    def poll():
        while not events.empty():
            item=events.get()
            if item is None:
                state['busy']=False
                if stop.is_set():state['last']=('Commandes arrêtées','Controls stopped')
                start.configure(state='normal');undo.configure(state='normal')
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
        assert profile.NAME=="Quest 3 Odyssey"
    else:main()
