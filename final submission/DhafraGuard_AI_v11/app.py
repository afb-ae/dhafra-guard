import os
os.environ.setdefault('OPENBLAS_CORETYPE','ARMV8')
import tkinter as tk
from tkinter import ttk, messagebox
import json, time, threading, queue, csv, traceback
import numpy as np
from camera import Camera, devices
from intelligence import Risk, Replay, pdf_report
from extensions import Extensions
from pantilt import PanTilt

class Detector:
    def __init__(self,cfg):
        import cv2
        self.cv=cv2; self.cfg=cfg
        self.labels=open(cfg['labels']).read().splitlines()
        self.net=cv2.dnn.readNetFromDarknet(cfg['model_config'],cfg['model'])
        names=self.net.getLayerNames(); self.outputs=[names[int(i)-1] for i in np.asarray(self.net.getUnconnectedOutLayers()).flatten()]
        self.tracks={}; self.counter=0; self.last={}; self.risk=Risk()
    def process(self,rgb):
        cv=self.cv; cfg=self.cfg; frame=rgb.copy(); h,w=frame.shape[:2]; now=time.monotonic()
        zone=np.array([[int(x*w),int(y*h)] for x,y in cfg['zone']],np.int32)
        self.net.setInput(cv.dnn.blobFromImage(rgb,1/255.,(320,320),swapRB=False,crop=False))
        boxes=[]; scores=[]; classes=[]
        for out in self.net.forward(self.outputs):
            for d in out:
                k=int(np.argmax(d[5:])); score=float(d[5+k])
                if score<cfg['confidence']: continue
                cx,cy,bw,bh=d[:4]*[w,h,w,h]; boxes.append([int(cx-bw/2),int(cy-bh/2),int(bw),int(bh)]); scores.append(score); classes.append(k)
        active=[]; events=[]; used=set(); counts={}; inside_count=0; objects=[]
        for k in set(classes):
            ix=[i for i,c in enumerate(classes) if c==k]
            selected=cv.dnn.NMSBoxes([boxes[i] for i in ix],[scores[i] for i in ix],cfg['confidence'],.45)
            for j in np.asarray(selected).flatten().astype(int):
                i=ix[j]; x,y,bw,bh=boxes[i]; name=self.labels[k];
                if not cfg.get('all_objects',True) and name not in ('person','horse','cow','sheep','dog','cat','elephant','zebra','giraffe','bear','car','truck','bus','motorbike','bicycle','motorcycle'): continue
                p=np.array([x+bw//2,y+bh]); inside=any(cv.pointPolygonTest(zone,(int(px),int(py)),False)>=0 for px,py in [(x,y),(x+bw,y),(x,y+bh),(x+bw,y+bh),(x+bw//2,y+bh//2)]) or any(x<=px<=x+bw and y<=py<=y+bh for px,py in zone); counts[name]=counts.get(name,0)+1; inside_count+=int(inside)
                candidates=[(np.linalg.norm(p-t['p']),tid) for tid,t in self.tracks.items() if tid not in used and t['name']==name and now-t['last']<5]
                dist,tid=min(candidates,default=(1e9,-1))
                if dist>w*.12:
                    tid=self.counter; self.counter+=1; self.tracks[tid]={'p':p,'anchor':p,'last':now,'still':now,'inside':None,'name':name}
                t=self.tracks[tid]; used.add(tid); t['p']=p; t['last']=now
                if np.linalg.norm(p-t['anchor'])>w*.025: t['anchor']=p; t['still']=now
                if inside and t['inside'] is None: t['inside']=now
                if not inside: t['inside']=None
                objects.append((tid,name,p,(x,y,bw,bh),now-t['still']))
                hazard=None
                if inside: hazard=name+' in restricted zone'
                if hazard:
                    active.append(hazard)
                    if now-self.last.get(hazard,-1e9)>=cfg['cooldown_seconds']: self.last[hazard]=now; events.append(hazard)
                color=(255,70,70) if hazard else (50,220,100)
                cv.rectangle(frame,(x,y),(x+bw,y+bh),color,2); cv.putText(frame,'{} #{} {:.0%}'.format(name,tid,scores[i]),(max(0,x),max(15,y-5)),0,.5,color,1)
        self.tracks={k:v for k,v in self.tracks.items() if now-v['last']<5 and k in used}
        if cfg.get('fire_enabled',True):
            from fire import screen
            regions=screen(rgb,np.array([[0,0],[w-1,0],[w-1,h-1],[0,h-1]],np.int32))
            self.fire_hits=getattr(self,'fire_hits',0)+1 if regions else 0
            if self.fire_hits>=3:
                hazard='Possible fire / flame (experimental)'; active.append(hazard)
                if now-self.last.get(hazard,-1e9)>=cfg['cooldown_seconds']: self.last[hazard]=now; events.append(hazard)
                for x,y,bw,bh in regions:
                    cv.rectangle(frame,(x,y),(x+bw,y+bh),(255,80,0),3); cv.putText(frame,'POSSIBLE FIRE',(x,max(15,y-5)),0,.55,(255,80,0),2)
                counts['possible fire']=len(regions)
        risk=self.risk.update(objects,zone,rgb,now)
        active.extend(risk['critical'])
        if not cfg.get('moving_view'):
            cv.polylines(frame,[risk['outer']],True,(255,180,30),2)
            cv.polylines(frame,[zone],True,(255,70,70),3)
        for _,p,v,f in risk['trajectories']:
            cv.arrowedLine(frame,tuple(p.astype(int)),tuple(np.clip(f,[0,0],[w-1,h-1]).astype(int)),(60,200,255),2)
        risk['score']=max(0,risk['score']-min(60,25*len(set(active))))
        return frame,active,events,counts,inside_count,risk,objects

import re, subprocess, wave, math, struct
from datetime import datetime

class App:
    def __init__(self,root):
        self.root=root; self.cfg=json.load(open('config.json')); self.cam=None; self.generation=0; self.last_seq=-1; self.busy=False; self.det=None; self.det2=None; self.next_secondary=False; self.secondary_ai_seq=-1; self.ai_error=False; self.q=queue.Queue(); self.smsq=queue.Queue(maxsize=10); self.closing=False; self.latest=None; self.level='UNKNOWN'; self.count=0; self.demo_until=0; self.last_sound=0; self.last_alert=0; self.audio=None; self.audio_kind=None; self.modem_audio=None; self.modem_until=0; self.history=[]; self.counts={}; self.inside_count=0; self.last_result=0; self.clear_since=None; self.episode=set(); self.camera_alerts={}; self.camera_episodes={1:set(),2:set()}
        style=ttk.Style(root); style.theme_use('clam'); style.configure('TFrame',background='#173d68'); style.configure('TLabel',background='#173d68',foreground='#e6f4ff'); style.configure('TButton',background='#245c92',foreground='white',padding=5); style.map('TButton',background=[('active','#337db7')]); root.title('DhafraGuard AI 11.0 | Restricted zone and fire monitoring'); root.configure(bg='#0b2140'); root.geometry('1500x950'); root.minsize(1050,700); root.state('normal'); root.bind('<F11>',lambda e:root.attributes('-fullscreen',not root.attributes('-fullscreen'))); root.bind('<Escape>',lambda e:root.attributes('-fullscreen',False))
        self.dev=tk.StringVar(value=self.cfg.get('device','/dev/video1')); self.fmt=tk.StringVar(value=self.cfg.get('format1','mjpeg')); self.dev2=tk.StringVar(value=self.cfg.get('device2','/dev/video2')); self.fmt2=tk.StringVar(value=self.cfg.get('format2','mjpeg')); self.ai=tk.BooleanVar(value=True); self.demo=tk.BooleanVar(value=False); self.sound=tk.BooleanVar(value=True); self.auto=tk.BooleanVar(value=False); self.phone=tk.StringVar(value=self.cfg.get('phone','')); self.contact=tk.StringVar(value=self.cfg.get('contact','Safety officer')); self.port=tk.StringVar(value=self.cfg['serial_port']); self.baud=tk.StringVar(value=str(self.cfg['baud'])); self.site=tk.StringVar(value=self.cfg['site']); self.camstatus=tk.StringVar(value='Camera: waiting'); self.aistatus=tk.StringVar(value='AI: loading'); self.gsmstatus=tk.StringVar(value='GSM: not checked'); self.hazard=tk.StringVar(value='Not assessed'); self.stats=tk.StringVar(value='Incidents: 0'); self.mode=tk.StringVar(value='LIVE • contact actions require confirmation')
        header=tk.Frame(root,bg='#0b2140'); header.pack(fill='x',padx=14,pady=8); tk.Label(header,text='DHAFRAGUARD AI  /  COMMAND CENTER  11.0',bg='#0b2140',fg='#66d9ff',font=('Sans',19,'bold')).pack(side='left'); self.clock=tk.Label(header,bg='#0b2140',fg='white',font=('Sans',13,'bold')); self.clock.pack(side='right')
        bar=ttk.Frame(root); bar.pack(fill='x',padx=10); settings=tk.Toplevel(root); settings.title('System configuration'); settings.withdraw(); settings.protocol('WM_DELETE_WINDOW',settings.withdraw); controls=ttk.Frame(settings); controls.pack(fill='x'); ttk.Button(bar,text='Configuration',command=settings.deiconify).pack(side='right')
        self.combo=ttk.Combobox(controls,textvariable=self.dev,values=devices(),width=14); self.combo.pack(side='left'); ttk.Button(controls,text='Refresh',command=self.refresh_devices).pack(side='left'); ttk.Combobox(controls,textvariable=self.fmt,values=['mjpeg','yuyv422'],width=10,state='readonly').pack(side='left'); ttk.Button(controls,text='Reconnect',command=self.reconnect).pack(side='left'); ttk.Checkbutton(controls,text='AI',variable=self.ai,command=self.reset_monitor).pack(side='left'); ttk.Checkbutton(controls,text='Sound',variable=self.sound).pack(side='left'); ttk.Button(bar,text='Demo window',command=self.open_demo).pack(side='right')
        camrow=ttk.Frame(settings); camrow.pack(fill='x',padx=10); ttk.Label(camrow,text='USB 2 device / format').pack(side='left'); self.combo2=ttk.Combobox(camrow,textvariable=self.dev2,values=devices(),width=24); self.combo2.pack(side='left'); ttk.Combobox(camrow,textvariable=self.fmt2,values=['mjpeg','yuyv422'],width=10,state='readonly').pack(side='left'); ttk.Label(camrow,text='USB 1 settings above | Reconnect applies both').pack(side='left'); body=tk.Frame(root,bg='#0b2140'); body.pack(fill='both',expand=True,padx=10,pady=8)
        left=tk.Frame(body,bg='#0b2140'); left.pack(side='left',fill='both',expand=True); right=tk.Frame(body,bg='#173d68',padx=6,pady=3); right.pack(side='right',fill='y',padx=(10,0))
        titles=ttk.Frame(left); titles.pack(fill='x'); self.primary_label=ttk.Label(titles,text='CAMERA 1 • FIXED / AI'); self.primary_label.pack(side='left',expand=True); self.secondary_label=ttk.Label(titles,text='CAMERA 2 • PAN–TILT / AI'); self.secondary_label.pack(side='left',expand=True); self.views=ttk.Frame(left); self.views.pack(fill='both',expand=True); self.view=tk.Label(self.views,text='Waiting for USB camera',bg='#263746',fg='white'); self.view.pack(side='left',expand=True,fill='both'); self.view.bind('<Button-1>',self.zone_click); self.secondary=tk.Label(self.views,text='Waiting for USB 2',bg='#263746',fg='white'); self.secondary.pack(side='right',expand=True,fill='both'); self.secondary.bind('<Button-1>',lambda e:self.zone_click(e,2)); self.primary='USB 1'; self.other=None; self.other_seq=-1; self.samples=[]; self.incident_times=[]; self.lat=tk.StringVar(value=str(self.cfg.get('latitude',''))); self.lon=tk.StringVar(value=str(self.cfg.get('longitude',''))); self.map_status=tk.StringVar(value='Location not configured'); self.map_photo=None
        self.lamp=tk.Canvas(left,width=300,height=54,bg='#0b2140',highlightthickness=0); self.lamp.pack(); self.lights=[self.lamp.create_oval(x,5,x+42,47,fill='#354555',outline='') for x in (20,125,230)]
        tk.Label(left,textvariable=self.hazard,bg='#0b2140',fg='white',font=('Sans',14,'bold'),wraplength=650).pack(); tk.Label(left,textvariable=self.stats,bg='#0b2140',fg='#b8d7ef').pack()
        for v in (self.camstatus,self.aistatus,self.gsmstatus): tk.Label(left,textvariable=v,bg='#0b2140',fg='white',wraplength=650,justify='left').pack(anchor='w')
        def label(t): tk.Label(right,text=t,bg='#173d68',fg='white',anchor='w').pack(fill='x')
        def field(t,v): label(t); ttk.Entry(right,textvariable=v,width=32).pack(fill='x',pady=(0,4))
        settings_right=ttk.Frame(settings); settings_right.pack(fill='both'); dashboard_right=right; right=settings_right; self.chart=tk.Canvas(right,width=330,height=175,bg='#0b2140',highlightthickness=0);  self.fire=tk.BooleanVar(value=self.cfg.get('fire_enabled',True)); ttk.Checkbutton(right,text='Experimental flame screening',variable=self.fire,command=self.fire_change).pack(anchor='w'); ttk.Button(right,text='Edit camera 1 zone (4 corners)',command=self.edit_zone).pack(fill='x'); ttk.Button(right,text='Edit camera 2 home zone',command=lambda:self.edit_zone(2)).pack(fill='x'); ttk.Button(right,text='Restore wide zone',command=self.restore_zone).pack(fill='x'); label('RESPONSE SETTINGS'); field('Consenting contact (+country code)',self.phone); field('Site / location description',self.site); uartrow=ttk.Frame(right); uartrow.pack(fill='x'); ttk.Entry(uartrow,textvariable=self.port,width=17).pack(side='left'); ttk.Entry(uartrow,textvariable=self.baud,width=8).pack(side='right')
        ttk.Button(right,text='Save settings',command=self.save).pack(fill='x'); ttk.Button(right,text='GSM diagnostics',command=lambda:self.request('check')).pack(fill='x'); ttk.Button(right,text='Test SMS',command=lambda:self.request('send','DhafraGuard TEST - no emergency')).pack(fill='x'); ttk.Button(right,text='Call contact / emergency coordinator',command=lambda:self.request('call')).pack(fill='x'); ttk.Checkbutton(right,text='Auto SMS to contact (live)',variable=self.auto,command=self.arm).pack(anchor='w'); label('LOCATION / EVIDENCE'); ttk.Button(right,text='Location map / GPS settings',command=self.location_window).pack(fill='x');  ttk.Button(right,text='Open evidence folder',command=lambda:subprocess.Popen(['xdg-open',os.path.abspath('logs')])).pack(fill='x'); ttk.Button(right,text='Save camera snapshot',command=self.snapshot).pack(fill='x'); tk.Label(right,textvariable=self.mode,bg='#173d68',fg='#fbd38d',wraplength=250).pack(pady=5)
        right=dashboard_right; self.second_status=tk.StringVar(value="Camera 2 | waiting for AI"); ttk.Label(left,textvariable=self.second_status).pack(anchor="w"); self.analytics_window(left); self.embed_map(right); self.events=tk.Text(root,height=3,bg='#102e50',fg='white',font=('Monospace',10)); self.events.pack(side='bottom',fill='x',padx=10,pady=5,before=body)
        self.ext=Extensions(self,controls,left); self.pt=PanTilt(self,camrow); self.phone.trace('w',lambda *args:self.auto.set(False)); threading.Thread(target=self.load,daemon=True).start(); threading.Thread(target=self.smsworker,daemon=True).start(); root.protocol('WM_DELETE_WINDOW',self.close); self.start(); self.start_other(); self.pt.startup_pending=bool(self.cfg.get("servo_calibrated",False)); root.after(50,self.tick)
    def load(self):
        if os.environ.get('DHAFRA_PREVIEW_ONLY'): self.ai_error=True; self.q.put(('ai','AI unavailable: dependency check failed')); return
        try: self.det=Detector(self.cfg); self.q.put(('ai','AI: ready (CPU)'))
        except Exception as e: self.ai_error=True; self.q.put(('ai','AI unavailable: '+str(e)))
    def reset_monitor(self):
        if hasattr(self,"pt"): self.pt.stop()
        self.generation+=1; self.episode.clear(); self.camera_alerts.clear(); self.camera_episodes={1:set(),2:set()}; self.set_level('UNKNOWN','Not assessed')
    def start(self):
        self.reset_monitor(); self.last_seq=-1; self.started=time.monotonic(); self.latest=None
        if self.cam: self.cam.close()
        self.cam=None; self.view.configure(image='',text='Waiting for '+self.primary+' camera'); self.camstatus.set('Primary: '+self.primary)
        try: self.cam=Camera(*self.camera_settings(self.primary))
        except Exception as e: self.camstatus.set('Camera error: '+str(e))
    def show(self,frame):
        self.latest=frame.copy(); frame=self.fit_frame(frame,self.view); h,w=frame.shape[:2]; self.photo=tk.PhotoImage(data=('P6\n{} {}\n255\n'.format(w,h)).encode()+frame.tobytes(),format='PPM'); self.view.configure(image=self.photo,text='')
    def infer(self,frame,g,secondary=False):
        try:
            if secondary:
                if self.det2 is None: self.det2=Detector(dict(self.cfg,zone=self.cfg.get('zone2',self.cfg['zone']),fire_enabled=self.cfg.get('fire_enabled',True)))
                self.det2.cfg['zone']=self.cfg.get('zone2',self.cfg['zone']); self.det2.cfg['fire_enabled']=self.cfg.get('fire_enabled',True); self.det2.cfg['moving_view']=getattr(self,'moving_view',False)
                self.q.put(('tracking_result',(g,self.det2.process(frame),frame)))
            else: self.q.put(('result',(g,self.det.process(frame),frame)))
        except Exception as e: self.q.put(('failure',str(e)))
    def edit_zone(self,camera=1):
        if camera==2 and self.pt.mode=='AUTO':
            self.log('Stop servos and place camera at calibrated HOME before editing'); return
        self.zone_camera=camera; self.zone_points=[]; self.log('Camera {}: click four corners clockwise'.format(camera))
    def zone_click(self,event,camera=1):
        if not hasattr(self,'zone_points') or self.zone_camera!=camera: return
        widget=self.view if camera==1 else self.secondary
        photo=getattr(self,'photo' if camera==1 else 'other_photo',None)
        if photo is None: return
        dw,dh=photo.width(),photo.height(); ox=(widget.winfo_width()-dw)/2; oy=(widget.winfo_height()-dh)/2
        x,y=(event.x-ox)/dw,(event.y-oy)/dh
        if not (0<=x<=1 and 0<=y<=1): return
        self.zone_points.append([x,y])
        if len(self.zone_points)==4:
            import cv2
            pts=np.array(self.zone_points,np.float32)
            if cv2.isContourConvex(pts) and abs(cv2.contourArea(pts))>.01:
                self.cfg['zone' if camera==1 else 'zone2']=self.zone_points; self.reset_monitor(); self.save(); self.log('Zone saved')
            else: self.log('Invalid zone; use four clockwise convex corners')
            del self.zone_points
    def restore_zone(self):
        self.cfg['zone']=[[.18,.23],[.82,.23],[.99,.99],[.01,.99]]; self.reset_monitor()
    def fire_change(self):
        self.cfg['fire_enabled']=self.fire.get(); self.reset_monitor()
    def stop_audio(self):
        if self.audio and self.audio.poll() is None: self.audio.terminate()
        self.audio=None; self.audio_kind=None
    def set_level(self,level,detail):
        if self.demo_until>time.monotonic() and not detail.startswith('DEMO'): return
        if self.level!=level: self.stop_audio()
        previous=self.level; self.level=level; self.hazard.set(level+' | '+detail)
        if level=='FIRE' and previous!='FIRE': self.fire_popup(detail)
    def fire_popup(self,detail):
        win=tk.Toplevel(self.root); win.title('POSSIBLE FIRE — verify immediately'); win.configure(bg='#9b2226'); win.geometry('530x260')
        tk.Label(win,text='POSSIBLE FIRE',bg='#9b2226',fg='white',font=('Sans',24,'bold')).pack(pady=12)
        tk.Label(win,text=detail+'\nExperimental visual warning. Verify from a safe location.',wraplength=480,bg='#9b2226',fg='white').pack(pady=8)
        ttk.Button(win,text='Civil Defence — emergency instructions',command=lambda:messagebox.showinfo('Emergency response','If fire is confirmed or suspected, evacuate safely and call UAE Civil Defence 997 from your phone. Prototype does not dial public emergency services.',parent=win)).pack(pady=8)
        ttk.Button(win,text='Acknowledge (alarm continues while active)',command=win.destroy).pack()
    def modem_tone(self):
        self.modem_until=time.monotonic()+4
        if self.sound.get() and self.level in ('WARNING','CRITICAL','FIRE'):
            try:
                if self.modem_audio and self.modem_audio.poll() is None: self.modem_audio.terminate()
                self.modem_audio=subprocess.Popen(['aplay','-q','sounds/modem.wav'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except OSError: pass
    def audio_tick(self):
        danger=self.level in ('WARNING','CRITICAL','FIRE')
        blink=int(time.monotonic()*3)%2==0
        for i,item in enumerate(self.lights):
            on=(i==0 and self.level=='NORMAL') or (i==1 and self.level in ('WARNING','PREVENTIVE')) or (i==2 and danger and blink)
            self.lamp.itemconfigure(item,fill=('#24d17e','#ffb020','#ff4242')[i] if on else '#354555')
        kind=('fire' if self.level=='FIRE' else 'zone') if danger else ('modem' if time.monotonic()<self.modem_until else None)
        if not self.sound.get(): kind=None
        if kind!=self.audio_kind: self.stop_audio()
        if kind and (self.audio is None or self.audio.poll() is not None):
            try: self.audio=subprocess.Popen(['aplay','-q','sounds/'+kind+'.wav'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); self.audio_kind=kind
            except OSError: self.root.bell()
        if not kind: self.stop_audio()
    def draw_chart(self):
        c=self.chart; c.delete('all'); c.create_text(10,10,anchor='nw',text='LIVE ANALYTICS  |  '+('DEMO' if self.demo_until>time.monotonic() else 'CAMERA'),fill='#66d9ff',font=('Sans',10,'bold'))
        c.create_text(10,32,anchor='nw',text='Objects: {}    In zone: {}    Events: {}'.format(sum(self.counts.values()),self.inside_count,self.count),fill='white')
        items=sorted(self.counts.items(),key=lambda x:-x[1])[:4]; peak=max([v for k,v in items]+[1])
        for i,(k,v) in enumerate(items):
            y=55+i*19; c.create_text(10,y,anchor='nw',text=k,fill='white'); c.create_rectangle(125,y,125+145*v/peak,y+12,fill='#36b9ac',outline=''); c.create_text(280,y,anchor='nw',text=str(v),fill='white')
        c.create_text(10,137,anchor='nw',text='Zone occupancy trend',fill='#a9bfd0'); vals=self.history[-45:]; peak=max(vals+[1]); pts=[z for i,v in enumerate(vals) for z in (10+i*7,170-20*v/peak)]
        if len(pts)>=4: c.create_line(*pts,fill='#ffb020',width=2)
    def log(self,msg):
        stamp=time.strftime('%Y-%m-%d %H:%M:%S'); self.events.insert('end',stamp+'  '+msg+'\n'); self.events.see('end')
        with open('logs/events.csv','a') as f: csv.writer(f).writerow([stamp,self.site.get(),msg])
    def snapshot(self):
        if self.latest is None: self.log('No current image available'); return
        path='logs/'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.ppm'; h,w=self.latest.shape[:2]
        with open(path,'wb') as f: f.write(('P6\n{} {}\n255\n'.format(w,h)).encode()+self.latest.tobytes())
        self.log('Evidence saved: '+path+' | '+self.primary);
        if self.other and self.other.frame and time.monotonic()-self.other.frame[2]<3:
            other=self.other.frame[0]; oh,ow=other.shape[:2]
            with open(path[:-4]+'_secondary.ppm','wb') as f: f.write(('P6\n{} {}\n255\n'.format(ow,oh)).encode()+other.tobytes())
    def record(self,event,sim=False):
        self.count+=1; self.incident_times.append(time.monotonic()); self.stats.set('Incidents: '+str(self.count)); self.log(('DEMO ' if sim else 'LIVE ') + event)
        if not sim: self.snapshot(); self.ext.incident(event)
        msg='DhafraGuard: '+event+' at '+self.site.get()+' '+self.lat.get()+','+self.lon.get()
        if sim or self.demo.get(): self.log('SIMULATED SMS to '+(self.phone.get() or 'demo contact')+': '+msg)
        elif self.auto.get() and time.monotonic()-self.last_alert>120:
            self.last_alert=time.monotonic(); self.request('send',msg,automatic=True)
    def simulate(self,event,level):
        if not self.demo.get(): messagebox.showinfo('Demo','Enable demo mode first.'); return
        self.counts={'possible fire' if level=='FIRE' else 'demo object':1}; self.inside_count=1; self.demo_until=time.monotonic()+30; self.set_level(level,'DEMO '+event); self.record(event,True)
        if level in ('CRITICAL','FIRE'): self.modem_tone(); self.log('SIMULATED emergency coordinator call and police escalation request; no real call')
    def clear_demo(self): self.demo_until=0; self.counts={}; self.inside_count=0; self.set_level('UNKNOWN','Awaiting fresh assessment')
    def mode_change(self):
        self.auto.set(False); self.clear_demo(); self.mode.set('DEMO - no network actions' if self.demo.get() else 'LIVE - manual contact controls'); self.log(self.mode.get())
    def arm(self):
        if self.auto.get() and (self.demo.get() or not self.valid_phone() or not messagebox.askyesno('Arm alerts','Automatically send hazard SMS to this consenting contact?')): self.auto.set(False)
    def valid_phone(self): return bool(re.fullmatch(r'\+[1-9][0-9]{7,14}',self.phone.get().strip()))
    def settings(self):
        c=dict(self.cfg); c.update(phone=self.phone.get().strip(),contact=self.contact.get(),site=self.site.get(),serial_port=self.port.get(),baud=int(self.baud.get()),device=self.dev.get(),device2=self.dev2.get(),format1=self.fmt.get(),format2=self.fmt2.get()); return c
    def save(self):
        try:
            c=self.settings(); c['sms_enabled']=False; c['latitude']=self.lat.get(); c['longitude']=self.lon.get(); c.update(servo_home=self.pt.home,servo_min=[v.get() for v in self.pt.lo],servo_max=[v.get() for v in self.pt.hi],servo_reverse=[v.get() for v in self.pt.reverse])
            with open('config.json','w') as f: json.dump(c,f,indent=2)
            self.log('Settings saved; live alerts must be armed each launch')
        except Exception as e: self.log('Settings error: '+str(e))
    def request(self,action,msg='',automatic=False):
        self.modem_tone()
        if action!='check' and self.demo.get(): self.log('SIMULATED '+action.upper()+' to '+(self.phone.get() or 'demo contact')+' '+msg); return
        if action!='check' and self.phone.get().strip() in ('+971999','+971998','+971997','+971112','+971911'): self.log('Public emergency numbers blocked in prototype'); return
        if action!='check' and not self.valid_phone(): self.log('Enter a valid international contact number'); return
        if action!='check' and not automatic and not messagebox.askyesno('Confirm live action','Perform '+action+' to '+self.phone.get()+'?'): return
        try: self.smsq.put_nowait((action,msg,self.settings())); self.gsmstatus.set('GSM: '+action+' queued')
        except Exception as e: self.log('GSM queue/settings error: '+str(e))
    def smsworker(self):
        while True:
            action,msg,cfg=self.smsq.get(); modem=None
            try:
                from gsm import GSM
                modem=GSM(cfg)
                if action=='check': result=modem.status().replace('\r',' ').replace('\n',' ')
                elif action=='send': modem.send(cfg['phone'],msg); result='SMS submitted; delivery not verified'
                else: modem.call(cfg['phone']); result='Call attempt completed; answer not verified'
                self.q.put(('gsm','GSM: '+result))
            except Exception as e: self.q.put(('gsm','GSM error: '+str(e)))
            finally:
                if modem: modem.close()
    def camera_assessment(self,camera,active,risk,unverified=False):
        now=time.monotonic()
        active=set(active)
        self.camera_alerts[camera]=(now,active,list(risk.get('warnings',[])),unverified)
        for event in active-self.camera_episodes[camera]:
            self.record('Camera {}: {}'.format(camera,event))
        self.camera_episodes[camera]=active

    def combine_alerts(self):
        if not self.ai.get() or self.ai_error:
            self.set_level('UNKNOWN','AI unavailable'); return
        now=time.monotonic(); active=[]; warnings=[]; unavailable=[]
        for camera in (1,2):
            stamp,events,notes,unverified=self.camera_alerts.get(camera,(0,set(),[],False))
            if now-stamp>5:
                unavailable.append(str(camera)); continue
            if unverified: unavailable.append(str(camera))
            active.extend('Camera {}: {}'.format(camera,e) for e in sorted(events))
            warnings.extend(notes)
        if active:
            self.set_level('FIRE' if any('Possible fire' in e for e in active) else 'CRITICAL',', '.join(active))
        elif unavailable:
            self.set_level('UNKNOWN','Zone assessment unavailable: camera '+', '.join(unavailable))
        else:
            self.set_level('PREVENTIVE' if warnings else 'NORMAL',', '.join(warnings) or 'Both zones clear')

    def tick(self):
        if self.closing: return
        try:
            while True:
                kind,val=self.q.get_nowait()
                if kind=='ai': self.aistatus.set(val)
                elif kind=='gsm': self.gsmstatus.set(val); self.log(val)
                elif kind=='failure': self.busy=False; self.ai_error=True; self.aistatus.set('AI error: '+val); self.set_level('UNKNOWN','AI unavailable')
                elif kind=='tracking_result':
                    self.busy=False; g,result,raw=val
                    if g==self.generation:
                        frame,active,events,counts,inside_count,risk,objects=result
                        self.second_result=time.monotonic(); self.second_frame=frame
                        self.second_status.set('Camera 2 | AI active | {} detections | {}'.format(sum(counts.values()), 'physical zone unverified while moving' if self.pt.mode=='AUTO' else 'image zone occupancy: {}'.format(inside_count)))
                        if self.pt.mode=='AUTO' and self.ai.get() and self.demo_until<=time.monotonic(): self.pt.update(objects,raw.shape)
                        if self.ai.get() and self.demo_until<=time.monotonic():
                            # A moving image polygon is not a surveyed physical zone.
                            if not getattr(self,'moving_view',False):
                                self.camera_assessment(2,active,risk)
                            else:
                                self.camera_assessment(2,[e for e in active if 'Possible fire' in e],risk,unverified=True)
                        self.other_seq=-1
                elif kind=='result':
                    self.busy=False; g,(frame,active,events,counts,inside_count,risk,objects),raw=val
                    if g==self.generation and self.ai.get() and self.cam and self.cam.frame and time.monotonic()-self.cam.frame[2]<3:
                        self.show(frame); self.last_result=time.monotonic()
                        if self.primary=="USB 2": self.set_level("UNKNOWN","Moving camera: fixed-zone safety assessment paused"); self.counts={}; self.inside_count=0
                        if self.primary=="USB 2" and self.demo_until<=time.monotonic(): self.pt.update(objects,raw.shape)
                        if self.demo_until<=time.monotonic() and self.primary=="USB 1":
                            self.pt.fixed(objects,raw.shape); self.counts=counts; self.inside_count=inside_count; self.ext.assess(risk,objects,raw)
                            self.camera_assessment(1,active,risk)


        except queue.Empty: pass
        if self.cam:
            item=self.cam.frame
            if self.cam.error or (not item and time.monotonic()-self.started>8) or (item and time.monotonic()-item[2]>3):
                self.generation+=1; self.camstatus.set('Camera stalled: reconnect or switch format'); self.set_level('UNKNOWN','Camera unavailable'); self.latest=None; self.view.configure(image='',text='No current frame')
            elif item and item[1]!=self.last_seq:
                frame,seq,stamp=item; self.last_seq=seq; means=frame.mean(axis=(0,1)); green=means[1]>means[0]+35 and means[1]>means[2]+35 and frame.std(axis=(0,1)).mean()<25
                self.camstatus.set('Camera: '+('invalid green frame' if green else 'live RGB | '+self.fmt.get()))
                if green or not self.ai.get() or self.det is None or self.ai_error: self.generation+=1; self.show(frame); self.set_level('UNKNOWN','Preview only')
                elif not self.busy:
                    if getattr(self,'det_gen',-1)!=self.generation: self.det.tracks.clear(); self.det.last.clear(); self.det.risk.previous.clear(); self.det.fire_hits=0; self.det_gen=self.generation
                    self.busy=True
                    other=self.other.frame if self.other else None
                    use_other=self.next_secondary and other is not None and time.monotonic()-other[2]<2 and other[1]!=self.secondary_ai_seq
                    if use_other:
                        self.secondary_ai_seq=other[1]; self.next_secondary=False; self.moving_view=self.pt.mode=='AUTO' and self.pt.target is not None
                        threading.Thread(target=self.infer,args=(other[0],self.generation,True),daemon=True).start()
                    else:
                        self.next_secondary=True
                        threading.Thread(target=self.infer,args=(frame,self.generation),daemon=True).start()
        now=time.monotonic(); self.clock.configure(text=time.strftime('%d %b %Y  |  %H:%M:%S'))
        if self.demo_until and now>=self.demo_until: self.clear_demo()
        if self.demo_until<=now and self.last_result and now-self.last_result>5: self.counts={}; self.counts={}; self.inside_count=0
        if now-getattr(self,'chart_time',0)>=1:
            self.chart_time=now; self.history.append(self.inside_count); self.history=self.history[-45:]; self.samples.append((now,sum(self.counts.values()),self.inside_count,self.count, int(self.level=='FIRE'), int(self.level in ('WARNING','CRITICAL','FIRE')))); self.samples=self.samples[-300:]; self.draw_chart(); self.draw_plots()
        if time.monotonic()-getattr(self,'second_result',0)>5: self.second_status.set('Camera 2 | awaiting fresh AI assessment')
        if self.demo_until<=now: self.combine_alerts()
        self.update_other(); self.pt.tick(); self.ext.tick(); self.audio_tick(); self.root.after(50,self.tick)
    def secondary_name(self):
        return 'USB 2' if self.primary=='USB 1' else 'USB 1'
    def camera_settings(self,name):
        return (self.dev.get(),self.fmt.get()) if name=='USB 1' else (self.dev2.get(),self.fmt2.get())
    def refresh_devices(self):
        self.combo.configure(values=devices()); self.combo2.configure(values=devices())
    def start_other(self):
        if self.other: self.other.close()
        self.other=None; self.other_seq=-1; self.second_result=0; self.secondary_ai_seq=-1; self.det2=None
        try:
            if os.path.realpath(self.dev.get())==os.path.realpath(self.dev2.get()): raise ValueError('Select two different capture devices')
            self.other=Camera(*self.camera_settings(self.secondary_name()))
        except Exception as e: self.secondary.configure(image='',text=str(e))
    def switch_primary(self):
        if self.cam: self.cam.close(); self.cam=None
        if self.other: self.other.close(); self.other=None
        self.primary=self.secondary_name(); self.primary_label.configure(text='PRIMARY • '+self.primary+' / AI'); self.secondary_label.configure(text='SECONDARY • '+self.secondary_name()+' / preview'); self.start(); self.start_other()
        self.log('Primary AI camera: '+self.primary)
    def update_other(self):
        if not self.other: return
        item=self.other.frame
        if self.other.error or (item and time.monotonic()-item[2]>3):
            self.secondary.configure(image='',text='Secondary '+self.secondary_name()+' unavailable\n'+(self.other.error or 'Stream stalled')+'\nUse Reconnect; see logs/camera.log'); return
        if item and item[1]!=self.other_seq:
            self.other_seq=item[1]; f=self.fit_frame(self.pt.overlay(self.second_frame if time.monotonic()-getattr(self,'second_result',0)<5 else item[0]) if self.pt.mode=='AUTO' else (self.second_frame if time.monotonic()-getattr(self,'second_result',0)<5 else item[0]),self.secondary); h,w=f.shape[:2]
            self.other_photo=tk.PhotoImage(data=('P6\n{} {}\n255\n'.format(w,h)).encode()+f.tobytes(),format='PPM'); self.secondary.configure(image=self.other_photo,text='')
    def fit_frame(self,frame,widget):
        h,w=frame.shape[:2]; avail=max(320,(self.views.winfo_width()-12)//2); height=max(240,self.views.winfo_height()-12); scale=min(avail/w,height/h,1.5); nw,nh=max(1,int(w*scale)),max(1,int(h*scale)); return frame[np.linspace(0,h-1,nh).astype(int)[:,None],np.linspace(0,w-1,nw).astype(int)[None,:]].copy()
    def reconnect(self):
        self.start(); self.start_other()
    def analytics_window(self,parent):
        self.analytics=parent; panel=tk.Frame(parent,bg='#0b2140'); panel.pack(side='bottom',fill='x',pady=4,before=self.views)
        bar=ttk.Frame(panel); bar.pack(fill='x'); ttk.Label(bar,text='LIVE TELEMETRY | Primary camera | History (s)').pack(side='left'); self.period=tk.StringVar(value='60'); ttk.Combobox(bar,textvariable=self.period,values=['30','60','120','300'],width=6,state='readonly').pack(side='left'); ttk.Button(bar,text='Export CSV',command=self.export_samples).pack(side='right')
        self.plots=[]
        for i,name in enumerate(['Objects','Zone occupancy','Incidents','Fire candidate','Red alert']):
            c=tk.Canvas(panel,height=105,width=120,bg='#102e50',highlightthickness=0); c.pack(side='left',fill='both',expand=True,padx=2); c.bind('<Button-1>',lambda e,j=i:self.plot_detail(j)); self.plots.append((name,c))
    def plot_detail(self,i):
        if self.samples: messagebox.showinfo(self.plots[i][0],str(self.samples[-1][i+1]),parent=self.root)
    def export_samples(self):
        path='logs/telemetry_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.csv'
        with open(path,'w') as f:
            writer=csv.writer(f); writer.writerow(['seconds_before_export','objects','zone','incidents','fire','red_alert']); now=time.monotonic(); writer.writerows([(round(now-r[0],2),)+r[1:] for r in self.samples])
        self.log('Telemetry exported: '+path)
    def embed_map(self,parent):
        from stationmap import StationMap
        self.stationmap=StationMap(parent,self.lat,self.lon,self.site)
        def heading(t): tk.Label(parent,text=t,bg='#173d68',fg='#66d9ff',font=('Sans',11,'bold')).pack(anchor='w',pady=(12,3))
        def line(var): tk.Label(parent,textvariable=var,bg='#102e50',fg='white',wraplength=280,justify='left',anchor='w',padx=8,pady=5).pack(fill='x',pady=2)
        heading('SYSTEM HEALTH'); line(self.camstatus); line(self.aistatus); line(self.second_status); line(self.gsmstatus)
        heading('ACTIVE CAMERA TELEMETRY'); self.servo_info=tk.StringVar(value='Servo disabled'); line(self.servo_info)
        heading('INCIDENT STATUS'); line(self.hazard); line(self.stats)
        ttk.Button(parent,text='Station location settings',command=self.location_window).pack(fill='x',pady=5)
        def telemetry():
            if self.closing: return
            if hasattr(self,'pt'): self.servo_info.set(self.pt.status.get()+'\nPAN / TILT: {:.0f} / {:.0f} µs'.format(*self.pt.pos))
            self.root.after(300,telemetry)
        self.root.after(300,telemetry)
    def draw_plots(self):
        if not getattr(self,'analytics',None) or not self.analytics.winfo_exists(): return
        span=int(self.period.get()); now=time.monotonic(); rows=[r for r in self.samples if now-r[0]<=span]
        for i,(name,c) in enumerate(self.plots):
            c.delete('all'); w=max(100,c.winfo_width()); h=max(75,c.winfo_height()); vals=[r[i+1] for r in rows]; peak=max(vals+[1]); c.create_text(12,10,anchor='nw',text=name+'  |  '+str(vals[-1] if vals else '—'),fill='#66d9ff'); c.create_line(35,h-20,w-12,h-20,fill='#536879'); c.create_text(35,h-8,text='-'+str(span)+'s',fill='white'); c.create_text(w-25,h-8,text='now',fill='white'); pts=[]
            for r in rows: pts.extend([35+(w-47)*(1-(now-r[0])/span),h-20-(h-45)*r[i+1]/peak])
            if len(pts)>=4: c.create_line(*pts,fill=['#38bdf8','#fbbf24','#34d399','#fb923c','#f87171'][i],width=2)
    def location_window(self):
        import webbrowser
        win=tk.Toplevel(self.root); win.title('Monitoring station location'); ttk.Label(win,text='Enter surveyed or GPS coordinates (decimal degrees)').pack(); ttk.Entry(win,textvariable=self.lat).pack(); ttk.Entry(win,textvariable=self.lon).pack(); ttk.Entry(win,textvariable=self.site).pack()
        def show():
            try:
                lat,lon=float(self.lat.get()),float(self.lon.get()); assert -90<=lat<=90 and -180<=lon<=180
                webbrowser.open('https://www.google.com/maps/search/?api=1&query={},{}'.format(lat,lon)); self.save(); self.stationmap.refresh()
            except Exception: messagebox.showerror('Location','Enter valid coordinates',parent=win)
        ttk.Button(win,text='Save and update embedded map',command=lambda:(self.save(),self.stationmap.refresh())).pack(); ttk.Button(win,text='Open external map',command=show).pack(); ttk.Label(win,text='Internet is not GPS. Enter verified coordinates.').pack()
    def open_demo(self):
        win=tk.Toplevel(self.root); win.title('SIMULATION ONLY | no GSM transmission'); win.configure(bg='#0b2140'); win.geometry('650x430'); status=tk.StringVar(value='Choose a scenario'); tk.Label(win,textvariable=status,bg='#0b2140',fg='white',font=('Sans',16),wraplength=600).pack(pady=20); lamp=tk.Canvas(win,width=120,height=90,bg='#0b2140',highlightthickness=0); lamp.pack(); light=lamp.create_oval(25,5,95,75,fill='#24d17e'); log=tk.Text(win,height=6); log.pack(fill='both',expand=True); state={'active':False,'proc':None,'kind':'zone'}
        def stop():
            state['active']=False
            if state['proc'] and state['proc'].poll() is None: state['proc'].terminate()
            status.set('Simulation clear'); lamp.itemconfigure(light,fill='#24d17e')
        def scenario(name,kind):
            stop(); state['active']=True; state['kind']=kind; status.set(name); log.insert('end',datetime.now().isoformat()+' SIMULATED SMS / call: '+name+'\n')
        def pulse():
            if not win.winfo_exists(): return
            if state['active']:
                lamp.itemconfigure(light,fill='#ef4444' if int(time.monotonic()*3)%2 else '#354555')
                if self.sound.get() and self.level not in ('WARNING','CRITICAL','FIRE') and (not state['proc'] or state['proc'].poll() is not None):
                    try: state['proc']=subprocess.Popen(['aplay','-q','sounds/'+state['kind']+'.wav'])
                    except OSError: pass
            win.after(200,pulse)
        for name,kind in [('Pedestrian intrusion','zone'),('Vehicle intrusion','zone'),('Possible fire','fire'),('Suspected accident','zone')]: ttk.Button(win,text=name,command=lambda n=name,k=kind:scenario(n,k)).pack(side='left')
        ttk.Button(win,text='Clear',command=stop).pack(side='left'); win.protocol('WM_DELETE_WINDOW',lambda:(stop(),win.destroy())); pulse()
    def close(self):
        self.closing=True; self.pt.stop(); self.ext.close(); self.stop_audio()
        if self.modem_audio and self.modem_audio.poll() is None: self.modem_audio.terminate()
        if self.cam: self.cam.close()
        if self.other: self.other.close()
        self.root.destroy()

if __name__=='__main__':
    os.makedirs('logs',exist_ok=True); root=tk.Tk(); App(root); root.mainloop()
