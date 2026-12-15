"""Single timed visual overlay over a base video; base audio preserved."""
from pathlib import Path
import subprocess
from .render_engine import export_command

def export_overlay(ffmpeg,source,overlay,target,*,start=0,end=None,x=20,y=20,overlay_width=320,opacity=1.0,image=True,codec="hevc",device="auto",**settings):
    if start<0 or (end is not None and end<=start) or overlay_width<2 or not 0<=opacity<=1:
        raise ValueError("Invalid overlay settings")
    if Path(overlay).resolve()==Path(target).resolve():
        raise ValueError("Overlay and output must differ")
    cmd,encoder=export_command(ffmpeg,source,target,codec=codec,device=device,**settings)
    j=cmd.index("-vf")
    base=cmd[j+1]
    del cmd[j:j+2]
    i=cmd.index("-i")+2
    cmd[i:i]=(["-loop","1"] if image else [])+["-i",str(overlay)]
    enabled=f"gte(t,{float(start)})" if end is None else f"between(t,{float(start)},{float(end)})"
    graph=f"[0:v]{base}[base];[1:v]scale={int(overlay_width)}:-2,format=rgba,colorchannelmixer=aa={float(opacity)},setpts=PTS-STARTPTS+{float(start)}/TB[ov];[base][ov]overlay={int(x)}:{int(y)}:shortest=0:eof_action=pass:repeatlast=0:enable='{enabled}'[out]"
    cmd[-1:-1]=["-filter_complex",graph,"-map","[out]","-map","0:a?"]
    if image:
        # A still image is infinite; end when the base video ends.
        cmd[cmd.index("-filter_complex")+1]=graph.replace("shortest=0","shortest=1")
    subprocess.run(cmd,check=True,capture_output=True)
    return encoder
