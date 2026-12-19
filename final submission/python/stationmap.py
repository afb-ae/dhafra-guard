import tkinter as tk
from tkinter import ttk
import os, threading, queue, urllib.request, urllib.parse, base64, webbrowser

class StationMap:
    def __init__(self,parent,lat,lon,site):
        self.lat,self.lon,self.site=lat,lon,site
        self.zoom=14; self.generation=0; self.q=queue.Queue(); self.photo=None
        bar=ttk.Frame(parent); bar.pack(fill='x')
        ttk.Label(bar,text='STATION LOCATION').pack(side='left')
        ttk.Button(bar,text='Refresh',command=self.refresh).pack(side='right')
        self.c=tk.Canvas(parent,width=300,height=180,bg='#172a3c',highlightthickness=0); self.c.pack(fill='x')
        self.status=ttk.Label(parent,wraplength=300); self.status.pack(fill='x')
        ttk.Button(parent,text='Open Google Maps',command=self.open).pack(fill='x')
        self.c.after(150,self.poll); self.refresh()
    def coords(self):
        try:
            a,b=float(self.lat.get()),float(self.lon.get())
            if not (-90<=a<=90 and -180<=b<=180): raise ValueError()
            return a,b,False
        except (ValueError,TypeError): return 23.65,53.70,True
    def open(self):
        a,b,_=self.coords(); webbrowser.open('https://www.google.com/maps/search/?api=1&query={},{}'.format(a,b))
    def refresh(self):
        self.generation+=1; gen=self.generation; a,b,overview=self.coords()
        name='Al Dhafra regional reference (not GPS)' if overview else self.site.get()
        self.status.configure(text='{} | {:.5f}, {:.5f}'.format(name,a,b))
        self.c.delete('all'); self.c.create_text(150,45,text='STATION COORDINATES',fill='#76e4d1'); self.c.create_text(150,85,text='{:.5f}, {:.5f}'.format(a,b),fill='white'); self.c.create_text(150,125,text='Google Maps available via button',fill='white',width=270)
        key=os.environ.get('GOOGLE_MAPS_API_KEY','').strip()
        if not key: return
        params={'center':'{},{}'.format(a,b),'zoom':10 if overview else self.zoom,'size':'300x180','format':'png','key':key}
        if not overview: params['markers']='color:red|{},{}'.format(a,b)
        def worker():
            try:
                url='https://maps.googleapis.com/maps/api/staticmap?'+urllib.parse.urlencode(params)
                with urllib.request.urlopen(url,timeout=10) as r:
                    if 'image/png' not in r.headers.get('Content-Type',''): raise ValueError('Map not returned')
                    data=r.read(2000000)
                self.q.put((gen,data))
            except Exception: self.q.put((gen,None))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                gen,data=self.q.get_nowait()
                if gen!=self.generation: continue
                if data:
                    try:
                        self.photo=tk.PhotoImage(data=base64.b64encode(data).decode('ascii')); self.c.delete('all'); self.c.create_image(0,0,image=self.photo,anchor='nw')
                    except tk.TclError: self.status.configure(text=self.status.cget('text')+' | Map image unavailable')
                else: self.status.configure(text=self.status.cget('text')+' | Google map request failed')
        except queue.Empty: pass
        self.c.after(150,self.poll)
