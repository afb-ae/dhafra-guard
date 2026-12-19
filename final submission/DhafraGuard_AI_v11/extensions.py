import os,time,subprocess,threading,json,csv,shutil
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from datetime import datetime
from intelligence import Replay,pdf_report

class Extensions:
    def __init__(self,a,bar,left):
        self.a=a; self.replay=Replay(); self.risk=None; self.last=0; self.case=None; self.last_notice=0; self.last_voice=0; self.last_escalation=0; self.active_since=None; self.day=''; self.status=tk.StringVar(value='Safety index: unavailable'); self.remote=None; self.report_rows=[]
        ttk.Button(bar,text='Safety intelligence',command=self.panel).pack(side='left'); ttk.Button(bar,text='SafeFind',command=self.safefind).pack(side='left'); ttk.Label(left,textvariable=self.status).pack(anchor='w')
    def assess(self,risk,objects,raw):
        self.risk=risk
        # Generic person presence only; never compare identity or appearance.
        if self.case and time.monotonic()<self.case['expires'] and any(o[1]=='person' for o in objects) and time.monotonic()-self.last_notice>20:
            self.last_notice=time.monotonic(); self.a.log('SafeFind: person present on '+self.a.primary+'; identity not assessed')
            if getattr(self,'safe_status',None): self.safe_status.set('Person present | '+self.a.primary+' | '+self.a.site.get()+' | '+datetime.now().strftime('%H:%M:%S')+' | review manually')
    def incident(self,event):
        a=self.a; stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f'); base='logs/incident_'+stamp; self.replay.trigger(time.monotonic(),base+'.avi'); lines=['DHAFRAGUARD AI | INCIDENT REPORT',datetime.now().isoformat(),event,'Site: '+a.site.get(),'Camera: '+a.primary,'Configured coordinates: '+a.lat.get()+','+a.lon.get(),'Replay: '+base+'.avi (pending capture)','Evidence: see timestamped snapshots in logs','Experimental detection; operator verification required']; pdf_report(base+'.pdf',lines); self.report_rows.append(event)
    def tick(self):
        a=self.a; now=time.monotonic()
        if a.cam and a.cam.frame and now-a.cam.frame[2]<2: self.replay.sample(a.cam.frame[0],now,a.primary)
        if now-self.last<1:return
        self.last=now; fresh=self.risk is not None and a.last_result and now-a.last_result<5 and a.level!='UNKNOWN' and not a.demo.get()
        self.status.set('Safety index: {} | {}'.format(str(self.risk['score'])+'/100 (experimental)' if fresh else 'unavailable',self.risk['visibility'] if fresh else 'No fresh assessment'))
        if a.level in ('CRITICAL','FIRE') and not a.demo.get():
            if self.active_since is None:self.active_since=now
            if now-self.active_since>15 and now-self.last_escalation>120:
                self.last_escalation=now; a.log('Persistent hazard: operator escalation recommended')
        else:self.active_since=None
        if a.level=='PREVENTIVE' and a.sound.get() and now-self.last_voice>8:
            self.last_voice=now
            if shutil.which('espeak'): subprocess.Popen(['espeak','Caution. Approaching restricted zone.'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        day=datetime.now().strftime('%Y%m%d')
        if day!=self.day: self.day=day; self.briefing()
        if self.remote: self.remote[1]['status']={'level':a.level,'assessment':self.status.get(),'incidents':a.count,'site':a.site.get()}
        if self.case and now>=self.case['expires']: self.case=None; a.log('SafeFind case expired')
    def briefing(self):
        path='logs/briefing_'+datetime.now().strftime('%Y%m%d')+'.pdf'; pdf_report(path,['DHAFRAGUARD | SESSION SAFETY BRIEFING',datetime.now().isoformat(),'Session incidents: '+str(self.a.count)]+self.report_rows[-30:]); return path
    def panel(self):
        a=self.a; w=tk.Toplevel(a.root); w.title('Safety intelligence | experimental'); w.geometry('650x550'); ttk.Label(w,textvariable=self.status).pack(); c=tk.Canvas(w,width=480,height=250,bg='#142231'); c.pack(fill='x'); info=tk.StringVar(); ttk.Label(w,textvariable=info,wraplength=600).pack();
        def refresh():
            if not w.winfo_exists():return
            c.delete('all'); r=self.risk
            if r is not None:
                heat=r['heat']; peak=max(1,heat.max())
                for y in range(12):
                    for x in range(16):
                        v=int(255*heat[y,x]/peak); c.create_rectangle(x*30,y*20,(x+1)*30,(y+1)*20,fill='#%02x%02x30'%(v,60),outline='#243647')
            info.set('Primary: '+a.camstatus.get()+'\n'+a.gsmstatus.get()+'\n'+a.aistatus.get()+'\n'+('Warnings: '+', '.join(r['warnings']) if r else 'No risk data'))
            w.after(1000,refresh)
        ttk.Button(w,text='Generate session briefing PDF',command=lambda:messagebox.showinfo('Report',self.briefing(),parent=w)).pack(); ttk.Button(w,text='Start local read-only status server',command=self.start_remote).pack(); ttk.Button(w,text='Stop status server',command=self.stop_remote).pack(); ttk.Label(w,text='Heatmap: image-plane occupancy samples, not geographic incidents.').pack(); refresh()
    def start_remote(self):
        if self.remote:return
        from http.server import HTTPServer,BaseHTTPRequestHandler
        import secrets
        token=secrets.token_urlsafe(18); state={'status':{}}
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path!='/'+token:self.send_error(404);return
                data=json.dumps(state['status']).encode(); self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
            def log_message(self,*args):pass
        try:
            server=HTTPServer(('0.0.0.0',8765),Handler); self.remote=(server,state); threading.Thread(target=server.serve_forever,daemon=True).start(); messagebox.showinfo('Trusted LAN only','http://JETSON-IP:8765/'+token+'\nNo TLS; do not expose publicly.')
        except OSError as e:messagebox.showerror('Server',str(e))
    def stop_remote(self):
        if self.remote:self.remote[0].shutdown(); self.remote[0].server_close(); self.remote=None
    def safefind(self):
        a=self.a; w=tk.Toplevel(a.root); w.title('SafeFind | reference detection and manual verification'); w.geometry('660x580'); desc=tk.StringVar(); status=tk.StringVar(value='No active case'); ttk.Label(w,text='Consenting volunteer / authorized case only. No face matching.').pack(); ttk.Entry(w,textvariable=desc,width=60).pack(); ttk.Label(w,text='Clothing / accessories description').pack(); preview=ttk.Label(w); preview.pack(); self.safe_status=status; reference_ready=[False]; ttk.Label(w,text='Reference detection is generic, not identity recognition.').pack()
        def upload():
            path=filedialog.askopenfilename(parent=w,filetypes=[('Images','*.jpg *.jpeg *.png')]);
            if not path:return
            import cv2
            reference_ready[0]=False
            f=cv2.imread(path)
            if f is None: status.set('Cannot read image'); return
            h,ww=f.shape[:2]; scale=min(1.,640./max(h,ww)); f=cv2.resize(f,(max(1,int(ww*scale)),max(1,int(h*scale))))
            try:
                hog=cv2.HOGDescriptor(); hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
                boxes,_=hog.detectMultiScale(f,winStride=(8,8),padding=(8,8),scale=1.05) if f.shape[0]>=128 and f.shape[1]>=64 else ([],[])
                for x,y,bw,bh in boxes:
                    cv2.rectangle(f,(x,y),(x+bw,y+bh),(0,220,0),2); cv2.putText(f,'Person',(x,max(15,y-4)),0,.5,(0,220,0),1)
                status.set('Reference: '+str(len(boxes))+' generic person detection(s). Full-body images work best.')
            except Exception as e: status.set('Reference detector unavailable: '+str(e))
            h,ww=f.shape[:2]; scale=min(420./ww,300./h); f=cv2.resize(f,(max(1,int(ww*scale)),max(1,int(h*scale)))); f=cv2.cvtColor(f,cv2.COLOR_BGR2RGB); h,ww=f.shape[:2]; preview.image=tk.PhotoImage(data=('P6\n{} {}\n255\n'.format(ww,h)).encode()+f.tobytes(),format='PPM'); preview.configure(image=preview.image); reference_ready[0]=True
        def activate():
            if not reference_ready[0] or not desc.get().strip(): status.set('Upload a reference and enter a description first'); return
            self.case={'expires':time.monotonic()+600}; status.set('Active for 10 minutes; generic presence prompts on primary AI camera only')
        def confirm():
            if not self.case or time.monotonic()>=self.case['expires'] or a.demo.get() or a.latest is None or time.monotonic()-a.last_result>5:return
            if messagebox.askyesno('Verify','Have you personally verified the sighting?',parent=w):
                a.log('SafeFind: operator-confirmed sighting at '+a.site.get()+' / '+a.primary+' | '+a.lat.get()+','+a.lon.get()); a.snapshot(); self.incident('SafeFind operator-confirmed sighting'); self.case=None; status.set('Closed by operator')
        ttk.Button(w,text='Upload reference (memory only)',command=upload).pack(); ttk.Button(w,text='Activate case',command=activate).pack(); ttk.Button(w,text='Confirm sighting',command=confirm).pack(); ttk.Button(w,text='Close case',command=lambda:(setattr(self,'case',None),status.set('Closed'))).pack(); ttk.Label(w,textvariable=status).pack(); w.protocol('WM_DELETE_WINDOW',lambda:(setattr(self,'case',None),w.destroy()))
    def close(self):self.stop_remote(); self.replay.flush()
