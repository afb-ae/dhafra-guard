import subprocess, threading, time, glob, os
import numpy as np

class Camera:
    def __init__(self, device, fmt, width=640, height=480):
        self.device, self.fmt = device, fmt
        self.width, self.height = width, height
        self.frame = None; self.seq = 0; self.stamp = 0; self.error = ''; self.closed = False
        self.log = open('logs/camera.log','ab')
        args=['ffmpeg','-nostdin','-hide_banner','-loglevel','warning','-f','v4l2','-input_format',fmt,'-video_size','{}x{}'.format(width,height),'-i',device,'-an','-vf','scale={}:{}'.format(width,height),'-pix_fmt','rgb24','-f','rawvideo','-threads','1','pipe:1']
        try: self.proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=self.log,bufsize=0)
        except Exception: self.log.close(); raise
        threading.Thread(target=self.reader,daemon=True).start()
    def reader(self):
        n=self.width*self.height*3
        try:
            while not self.closed:
                data=bytearray()
                while len(data)<n:
                    part=self.proc.stdout.read(n-len(data))
                    if not part: raise RuntimeError('Camera stream ended; see logs/camera.log')
                    data.extend(part)
                frame=np.frombuffer(data,dtype=np.uint8).reshape(self.height,self.width,3)
                self.frame=(frame,self.seq+1,time.monotonic()); self.seq+=1
        except Exception as e: self.error=str(e)
    def close(self):
        self.closed=True
        if self.proc.poll() is None:
            self.proc.terminate()
            try: self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired: self.proc.kill(); self.proc.wait()
        self.log.close()

def devices(): return sorted(glob.glob('/dev/v4l/by-id/*video-index0')+glob.glob('/dev/video[0-9]*'))
