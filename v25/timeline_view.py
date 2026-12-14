"""Tk timeline widget backed by the non-destructive model."""
import tkinter as tk
from .timeline_model import Timeline

class TimelineView(tk.Frame):
    def __init__(self,parent,model=None,fps=30):
        super().__init__(parent)
        self.model=model or Timeline()
        self.fps=fps
        self.scale=4.0
        self.selected=None
        self.anchor=None
        self.range=None
        self.playhead=None
        self.thumbnails={}
        self.waveforms={}
        self.pending_waveforms=set()
        self.ffmpeg='ffmpeg'
        self.canvas=tk.Canvas(self,bg="#171b22",height=220,highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Button-1>",self.press)
        self.canvas.bind("<B1-Motion>",self.drag)
        self.canvas.bind("<ButtonRelease-1>",self.drag)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.canvas.bind("<Control-MouseWheel>",self.zoom)
        self.canvas.bind("<Delete>",lambda e:self.delete())
        bar=tk.Frame(self);bar.pack(fill="x")
        for label,action in [("Manter seleção",self.keep),("Excluir clipe",self.delete),("Desfazer",self.undo),("Refazer",self.redo)]:
            tk.Button(bar,text=label,command=action).pack(side="left")
        self.time=tk.Label(bar,text="00:00:00:00")
        self.time.pack(side="right")
    def frame_at(self,x):
        return max(0,round((x-80)/self.scale))
    def set_playhead(self,source,frame):
        clip=next((c for c in self.model.clips if c.source==source and c.start<=frame<c.end),None)
        self.playhead=clip.position+frame-clip.start if clip else None
        self.canvas.delete("playhead")
        self.draw_playhead()
    def draw_playhead(self):
        if self.playhead is not None:
            x=80+self.playhead*self.scale
            self.canvas.create_line(x,0,x,self.canvas.winfo_height(),fill="#ff6262",width=2,tags="playhead")
    def thumbnail(self,clip):
        key=(clip.source,clip.start)
        if key not in self.thumbnails:
            import cv2
            from PIL import Image,ImageTk
            cap=cv2.VideoCapture(clip.source)
            try:
                fps=cap.get(cv2.CAP_PROP_FPS) or 30
                cap.set(cv2.CAP_PROP_POS_FRAMES,round(clip.start/self.fps*fps))
                ok,frame=cap.read()
                if ok:
                    im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
                    im.thumbnail((56,30))
                    self.thumbnails[key]=ImageTk.PhotoImage(im)
                else:self.thumbnails[key]=None
            finally:cap.release()
        return self.thumbnails[key]
    def request_waveform(self,clip):
        key=(clip.source,clip.start,clip.end)
        if key in self.waveforms or key in self.pending_waveforms:return
        self.pending_waveforms.add(key)
        import threading
        from .waveform import peaks
        def finish(values):
            self.pending_waveforms.discard(key)
            self.waveforms[key]=values
            self.draw()
        def worker():
            try:values=peaks(self.ffmpeg,clip.source,clip.start/self.fps,clip.duration/self.fps)
            except Exception:values=[]
            try:self.after(0,lambda:finish(values))
            except (RuntimeError,tk.TclError):pass
        threading.Thread(target=worker,daemon=True).start()
    def draw(self):
        c=self.canvas
        c.delete("all")
        for clip in self.model.clips:
            x=80+clip.position*self.scale
            y=30+clip.track*42
            c.create_rectangle(x,y,x+clip.duration*self.scale,y+36,fill="#477e9f" if clip.uid!=self.selected else "#29956e",outline="#9ab4c4")
            if clip.duration*self.scale>=65:
                thumb=self.thumbnail(clip)
                if thumb:c.create_image(x+3,y+3,image=thumb,anchor="nw")
            key=(clip.source,clip.start,clip.end)
            self.request_waveform(clip)
            values=self.waveforms.get(key,[])
            if values:
                for i,v in enumerate(values):
                    px=x+i*clip.duration*self.scale/len(values)
                    if px>c.winfo_width():break
                    c.create_line(px,y+29-v*6,px,y+29+v*6,fill="#a8e6cf")
            c.create_text(x+(65 if clip.duration*self.scale>=100 else 5),y+18,text=clip.source.rsplit("/",1)[-1].rsplit(chr(92),1)[-1],anchor="w",fill="white")
        if self.range and self.selected:
            clip=next((x for x in self.model.clips if x.uid==self.selected),None)
            if clip:
                a,b=self.range;y=30+clip.track*42
                c.create_rectangle(80+a*self.scale,y,80+b*self.scale,y+36,outline="#ffce65",width=2)
        step=max(1,round(80/self.scale))
        for f in range(0,max(1,self.frame_at(c.winfo_width())),step):
            x=80+f*self.scale
            c.create_text(x,12,text=f"{f/self.fps:.1f}s",fill="#cbd3de")
        self.draw_playhead()
    def press(self,e):
        self.canvas.focus_set()
        f=self.frame_at(e.x);track=(e.y-30)//42
        clip=next((x for x in self.model.clips if x.track==track and x.position<=f<x.position+x.duration),None)
        self.selected=clip.uid if clip else None
        self.anchor=f if clip else None
        self.range=None
        self.draw()
    def drag(self,e):
        if self.anchor is None:return
        clip=next((x for x in self.model.clips if x.uid==self.selected),None)
        if not clip:return
        f=max(clip.position,min(clip.position+clip.duration,self.frame_at(e.x)))
        self.range=tuple(sorted((self.anchor,f)))
        sec,frame=divmod(f,self.fps);minute,sec=divmod(sec,60);hour,minute=divmod(minute,60)
        self.time.config(text=f"{hour:02d}:{minute:02d}:{sec:02d}:{frame:02d}")
        self.draw()
    def zoom(self,e):
        self.scale=max(.05,min(20,self.scale*(1.2 if e.delta>0 else 1/1.2)))
        self.draw()
    def keep(self):
        if self.selected and self.range and self.range[0]<self.range[1]:
            self.model.keep_range(self.selected,*self.range)
            self.range=None;self.draw()
    def delete(self):
        if self.selected:
            self.model.delete(self.selected)
            self.selected=None;self.range=None;self.draw()
    def undo(self):
        self.model.undo();self.selected=None;self.range=None;self.draw()
    def redo(self):
        self.model.redo();self.selected=None;self.range=None;self.draw()
