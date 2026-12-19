import os, fcntl, time, tkinter as tk
from tkinter import ttk, messagebox

class PWM:
    def __init__(self):
        self.fd=os.open('/dev/i2c-1',os.O_RDWR)
        try:
            fcntl.ioctl(self.fd,0x0703,0x40)
            self.write(0,0x10); self.write(0xfe,121); self.write(0,0x20)
            time.sleep(.01); self.write(0,0xa0)
            self.off()
        except Exception:
            os.close(self.fd); raise
    def write(self,reg,*values):
        data=bytes([reg]+list(values))
        if os.write(self.fd,data)!=len(data): raise IOError('Short I2C write')
    def pulse(self,ch,us):
        n=round(us*4096/20000); self.write(6+4*ch,0,0,n&255,n>>8)
    def off(self):
        for ch in (0,1): self.write(6+4*ch,0,0,0,16)
    def close(self):
        try: self.off()
        finally: os.close(self.fd)

ALLOWED=('car','truck','bus','bicycle','motorbike','motorcycle','sports ball','bottle','chair','backpack','cup','cell phone','book','remote','keyboard','mouse','laptop','toy','suitcase','handbag','umbrella','stop sign','traffic light','bench','clock','vase','pottedplant','potted plant','tvmonitor','tv','microwave','bowl','banana','apple','orange')
class PanTilt:
    def __init__(self,app,parent):
        self.app=app; self.startup_pending=bool(app.cfg.get('servo_calibrated',False)); self.hw=None; self.mode='OFF'; self.pos=[1500,1500]; self.last=0; self.seen=0; self.history=[]; self.target=None; self.armed=False; self.fixed_seen=0; self.fixed_id=None; self.lock_class=None; self.box=None; self.last_fixed=0
        self.home=list(app.cfg.get('servo_home',[1500,1500])); self.status=tk.StringVar(value='Servo OFF'); self.kind=tk.StringVar(value='any supported object'); self.reverse=[tk.BooleanVar(value=app.cfg.get('servo_reverse',[False,False])[0]),tk.BooleanVar(value=app.cfg.get('servo_reverse',[False,False])[1])]; self.gain=tk.DoubleVar(value=43)
        self.lo=[tk.IntVar(value=app.cfg.get('servo_min',[1400,1400])[0]),tk.IntVar(value=app.cfg.get('servo_min',[1400,1400])[1])]; self.hi=[tk.IntVar(value=app.cfg.get('servo_max',[1600,1600])[0]),tk.IntVar(value=app.cfg.get('servo_max',[1600,1600])[1])]
        ttk.Button(parent,text='Pan–Tilt',command=self.window).pack(side='right'); self.row=ttk.Frame(app.root); self.row.pack(fill='x',before=app.views.master.master,padx=10)
        ttk.Label(self.row,textvariable=self.status).pack(side='left'); ttk.Button(self.row,text='STOP SERVOS',command=self.stop).pack(side='right')
    def window(self):
        w=tk.Toplevel(self.app.root); w.title('Pan–Tilt control | USB 2'); w.protocol('WM_DELETE_WINDOW',w.destroy)
        ttk.Label(w,text='Support bracket; verify supply and travel before enabling.').pack()
        ttk.Button(w,text='Enable manual (center)',command=self.enable).pack(fill='x')
        for ch,name in enumerate(('PAN / CH0','TILT / CH1')):
            r=ttk.Frame(w); r.pack(fill='x'); ttk.Label(r,text=name).pack(side='left')
            ttk.Button(r,text='− 10 µs',command=lambda c=ch:self.manual(c,-10)).pack(side='left'); ttk.Button(r,text='+ 10 µs',command=lambda c=ch:self.manual(c,10)).pack(side='left')
            ttk.Checkbutton(r,text='Reverse auto',variable=self.reverse[ch]).pack(side='left')
            r=ttk.Frame(w); r.pack(); ttk.Label(r,text='Min / max µs').pack(side='left'); ttk.Entry(r,textvariable=self.lo[ch],width=7).pack(side='left'); ttk.Entry(r,textvariable=self.hi[ch],width=7).pack(side='left')
        ttk.Combobox(w,textvariable=self.kind,values=('any supported object',)+ALLOWED,state='readonly').pack(); ttk.Label(w,text='Gain divisor (pixels per degree)').pack(); ttk.Scale(w,from_=15,to=100,variable=self.gain).pack(fill='x')
        ttk.Button(w,text='Save current position as HOME',command=self.save_home).pack(fill='x'); ttk.Button(w,text='Arm automatic zone tracking (USB 2)',command=self.auto).pack(fill='x'); ttk.Button(w,text='STOP / disable PWM',command=self.stop).pack(fill='x'); ttk.Label(w,textvariable=self.status).pack()
        chart=tk.Canvas(w,width=420,height=100,bg='#172535'); chart.pack();
        def draw():
            if not w.winfo_exists(): return
            chart.delete('all'); chart.create_line(0,50,420,50,fill='gray');
            for k,color in ((0,'cyan'),(1,'orange')):
                pts=[(i*4,50-45*v[k]) for i,v in enumerate(self.history[-100:])]; flat=[a for p in pts for a in p]
                if len(flat)>=4: chart.create_line(*flat,fill=color,width=2)
            chart.create_text(5,8,anchor='nw',text='Normalized error: X cyan / Y orange',fill='white'); w.after(250,draw)
        draw()
    def save_home(self):
        if self.mode != "MANUAL": return
        self.home=list(self.pos); self.app.cfg['servo_calibrated']=True; self.app.save(); self.status.set("HOME saved: {} / {} µs".format(*self.home))
    def limits(self,ch):
        a,b=self.lo[ch].get(),self.hi[ch].get()
        if not 1000<=a<=self.home[ch]<=b<=2000: raise ValueError('Limits must contain HOME and stay within 1000–2000 µs')
        return a,b
    def move(self,ch,value):
        a,b=self.limits(ch); self.pos[ch]=max(a,min(b,float(value))); self.hw.pulse(ch,self.pos[ch])
    def enable(self):
        if not messagebox.askyesno('Servo power','Confirm rated supply, clear travel, supported bracket and calibrated center. Enable movement?'): return
        self.stop()
        try:
            self.hw=PWM(); self.mode='MANUAL'; self.move(0,self.home[0]); self.move(1,self.home[1]); self.status.set('Manual: {} / {} µs'.format(*self.pos))
        except Exception as e: self.fail(e)
    def manual(self,ch,delta):
        if self.mode!='MANUAL': return
        try: self.move(ch,self.pos[ch]+delta); self.status.set('Manual: {} / {} µs'.format(*self.pos))
        except Exception as e: self.fail(e)
    def auto(self):
        if self.app.primary!='USB 1' or not self.app.ai.get():
            self.status.set('Select fixed USB 1 as primary and enable AI'); return
        if self.mode!='MANUAL': self.enable()
        if self.mode!='MANUAL': return
        self.mode='AUTO'; self.target=None; self.fixed_id=None; self.lock_class=None; self.box=None
        self.fixed_seen=0; self.fixed_occupied=False; self.last_fixed=time.monotonic(); self.status.set('AUTO ARMED | waiting for zone object')
    def release(self,reason):
        self.target=None; self.fixed_id=None; self.lock_class=None; self.box=None
        try:
            for ch in (0,1): self.move(ch,self.home[ch])
            self.status.set('AUTO ARMED | '+reason+' | waiting')
        except Exception as e: self.fail(e)
    def fixed(self,objects,shape):
        self.last_fixed=time.monotonic()
        # Fixed camera provides an independent physical-zone occupancy check.
        import cv2, numpy as np
        h,w=shape[:2]; zone=np.array([[int(x*w),int(y*h)] for x,y in self.app.cfg['zone']],np.int32)
        self.fixed_occupied=any(o[1] in ALLOWED and cv2.pointPolygonTest(zone,tuple(map(float,o[2])),False)>=0 for o in objects)
    def update(self,objects,shape):
        if self.mode!='AUTO': return
        import cv2, numpy as np
        now=time.monotonic(); h,w=shape[:2]
        zone=np.array([[int(x*w),int(y*h)] for x,y in self.app.cfg.get('zone2',self.app.cfg['zone'])],np.int32)
        candidates=[o for o in objects if o[1] in ALLOWED and (self.kind.get()=='any supported object' or o[1]==self.kind.get())]
        if self.target is None:
            candidates=[o for o in candidates if cv2.pointPolygonTest(zone,tuple(map(float,o[2])),False)>=0]
            if not candidates:
                self.status.set('WAITING | Camera 2 zone: '+(', '.join(o[1] for o in objects) or 'no detections')+' | no eligible target in zone'); return
            candidates=[min(candidates,key=lambda o:(o[3][0]+o[3][2]/2-w/2)**2+(o[3][1]+o[3][3]/2-h/2)**2)]
        else:
            candidates=[o for o in candidates if o[0]==self.target and o[1]==self.lock_class]
            # Moving image cannot establish physical zone exit; timeout on target loss.
        if len(candidates)!=1:
            self.box=None; self.status.set('TARGET LOST | holding position')
            if now-self.seen>3: self.release('Target lost')
            return
        o=candidates[0]; self.target=o[0]; self.lock_class=o[1]; self.seen=now; self.box=o[3]
        x,y,bw,bh=o[3]; errors=((x+bw/2-w/2)*640/w,(y+bh/2-h/2)*480/h)
        self.history.append((errors[0]/320,errors[1]/240)); self.history=self.history[-100:]; self.centered=all(abs(e)<=15 for e in errors)
        try:
            for ch,e in enumerate(errors):
                if abs(e)>15:
                    delta=e/max(15,self.gain.get())*(1500/180)
                    self.move(ch,self.pos[ch]+max(-50,min(50,delta))*(-1 if self.reverse[ch].get() else 1))
            self.status.set('{} {} | PWM {:.0f} / {:.0f} us | error {:.1f}, {:.1f} px'.format('TARGET LOCKED' if self.centered else 'TRACKING',o[1],*self.pos,*errors))
        except Exception as e: self.fail(e)
    def overlay(self,frame):
        import cv2
        frame=frame.copy(); h,w=frame.shape[:2]
        cv2.drawMarker(frame,(w//2,h//2),(255,255,0),cv2.MARKER_CROSS,30,2)
        if self.box is not None and self.mode=='AUTO' and time.monotonic()-self.seen<3:
            x,y,bw,bh=self.box; cv2.rectangle(frame,(x,y),(x+bw,y+bh),(0,255,255),3)
            cv2.line(frame,(w//2,h//2),(x+bw//2,y+bh//2),(255,255,0),2)
            cv2.putText(frame,('{} #{}'.format('TARGET LOCKED' if getattr(self,'centered',False) else 'TRACKING',self.target)),(10,28),0,.7,(0,255,255),2)
        else: cv2.putText(frame,'AUTO: WAITING / ACQUIRING' if self.mode=='AUTO' else 'SERVO '+self.mode,(10,28),0,.6,(255,255,0),2)
        return frame
    def tick(self):
        if self.startup_pending and self.mode=='OFF' and self.app.det is not None and self.app.other and self.app.other.frame and time.monotonic()-self.app.other.frame[2]<2:
            self.startup_pending=False
            try:
                self.hw=PWM(); self.mode='MANUAL'; self.move(0,self.home[0]); self.move(1,self.home[1]); self.auto()
            except Exception as e: self.fail(e)
        if self.mode!='AUTO': return
        now=time.monotonic()
        if self.app.primary!='USB 1' or not self.app.ai.get() or self.app.ai_error or self.app.demo_until>now or not self.app.other or self.app.other.error or not self.app.other.frame or now-self.app.other.frame[2]>3:
            self.stop(); self.status.set('Auto stopped: invalid or stale feed; re-arm'); return
        if self.target is not None and now-self.seen>5: self.release('Lock timeout')
    def fail(self,e):
        self.stop(); self.status.set('Servo error: '+str(e))
    def stop(self):
        self.startup_pending=False; self.mode='OFF'; self.target=None; self.fixed_id=None; self.box=None; self.lock_class=None
        if self.hw:
            try: self.hw.close()
            except Exception: pass
            self.hw=None
        self.status.set('Servo OFF (PWM disabled if communication available)')
