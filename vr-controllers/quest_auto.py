"""Portable Quest Touch launcher for Elite Dangerous (SteamVR, Windows x64)."""
import ctypes as c
from ctypes import wintypes as w
import os, sys, time, threading, queue
import quest_gamepad as q
from quest_touch import TouchSource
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

def foreground_pid():
    if os.name!="nt":return 0
    user=c.windll.user32
    user.GetForegroundWindow.restype=w.HWND
    user.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
    current=w.DWORD()
    user.GetWindowThreadProcessId(user.GetForegroundWindow(),c.byref(current))
    return current.value

def foreground(pid):
    return pid>0 and foreground_pid()==pid

def keyboard_state(frame):
    x,y,rx,ry,lt,rt,hx,hy=frame.axes
    keys={code for name,code in [('a',57),('b',46),('x',18),('y',19),('l3',42),('lb',16),('rb',20),('r3',33),('start',1)] if name in frame.buttons}
    for down,code in [(x<-10500,30),(x>10500,32),(y<-10500,17),(y>10500,31),(lt>75,257),(rt>75,256)]:
        if down:keys.add(code)
    if hy:keys.add(4 if hy<0 else 35)
    elif hx:keys.add(5 if hx<0 else 6)
    return keys,round(rx*15/32767),round(ry*15/32767)

class Keyboard:
    def __init__(self):self.held=set();self.sent=0
    def change(self,code,down):
        event=Input()
        if code>=256:event.data.mouse.flags=(2 if code==256 else 8)*(1 if down else 2)
        else:
            event.kind=1
            event.data.key=Key(0,code,8 if down else 10,0,0)
        send(event)
        self.sent+=1
        if down:self.held.add(code)
        else:self.held.discard(code)
    def write(self,frame):
        keys,x,y=keyboard_state(frame)
        for code in self.held-keys:self.change(code,False)
        for code in keys-self.held:self.change(code,True)
        if x or y:
            send(Input(0,Payload(mouse=Mouse(x,y,0,1,0,0))))
            self.sent+=1
    def close(self):
        for code in list(self.held):
            try:self.change(code,False)
            except RuntimeError:pass

def describe(sample):
    pressed=sorted(sample.pressed)
    for name in ('left_trigger','right_trigger','left_grip','right_grip'):
        if getattr(sample,name)>.2:pressed.append(name)
    for name in ('left_stick','right_stick'):
        if max(map(abs,getattr(sample,name)))>.2:pressed.append(name)
    return ' + '.join(pressed) or '—'

def session(stop,status,launch=os.startfile if os.name=='nt' else None,testing=False,attach=False,report=lambda data:None):
    import openvr
    pad=source=None
    try:
        status('Connexion à SteamVR…','Connecting to SteamVR…')
        source=TouchSource(openvr)
        gate=q.SafetyGate()
        started=attach;seen=set()
        if attach:pad=Keyboard()
        focused=False;armed=False;received=0;last='—';last_reason='—';last_report=None
        while not stop.is_set():
            # Quest Link can leave SteamVR Home registered while Elite has Windows focus.
            pid=foreground_pid() if not testing else 0
            elite=q.scene_is_elite(pid)
            if elite:focused=True
            reason=''
            sample=None
            if not source.controllers():
                seen.clear();reason=str(source.hand_status)+' • Réveillez les Touch / Wake both Touch controllers'
            elif source.dashboard():reason='Fermez le tableau de bord SteamVR / Close SteamVR dashboard'
            elif started and not elite:reason='Cliquez dans Elite Dangerous / Focus the Elite game window'
            elif not testing and elite and not foreground(pid):reason='Sélectionnez la fenêtre Elite / Focus the Elite window'
            else:sample,reason=source.sample(testing=testing)
            if not testing and started and elite:
                if reason:last_reason=reason
                elif sample is not None:
                    active=describe(sample)
                    if active!='—':received+=1;last=active
            if reason:
                if pad is not None:pad.write(q.NEUTRAL)
                gate.update(None,False)
                if not reason.startswith(('G/L OK  •  D/R OK','Changement de source')):source.deactivate()
                status(reason,reason)
            else:
                if testing:
                    active=describe(sample)
                    if sample.pressed.intersection(('x','y','left_click')) or 'left_' in active:seen.add('G/L')
                    if sample.pressed.intersection(('a','b','right_click')) or 'right_' in active:seen.add('D/R')
                    info=str(source.diagnostic)+'\n'+active+'  •  '+', '.join(sorted(seen))
                    status('Appuyez sur X puis A. Entrées reçues : '+info,'Press X then A. Input received: '+info)
                    stop.wait(.05)
                    continue
                frame=gate.update(sample)
                if not gate.ready:
                    if pad is not None:pad.write(q.NEUTRAL)
                    held=describe(sample)
                    if started:last_reason='Repos / Neutral • '+held
                    status('Relâchez les boutons et sticks… '+held,'Release buttons and sticks… '+held)
                elif not started:
                    status('Vérification des commandes…','Checking controls…')
                    pad=Keyboard()
                    if stop.is_set():break
                    if not elite and not q.scene_is_elite(source.scene()):launch('steam://rungameid/359320')
                    started=True
                    gate=q.SafetyGate()
                    status('Lancement Steam. Choisissez VR si demandé.','Starting Steam. Choose VR if prompted.')
                elif elite:
                    if not foreground(pid):
                        pad.write(q.NEUTRAL);gate.update(None,False)
                        continue
                    armed=True;last_reason='OK'
                    try:pad.write(frame)
                    except RuntimeError as err:
                        report((focused,armed,received,pad.sent,last,str(err)))
                        raise
                    status('Quest 3 • '+source.diagnostic+' • '+describe(sample),'Quest 3 • '+source.diagnostic+' • '+describe(sample))
            if started and not testing:
                result=(focused,armed,received,pad.sent,last,last_reason)
                if result!=last_report:report(result);last_report=result
            stop.wait(q.TICK)
    finally:
        try:
            if pad is not None:pad.close()
        finally:
            if source is not None:source.close()

