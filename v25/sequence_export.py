"""Export a single-track sequence, closing gaps; no overlay compositing."""
import subprocess
import tempfile
from pathlib import Path
from .render_engine import export_command
from .layers import composition

def export_sequence(ffmpeg, clips, timeline_fps, target, codec="hevc", device="auto", filters=(), transition=0, intermediate="lossless", layers=(), **settings):
    if transition<0 or intermediate not in ("lossless","compact"):
        raise ValueError("Invalid transition or intermediate mode")
    clips=sorted(clips,key=lambda c:c.position)
    if not clips or timeline_fps<=0:raise ValueError("Empty timeline or invalid FPS")
    if any(c.track!=0 for c in clips):raise ValueError("Only track zero is supported")
    target=Path(target).resolve()
    if target.exists() or any(Path(c.source).resolve()==target for c in clips):
        raise ValueError("Choose a new output file")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for i,c in enumerate(clips):
            duration=c.duration/timeline_fps
            if duration<=0:raise ValueError("Invalid clip duration")
            part=root/f"part{i:05d}.mkv"
            cmd=[ffmpeg,"-nostdin","-v","error","-ss",str(c.start/timeline_fps),"-i",str(c.source),"-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t",str(duration),"-map","0:v:0","-map","0:a:0?","-map","1:a:0","-vf",f"scale={settings.get('width',3840)}:{settings.get('height',2160)}:force_original_aspect_ratio=decrease,pad={settings.get('width',3840)}:{settings.get('height',2160)}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={settings.get('fps',120)}","-c:v","ffv1","-pix_fmt","yuv420p10le","-c:a","pcm_s16le","-ar","48000","-ac","2",str(part)]
            if transition:
                fade=min(transition,duration/2)
                j=cmd.index("-vf")+1
                cmd[j]+=f",fade=t=in:st=0:d={fade},fade=t=out:st={duration-fade}:d={fade}"
                cmd[-1:-1]=["-af",f"afade=t=in:st=0:d={fade},afade=t=out:st={duration-fade}:d={fade}"]
            if intermediate=="compact":
                j=cmd.index("-c:v")+1
                cmd[j:j+1]=["libx265","-preset","fast","-crf","18"]
            # Select exactly one audio stream, falling back to silence.
            cmd[cmd.index("-map",cmd.index("-map")+1):cmd.index("-vf")]=["-map","0:a:0"]
            cmd[-1:-1]=["-af","apad"] if not transition else []
            if transition:
                cmd[cmd.index("-af")+1]+=",apad"
            result=subprocess.run(cmd,capture_output=True)
            if result.returncode:
                error=result.stderr.decode(errors="replace")
                if "matches no streams" not in error or "0:a:0" not in error:
                    raise RuntimeError(error)
                part.unlink(missing_ok=True)
                cmd[cmd.index("0:a:0")]="1:a:0"
                subprocess.run(cmd,check=True,capture_output=True)
        manifest=root/"sequence.txt"
        manifest.write_text("".join(f"file part{i:05d}.mkv\n" for i in range(len(clips))),encoding="utf-8")
        cmd,encoder=export_command(ffmpeg,manifest,target,codec=codec,device=device,**settings)
        i=cmd.index("-i")
        cmd[i:i]=["-f","concat","-safe","1"]
        if filters:
            i=cmd.index("-vf")
            cmd[i+1]=",".join([*filters,cmd[i+1]])
        if layers:
            if any(Path(layer.source).resolve()==target for layer in layers):
                raise ValueError("Layer and output must differ")
            j=cmd.index("-vf")
            args,graph,label=composition(layers,cmd[j+1])
            del cmd[j:j+2]
            i=cmd.index("-i")+2
            cmd[i:i]=args
            cmd[-1:-1]=["-filter_complex",graph,"-map",label,"-map","0:a?","-t",str(sum(c.duration for c in clips)/timeline_fps)]
        subprocess.run(cmd,check=True,capture_output=True)
        return encoder
