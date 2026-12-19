"""Experimental image-plane safety analytics; no identity recognition."""
import time, math, os, json, csv, threading, collections
import numpy as np

class Risk:
    def __init__(self):
        self.heat=np.zeros((12,16),dtype=int); self.previous={}; self.last=0
    def update(self, objects, zone, rgb, now):
        import cv2
        h,w=rgb.shape[:2]; center=zone.mean(axis=0); outer=np.clip(center+(zone-center)*1.35,[0,0],[w-1,h-1]).astype(np.int32)
        warnings=[]; critical=[]; trajectories=[]; current={}
        for tid,name,p,box,still in objects:
            p=np.asarray(p,dtype=float); old=self.previous.get(tid); v=np.zeros(2)
            if old and .05<now-old[1]<3: v=(p-old[0])/(now-old[1])
            current[tid]=(p,now); future=p+v*1.5
            test=lambda poly,q: cv2.pointPolygonTest(poly,tuple(map(float,q)),False)>=0
            if not test(zone,p) and (test(outer,p) or test(zone,future)): warnings.append(name+' approaching zone')
            if name=='person' and still>12 and box[2]>box[3]*1.25: critical.append('Possible fallen or motionless person')
            trajectories.append((name,p,v,future))
            if test(zone,p): self.heat[min(11,max(0,int(p[1]*12/h))),min(15,max(0,int(p[0]*16/w)))]+=1
        for name,p,v,f in trajectories:
            if name!='person': continue
            for n,q,u,g in trajectories:
                if n not in ('car','truck','bus','motorbike','motorcycle','bicycle'): continue
                d=p-q; dv=v-u; den=float(dv@dv)
                if den>25:
                    t=-float(d@dv)/den
                    if 0<t<2 and np.linalg.norm(d+t*dv)<w*.045: warnings.append('Potential pedestrian/vehicle conflict (image plane)')
        self.previous=current
        gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY); contrast=float(gray.std()); sharp=float(cv2.Laplacian(gray,cv2.CV_32F).var()); visibility='Reduced image clarity' if contrast<22 or sharp<35 else 'Image clarity normal'
        score=max(0,100-15*len(set(warnings))-30*len(set(critical))-(15 if visibility.startswith('Reduced') else 0))
        return dict(warnings=sorted(set(warnings)),critical=sorted(set(critical)),outer=outer,trajectories=trajectories,visibility=visibility,score=score,heat=self.heat.copy())

class Replay:
    def __init__(self): self.buffer=collections.deque(maxlen=20); self.pending=[]; self.last=0
    def sample(self,frame,now,camera):
        if now-self.last<.5: return
        self.last=now; item=(now,frame.copy(),camera); self.buffer.append(item)
        for job in self.pending[:]:
            if now<=job[0]: job[2].append(item)
            else: self.pending.remove(job); self.write(job)
    def trigger(self,now,path):
        if len(self.pending)<2: self.pending.append((now+20,path,list(self.buffer)))
    def write(self,job):
        def worker():
            import cv2
            _,path,items=job
            if not items:return
            h,w=items[0][1].shape[:2]; out=cv2.VideoWriter(path,cv2.VideoWriter_fourcc(*'MJPG'),2,(w,h))
            if not out.isOpened(): return
            for _,f,c in items:
                b=cv2.cvtColor(f,cv2.COLOR_RGB2BGR); cv2.putText(b,c,(10,20),0,.5,(255,255,255),1); out.write(b)
            out.release()
        threading.Thread(target=worker,daemon=True).start()
    def flush(self):
        for job in self.pending: self.write(job)
        self.pending=[]

def pdf_report(path,lines):
    # Dependency-free single-page PDF, ASCII text only.
    def esc(s): return str(s).encode('ascii','replace').decode().replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
    stream='BT /F1 12 Tf 45 790 Td 17 TL '+ ' T* '.join('('+esc(s[:100])+') Tj' for s in lines[:42])+' ET'
    objs=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [3 0 R] /Count 1 >>','<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>','<< /Length {} >>\nstream\n{}\nendstream'.format(len(stream),stream)]
    data=b'%PDF-1.4\n'; offsets=[0]
    for i,o in enumerate(objs,1): offsets.append(len(data)); data+=('{} 0 obj\n{}\nendobj\n'.format(i,o)).encode('ascii')
    pos=len(data); data+=('xref\n0 6\n0000000000 65535 f \n'+''.join('{:010d} 00000 n \n'.format(x) for x in offsets[1:])+'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{}\n%%EOF\n'.format(pos)).encode('ascii'); open(path,'wb').write(data)
