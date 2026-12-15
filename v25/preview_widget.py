"""Embedded video-only preview; OpenCV and Pillow required."""
import tkinter as tk
from tkinter import ttk
import time
import subprocess
import os
from pathlib import Path
import cv2
from PIL import Image, ImageTk
from dataclasses import replace

class Preview(ttk.Frame):
    def __init__(self,parent,ffmpeg='ffmpeg'):
        super().__init__(parent)
        self.ffplay=str(Path(ffmpeg).with_name('ffplay.exe' if os.name=='nt' else 'ffplay'))
        self.audio=None
        self.layers=[]
        self.output_size=lambda:(3840,2160)
        self.layer_cache={}
        self.drag=None
        self.path=None
        self.audio_enabled=tk.BooleanVar(master=self,value=True)
        self.effect='original'
        self.adjustments=(0.0,1.0,1.0)
        self.cap=None
        self.job=None
        self.playing=False
        self.fps=30
        self.image=ttk.Label(self,anchor="center")
        self.image.pack(fill="both",expand=True)
        self.image.bind("<ButtonPress-1>",self.layer_press)
        self.image.bind("<B1-Motion>",self.layer_drag)
        self.image.bind("<ButtonRelease-1>",lambda e:setattr(self,"drag",None))
        self.image.bind("<MouseWheel>",self.layer_resize)
        self.clock=ttk.Label(self,text="00:00:00.000")
        self.clock.pack()
        self.seek=ttk.Scale(self,from_=0,to=1)
        self.seek.pack(fill="x")
        self.seek.bind("<ButtonRelease-1>",self.scrub)
        ttk.Button(self,text="Reproduzir / Pausar",command=self.toggle).pack()
        ttk.Checkbutton(self,text="Áudio no preview",variable=self.audio_enabled,command=self.restart_audio).pack()
        self.bind("<Destroy>",self.cleanup,add="+")
    def load(self,path):
        self.pause()
        if self.cap:self.cap.release()
        self.path=str(path)
        self.cap=cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            self.cap.release();self.cap=None
            raise ValueError("Não foi possível abrir o vídeo")
        self.fps=self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.seek.configure(to=max(0,self.cap.get(cv2.CAP_PROP_FRAME_COUNT)-1))
        self.show()
    def show(self):
        if not self.cap:return False
        ok,frame=self.cap.read()
        if not ok:return False
        index=max(0,self.cap.get(cv2.CAP_PROP_POS_FRAMES)-1)
        ms=round(index/self.fps*1000)
        seconds,ms=divmod(ms,1000)
        minutes,seconds=divmod(seconds,60)
        hours,minutes=divmod(minutes,60)
        self.clock.configure(text=f"{hours:02d}:{minutes:02d}:{seconds:02d}.{ms:03d}")
        self.seek.set(index)
        if self.effect=="gray":
            frame=cv2.cvtColor(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
        elif self.effect=="contrast":
            frame=cv2.convertScaleAbs(frame,alpha=1.25,beta=-16)
        elif self.effect=="bright":
            frame=cv2.convertScaleAbs(frame,alpha=1,beta=25)
        brightness,contrast,saturation=self.adjustments
        if self.adjustments!=(0.0,1.0,1.0):
            import numpy as np
            frame=np.clip((frame.astype(np.float32)-128)*contrast+128+brightness*255,0,255).astype(np.uint8)
            hsv=cv2.cvtColor(frame,cv2.COLOR_BGR2HSV)
            hsv[:,:,1]=np.clip(hsv[:,:,1].astype(np.float32)*saturation,0,255).astype(np.uint8)
            frame=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
        im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
        im.thumbnail((640,360))
        self.preview_size=im.size
        self.layer_boxes=[]
        ow,oh=self.output_size()
        if ow>0 and oh>0:
            sx,sy=im.width/ow,im.height/oh
            for i,layer in enumerate(self.layers):
                if not layer.image or not layer.start<=index/self.fps<=layer.end:continue
                try:
                    if layer.source not in self.layer_cache:
                        with Image.open(layer.source) as src:self.layer_cache[layer.source]=src.convert("RGBA")
                    src=self.layer_cache[layer.source]
                    w=max(1,round(layer.width*sx))
                    h=max(1,round(layer.width*src.height/src.width*sy))
                    overlay=src.resize((w,h))
                    overlay.putalpha(overlay.getchannel("A").point(lambda a:round(a*layer.opacity)))
                    lx,ly=layer.position_at(index/self.fps)
                    x,y=round(lx*sx),round(ly*sy)
                    im.paste(overlay,(x,y),overlay)
                    self.layer_boxes.append((i,x,y,w,h))
                except (OSError,ValueError):continue
        self.photo=ImageTk.PhotoImage(im)
        self.image.configure(image=self.photo)
        return True
    def layer_hit(self,event):
        if not hasattr(self,"preview_size"):return None
        w,h=self.preview_size
        x=event.x-(self.image.winfo_width()-w)/2
        y=event.y-(self.image.winfo_height()-h)/2
        for i,a,b,c,d in reversed(self.layer_boxes):
            if a<=x<=a+c and b<=y<=b+d:return i
        return None
    def layer_press(self,event):
        i=self.layer_hit(event)
        if i is not None:
            self.pause()
            self.drag=(i,event.x,event.y,self.layers[i])
    def layer_drag(self,event):
        if self.drag is None:return
        i,x,y,layer=self.drag
        if i>=len(self.layers):return
        w,h=self.preview_size
        ow,oh=self.output_size()
        self.layers[i]=replace(layer,x=round(layer.x+(event.x-x)*ow/w),y=round(layer.y+(event.y-y)*oh/h))
        self.set_effect(self.effect)
    def layer_resize(self,event):
        i=self.layer_hit(event)
        if i is not None:
            layer=self.layers[i]
            self.layers[i]=replace(layer,width=max(2,min(8192,round(layer.width*(1.1 if event.delta>0 else 1/1.1)))))
            self.set_effect(self.effect)
    def set_adjustments(self,brightness,contrast,saturation):
        self.adjustments=(brightness,contrast,saturation)
        self.set_effect(self.effect)
    def set_effect(self,effect):
        self.effect=effect
        if self.cap and not self.playing:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES,max(0,self.cap.get(cv2.CAP_PROP_POS_FRAMES)-1))
            self.show()
    def stop_audio(self):
        if self.audio and self.audio.poll() is None:self.audio.terminate()
        self.audio=None
    def restart_audio(self):
        self.stop_audio()
        if self.playing and self.audio_enabled.get() and self.path:
            try:
                self.audio=subprocess.Popen([self.ffplay,'-nodisp','-autoexit','-loglevel','error','-ss',str(self.seek.get()/self.fps),'-vn',self.path],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            except OSError:self.audio_enabled.set(False)
    def scrub(self,event=None):
        if self.cap:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES,int(self.seek.get()))
            self.show()
            self.restart_audio()
    def tick(self):
        self.job=None
        if not self.playing:return
        start=time.monotonic()
        if not self.show():
            self.pause();return
        delay=max(1,round(1000*(1/self.fps-(time.monotonic()-start))))
        self.job=self.after(delay,self.tick)
    def pause(self):
        self.stop_audio()
        self.playing=False
        if self.job is not None:self.after_cancel(self.job);self.job=None
    def toggle(self):
        if self.playing:self.pause()
        elif self.cap:self.playing=True;self.restart_audio();self.tick()
    def cleanup(self,event):
        if event.widget is self:
            self.pause()
            if self.cap:self.cap.release();self.cap=None
