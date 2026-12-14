"""Embedded video-only preview; OpenCV and Pillow required."""
import tkinter as tk
from tkinter import ttk
import time
import cv2
from PIL import Image, ImageTk

class Preview(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent)
        self.effect='original'
        self.adjustments=(0.0,1.0,1.0)
        self.cap=None
        self.job=None
        self.playing=False
        self.fps=30
        self.image=ttk.Label(self,anchor="center")
        self.image.pack(fill="both",expand=True)
        self.clock=ttk.Label(self,text="00:00:00.000")
        self.clock.pack()
        self.seek=ttk.Scale(self,from_=0,to=1)
        self.seek.pack(fill="x")
        self.seek.bind("<ButtonRelease-1>",self.scrub)
        ttk.Button(self,text="Reproduzir / Pausar",command=self.toggle).pack()
        self.bind("<Destroy>",self.cleanup,add="+")
    def load(self,path):
        self.pause()
        if self.cap:self.cap.release()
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
        self.photo=ImageTk.PhotoImage(im)
        self.image.configure(image=self.photo)
        return True
    def set_adjustments(self,brightness,contrast,saturation):
        self.adjustments=(brightness,contrast,saturation)
        self.set_effect(self.effect)
    def set_effect(self,effect):
        self.effect=effect
        if self.cap and not self.playing:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES,max(0,self.cap.get(cv2.CAP_PROP_POS_FRAMES)-1))
            self.show()
    def scrub(self,event=None):
        if self.cap:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES,int(self.seek.get()))
            self.show()
    def tick(self):
        self.job=None
        if not self.playing:return
        start=time.monotonic()
        if not self.show():
            self.playing=False;return
        delay=max(1,round(1000*(1/self.fps-(time.monotonic()-start))))
        self.job=self.after(delay,self.tick)
    def pause(self):
        self.playing=False
        if self.job is not None:self.after_cancel(self.job);self.job=None
    def toggle(self):
        if self.playing:self.pause()
        elif self.cap:self.playing=True;self.tick()
    def cleanup(self,event):
        if event.widget is self:
            self.pause()
            if self.cap:self.cap.release();self.cap=None
