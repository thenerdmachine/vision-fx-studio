"""Standalone Tk panel for v25 backend integration preview."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import subprocess
from pathlib import Path
from dataclasses import replace
from .auto_clip import detect
from .overlay_export import export_overlay
from tkinter import simpledialog
from .sequence_export import export_sequence
from .timeline_view import TimelineView
from .timeline_model import Timeline
from .preview_widget import Preview
from .render_engine import export_command
from .layers import Layer

def open_panel(parent=None, ffmpeg="ffmpeg"):
    win=tk.Toplevel(parent) if parent else tk.Tk()
    win.title("VISION FX 25 Ultimate — Auto Clipe / Render")
    win.geometry("1050x680")
    source=tk.StringVar(master=win)
    status=tk.StringVar(master=win,value="Selecione um vídeo")
    device=tk.StringVar(master=win,value="auto")
    codec=tk.StringVar(master=win,value="hevc")
    width=tk.StringVar(master=win,value="3840")
    height=tk.StringVar(master=win,value="2160")
    fps=tk.StringVar(master=win,value="120")
    bitrate=tk.StringVar(master=win,value="80")
    depth=tk.StringVar(master=win,value="10")
    player=None
    transition=tk.StringVar(master=win,value='0')
    intermediate=tk.StringVar(master=win,value='lossless')
    noise=tk.BooleanVar(master=win,value=False)
    stabilize=tk.BooleanVar(master=win,value=False)
    ranges=[]
    layers=[]
    busy=False
    def choose():
        p=filedialog.askopenfilename(parent=win)
        if p and not busy:
            timeline.model=Timeline()
            timeline.selected=None
            timeline.range=None
            timeline.draw()
            source.set(p)
            try:
                embedded.load(p)
                total=round(embedded.cap.get(7)/embedded.fps*timeline.fps)
                if total>0: timeline.model.add(p,0,total)
                timeline.draw()
            except ValueError as exc:
                messagebox.showerror('Preview',str(exc),parent=win)
            ranges.clear()
            layers.clear()
            embedded.layer_cache.clear()
            embedded.set_effect(embedded.effect)
            layer_status.set('Camadas: 0')
            refresh()
    def preview():
        nonlocal player
        p=source.get()
        if not p:return
        if player and player.poll() is None:player.terminate()
        clip=next((c for c in timeline.model.clips if c.uid==timeline.selected),None)
        args=["ffplay","-autoexit","-window_title","VISION FX Preview"]
        if clip:args+=["-ss",str(clip.start/timeline.fps),"-t",str(clip.duration/timeline.fps)]
        try:
            player=subprocess.Popen(args+[p])
        except OSError as exc:
            messagebox.showerror("Preview",str(exc),parent=win)
    def add_layer():
        if busy or not source.get():return
        path=filedialog.askopenfilename(parent=win,filetypes=[("Imagens e vídeos","*.png *.jpg *.jpeg *.mp4 *.mov *.webm")])
        if not path:return
        values=[]
        duration=sum(c.duration for c in timeline.model.clips)/timeline.fps
        for label,default in [("Início (s)",0),("Fim (s)",duration),("X (pixels)",20),("Y (pixels)",20),("Largura (pixels)",320),("Opacidade (0 a 1)",1)]:
            value=simpledialog.askfloat("Nova camada",label,initialvalue=default,parent=win)
            if value is None:return
            values.append(value)
        a,b,x,y,w,o=values
        try:
            layer=Layer(path,a,b,int(x),int(y),int(w),o,Path(path).suffix.lower() in (".png",".jpg",".jpeg"))
            layer.validate()
        except ValueError as exc:
            messagebox.showerror("Camada",str(exc),parent=win);return
        layers.append(layer)
        layer_status.set(f"Camadas: {len(layers)}")
        embedded.set_effect(embedded.effect)
    def animate_layer():
        if busy or not layers:return
        layer=layers[-1]
        x=simpledialog.askinteger("Animação","Posição X final",initialvalue=layer.x,parent=win)
        if x is None:return
        y=simpledialog.askinteger("Animação","Posição Y final",initialvalue=layer.y,parent=win)
        if y is None:return
        layers[-1]=replace(layer,end_x=x,end_y=y)
        embedded.set_effect(embedded.effect)
    def remove_layer():
        if layers:layers.pop()
        layer_status.set(f"Camadas: {len(layers)}")
    def overlay_dialog():
        if busy or not source.get():return
        path=filedialog.askopenfilename(parent=win,filetypes=[("Imagens e vídeos","*.png *.jpg *.jpeg *.mp4 *.mov *.webm")])
        if not path:return
        x=simpledialog.askinteger("Camada","Posição X em pixels",initialvalue=20,parent=win)
        if x is None:return
        y=simpledialog.askinteger("Camada","Posição Y em pixels",initialvalue=20,parent=win)
        if y is None:return
        w=simpledialog.askinteger("Camada","Largura em pixels",initialvalue=320,minvalue=2,parent=win)
        if w is None:return
        opacity=simpledialog.askfloat("Camada","Opacidade (0 a 1)",initialvalue=1,minvalue=0,maxvalue=1,parent=win)
        if opacity is None:return
        target=filedialog.asksaveasfilename(parent=win,defaultextension=".mp4")
        if not target:return
        try:
            settings=dict(width=int(width.get()),height=int(height.get()),fps=float(fps.get()),bitrate=float(bitrate.get()),depth=int(depth.get()))
        except ValueError:
            messagebox.showerror("VISION FX","Configuração inválida",parent=win);return
        p,c,d=source.get(),codec.get(),device.get()
        run_task(lambda:export_overlay(ffmpeg,p,path,target,x=x,y=y,overlay_width=w,opacity=opacity,image=Path(path).suffix.lower() in (".png",".jpg",".jpeg"),codec=c,device=d,**settings),lambda e:status.set("Camada exportada com "+e))
    def close():
        embedded.pause()
        if player and player.poll() is None:player.terminate()
        win.destroy()
    win.protocol("WM_DELETE_WINDOW",close)
    def refresh():
        listing.delete(0,tk.END)
        for a,b in ranges:
            listing.insert(tk.END,f"{a:.3f}s — {b:.3f}s")
    def run_task(task,done):
        nonlocal busy
        if busy: return
        busy=True
        status.set("Processando...")
        def finish(value,error):
            nonlocal busy
            busy=False
            if error:
                status.set("Falha")
                messagebox.showerror("VISION FX",error,parent=win)
            else:
                done(value)
        def worker():
            try:
                value=task()
                win.after(0,lambda:finish(value,None))
            except Exception as exc:
                error=str(exc)
                win.after(0,lambda:finish(None,error))
        threading.Thread(target=worker,daemon=True).start()
    def analyze():
        p=source.get()
        if not p or busy: return
        def done(value):
            ranges[:]=value
            timeline.model=Timeline()
            position=0
            for a,b in value:
                first,last=round(a*timeline.fps),round(b*timeline.fps)
                if last>first:
                    timeline.model.add(p,first,last,position)
                    position+=last-first
            timeline.selected=None
            timeline.range=None
            timeline.draw()
            refresh()
            status.set(f"{len(value)} clipes encontrados")
        run_task(lambda:detect(ffmpeg,p),done)
    def remove():
        for i in reversed(listing.curselection()):
            del ranges[i]
        refresh()
    def export(all_clips=False):
        p=source.get()
        if not p: return
        clip=next((c for c in timeline.model.clips if c.uid==timeline.selected),None)
        if not clip and not all_clips:
            messagebox.showinfo("VISION FX","Selecione um clipe para exportar.",parent=win)
            return
        if not all_clips:
            p=clip.source
            a,b=clip.start/timeline.fps,clip.end/timeline.fps
        clips=list(timeline.model.clips)
        selected_layers=tuple(layers)
        target=filedialog.asksaveasfilename(parent=win,defaultextension=".mp4",filetypes=[("MP4","*.mp4"),("MKV","*.mkv"),("MOV","*.mov"),("WebM","*.webm")])
        if not target: return
        try:
            settings=dict(width=int(width.get()),height=int(height.get()),fps=float(fps.get()),bitrate=float(bitrate.get()),depth=int(depth.get()))
        except ValueError:
            messagebox.showerror("VISION FX","Configuração numérica inválida",parent=win)
            return
        c,d=codec.get(),device.get()
        try:
            fade=float(transition.get())
            if not 0<=fade<=5:raise ValueError()
        except ValueError:
            messagebox.showerror('VISION FX','Transição deve estar entre 0 e 5 segundos',parent=win)
            return
        mode=intermediate.get()
        use_noise=noise.get()
        use_stabilize=stabilize.get()
        effect=embedded.effect
        brightness,contrast,saturation=embedded.adjustments
        def task():
            if all_clips:
                filters=[]
                if use_noise:filters.append('hqdn3d')
                if use_stabilize:filters.append('deshake')
                if (brightness,contrast,saturation)!=(0,1,1):
                    filters.append(f"eq=brightness={brightness}:contrast={contrast}:saturation={saturation}")
                basic={"gray":"hue=s=0","contrast":"eq=contrast=1.25","bright":"eq=brightness=0.075"}
                if effect in basic:filters.append(basic[effect])
                return export_sequence(ffmpeg,clips,timeline.fps,target,codec=c,device=d,filters=filters,transition=fade,intermediate=mode,layers=selected_layers,**settings)
            cmd,encoder=export_command(ffmpeg,p,target,codec=c,device=d,**settings)
            if use_noise or use_stabilize:
                i=cmd.index("-vf")
                cmd[i+1]=",".join([*([ "hqdn3d"] if use_noise else []),*(["deshake"] if use_stabilize else []),cmd[i+1]])
            filters={"gray":"hue=s=0","contrast":"eq=contrast=1.25","bright":"eq=brightness=0.075"}
            if effect in filters:
                i=cmd.index("-vf")
                cmd[i+1]=filters[effect]+","+cmd[i+1]
            if (brightness,contrast,saturation)!=(0,1,1):
                i=cmd.index("-vf")
                cmd[i+1]=f"eq=brightness={brightness}:contrast={contrast}:saturation={saturation},"+cmd[i+1]
            i=cmd.index("-i")
            cmd[i:i]=["-ss",str(a)]
            cmd[-1:-1]=["-t",str(b-a)]
            subprocess.run(cmd,check=True,capture_output=True)
            return encoder
        run_task(task,lambda e:status.set("Exportado com "+e))
    top=ttk.Frame(win)
    top.pack(fill="both",expand=True)
    tools=ttk.Frame(top)
    tools.pack(side="left",fill="y",padx=8)
    embedded=Preview(top,ffmpeg=ffmpeg)
    embedded.layers=layers
    def output_size():
        try:return max(2,int(width.get())),max(2,int(height.get()))
        except ValueError:return 3840,2160
    embedded.output_size=output_size
    embedded.pack(side="right",fill="both",expand=True)
    ttk.Button(tools,text="Abrir vídeo",command=choose).pack(fill="x")
    ttk.Label(win,textvariable=source).pack(fill="x")
    ttk.Button(tools,text="Auto Clipe FPS",command=analyze).pack(fill="x")
    ttk.Button(tools,text="Exportar com logo / PiP",command=overlay_dialog).pack(fill="x")
    layer_status=tk.StringVar(master=win,value="Camadas: 0")
    ttk.Label(tools,textvariable=layer_status).pack(fill="x")
    ttk.Button(tools,text="Adicionar camada",command=add_layer).pack(fill="x")
    ttk.Button(tools,text="Animar última camada",command=animate_layer).pack(fill="x")
    ttk.Button(tools,text="Remover última camada",command=remove_layer).pack(fill="x")
    ttk.Label(tools,text="EFEITOS VISUAIS").pack(pady=(12,4))
    for label,effect in [("Original","original"),("Preto e branco","gray"),("Contraste","contrast"),("Brilho","bright")]:
        ttk.Button(tools,text=label,command=lambda e=effect:embedded.set_effect(e)).pack(fill="x")
    adjustments=[tk.DoubleVar(master=win,value=x) for x in (0,1,1)]
    def adjust(_=None):
        embedded.set_adjustments(*(v.get() for v in adjustments))
    for label,var,lo,hi in zip(("Brilho","Contraste","Saturação"),adjustments,(-.25,.5,0),(.25,2,2)):
        ttk.Label(tools,text=label).pack(anchor="w")
        ttk.Scale(tools,from_=lo,to=hi,variable=var,command=adjust).pack(fill="x")
    def preset(values):
        for v,x in zip(adjustments,values):v.set(x)
        adjust()
    ttk.Button(tools,text="FPS cinematográfico",command=lambda:preset((-.03,1.25,.8))).pack(fill="x")
    ttk.Button(tools,text="Resetar ajustes",command=lambda:preset((0,1,1))).pack(fill="x")
    ttk.Button(tools,text="Reproduzir com áudio (externo)",command=preview).pack(fill="x")
    listing=tk.Listbox(win,selectmode=tk.EXTENDED)
    listing.pack_forget()
    timeline=TimelineView(win,fps=120)
    timeline.ffmpeg=ffmpeg
    timeline.scale=.2
    timeline.pack(fill="both",expand=True)
    def seek_selection(event):
        if embedded.cap and timeline.selected:
            clip=next((c for c in timeline.model.clips if c.uid==timeline.selected),None)
            if clip:
                frame=clip.start+max(0,min(clip.duration-1,timeline.frame_at(event.x)-clip.position))
                embedded.pause()
                embedded.seek.set(max(0,frame/timeline.fps*embedded.fps))
                embedded.scrub()
    timeline.canvas.bind("<ButtonRelease-1>",seek_selection,add="+")
    def sync_playhead():
        if embedded.cap:
            frame=max(0,embedded.cap.get(1)-1)
            timeline.set_playhead(source.get(),round(frame/embedded.fps*timeline.fps))
        win.after(100,sync_playhead)
    sync_playhead()
    ttk.Label(win,text="Selecione e arraste na timeline; use Manter seleção para cortar.").pack(anchor="w")
    row=ttk.Frame(win);row.pack(fill="x")
    for label,var,values in [("GPU",device,["auto","amf","nvenc","cpu"]),("Codec",codec,["hevc","h264","av1","vp9"])]:
        ttk.Label(row,text=label).pack(side="left")
        ttk.Combobox(row,textvariable=var,values=values,state="readonly",width=9).pack(side="left")
    resolution_row=ttk.Frame(win)
    resolution_row.pack(fill="x",before=row)
    resolutions={"480p SD":(854,480),"720p HD":(1280,720),"1080p Full HD":(1920,1080),"1440p QHD / 2K":(2560,1440),"2K DCI":(2048,1080),"4K UHD":(3840,2160),"4K DCI":(4096,2160),"5K":(5120,2880),"8K UHD":(7680,4320),"Vertical 1080p":(1080,1920),"Personalizada":None}
    resolution=tk.StringVar(master=win,value="4K UHD")
    ttk.Label(resolution_row,text="Resolução de renderização").pack(side="left")
    picker=ttk.Combobox(resolution_row,textvariable=resolution,values=list(resolutions),state="readonly",width=23)
    picker.pack(side="left",padx=6)
    def select_resolution(event=None):
        size=resolutions[resolution.get()]
        if size:
            width.set(str(size[0]))
            height.set(str(size[1]))
    picker.bind("<<ComboboxSelected>>",select_resolution)
    def sync_resolution(*args):
        size=(width.get(),height.get())
        resolution.set(next((name for name,dims in resolutions.items() if dims and tuple(map(str,dims))==size),"Personalizada"))
    width.trace_add("write",sync_resolution)
    height.trace_add("write",sync_resolution)
    for label,var,values in [("FPS",fps,["24","25","30","50","60","90","120","144","165","240"]),("Bits",depth,["8","10"])]:
        ttk.Label(row,text=label).pack(side="left")
        ttk.Combobox(row,textvariable=var,values=values,width=5,state="readonly" if label=="Bits" else "normal").pack(side="left")
    for label,var in [("Largura",width),("Altura",height),("Mbps",bitrate)]:
        ttk.Label(row,text=label).pack(side="left")
        ttk.Entry(row,textvariable=var,width=5).pack(side="left")
    ttk.Button(win,text="Exportar clipe selecionado",command=export).pack(anchor="w")
    options=ttk.Frame(win)
    options.pack(fill="x")
    ttk.Checkbutton(options,text="Redução de ruído visual",variable=noise).pack(side="left")
    ttk.Checkbutton(options,text="Estabilizar",variable=stabilize).pack(side="left")
    ttk.Label(options,text="Fade (segundos)").pack(side="left")
    ttk.Entry(options,textvariable=transition,width=5).pack(side="left")
    ttk.Label(options,text="Intermediário").pack(side="left")
    ttk.Combobox(options,textvariable=intermediate,values=["lossless","compact"],state="readonly",width=12).pack(side="left")
    ttk.Button(win,text="Exportar timeline completa",command=lambda:export(True)).pack(anchor="w")
    ttk.Label(win,textvariable=status).pack(fill="x")
    return win

if __name__=="__main__":
    open_panel().mainloop()