def main():
    import tkinter as tk
    from tkinter import ttk
    root=tk.Tk();root.title('Quest 3 Odyssey • Touch 2.2 | PHILOU')
    root.geometry('850x550');root.minsize(580,400)
    box=ttk.Frame(root,padding=24);box.pack(fill='both',expand=True)
    lang=tk.StringVar(value='Français')
    picker=ttk.Combobox(box,values=('Français','English'),state='readonly',textvariable=lang,width=10)
    picker.pack(anchor='e')
    ttk.Label(box,text='Quest 3  →  Elite Dangerous',font=('Segoe UI',20,'bold')).pack(anchor='w')
    hint=ttk.Label(box,wraplength=530,justify='left');hint.pack(anchor='w',pady=12)
    bar=ttk.Frame(box);bar.pack(fill='x',pady=15)
    summary=ttk.Label(box,wraplength=620,justify='left');summary.pack(anchor='w',pady=8)
    out=ttk.Label(box,wraplength=535,justify='left');out.pack(anchor='w')
    history=ttk.Label(box,wraplength=730,justify='left',font=('Segoe UI',11,'bold'))
    history.pack(anchor='w',pady=12)
    events=queue.Queue();stop=threading.Event()
    state={'busy':False,'closing':False,'last':('Prêt','Ready')}
    def refresh(*_):
        fr=lang.get()=='Français'
        hint.configure(text=('Profil Quest déjà sélectionné ? Lancez Elite, cliquez sur Elite déjà lancé puis revenez dans le jeu à pied. Relâchez les commandes une seconde avant de bouger. Le bilan reste affiché ici.' if fr else 'Quest profile selected? Start Elite, click Attach to Elite and focus the game on foot. Release controls for one second before moving. Results stay visible here.'))
        connect.configure(text='Elite déjà lancé' if fr else 'Attach to Elite')
        if state.get('stats'):
            focus,armed,received,sent,last,reason=state['stats']
            yes,no=('oui','non') if fr else ('yes','no')
            history.configure(text=(f'Elite au premier plan : {yes if focus else no}  •  Commandes activées : {yes if armed else no}\nSignaux Touch en jeu : {received}  •  Événements acceptés par Windows : {sent}\nDernier geste : {last}  •  État dans Elite : {reason}' if fr else f'Elite focused: {yes if focus else no}  •  Controls armed: {yes if armed else no}\nTouch samples in game: {received}  •  Events accepted by Windows: {sent}\nLast input: {last}  •  In-game status: {reason}'))
        undo.configure(text='Restaurer le profil' if fr else 'Restore profile')
        test.configure(text='Tester les Touch' if fr else 'Test Touch')
        start.configure(text='Réparer et jouer' if fr else 'Repair and play')
        end.configure(text='Arrêter les commandes' if fr else 'Stop controls')
        out.configure(text=state['last'][0 if fr else 1])
    def work(testing,attach):
        previous=None
        def status(fr,en):
            nonlocal previous
            if (fr,en)!=previous:events.put((fr,en));previous=(fr,en)
        try:
            if not testing and not attach:
                status('Vérification du profil à pied…','Checking on-foot profile…')
                count=profile.setup()
                events.put(count)
            if not stop.is_set():session(stop,status,testing=testing,attach=attach,report=events.put)
        except Exception as e:
            msg=type(e).__name__+' '+str(e)[:250]
            status('Démarrage interrompu. '+msg,'Launch stopped. '+msg)
        finally:events.put(None)
    def play(testing=False,attach=False):
        if state['busy']:return
        connect.configure(state='disabled');history.configure(text='');state['stats']=None
        state['busy']=True;stop.clear();test.configure(state='disabled');summary.configure(text='')
        start.configure(state='disabled');undo.configure(state='disabled')
        threading.Thread(target=work,args=(testing,attach)).start()
    connect=ttk.Button(bar,command=lambda:play(attach=True));connect.pack(side='left',ipady=6,padx=(0,8))
    start=ttk.Button(bar,command=play);start.pack(side='left',ipady=6)
    test=ttk.Button(bar,command=lambda:play(True));test.pack(side='left',padx=5,ipady=6)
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
            if isinstance(item,tuple) and len(item)==6:
                state['stats']=item;refresh();continue
            if type(item) is int:
                summary.configure(text=f'Quest 3 Odyssey • {item} liaisons vérifiées / bindings verified • A / B / X / Y • sticks • triggers')
                continue
            if item is None:
                connect.configure(state='normal');test.configure(state='normal')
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
