"""Auto Clip v25: audio-energy heuristic, not kill recognition."""
import math
import subprocess
import tempfile
import wave
from array import array
from pathlib import Path
from statistics import median

def detect(ffmpeg, source, sensitivity=75, before=10, after=5, merge=True, remove_inactivity=True):
    if not 0<=sensitivity<=100 or before<0 or after<0:
        raise ValueError("Invalid Auto Clip settings")
    with tempfile.TemporaryDirectory() as tmp:
        audio=Path(tmp)/"analysis.wav"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-i",str(source),"-vn","-ac","1","-ar","8000","-c:a","pcm_s16le",str(audio)],check=True,capture_output=True)
        levels=[]
        with wave.open(str(audio),"rb") as stream:
            duration=stream.getnframes()/stream.getframerate()
            while True:
                raw=stream.readframes(2000)
                if not raw: break
                samples=array("h",raw)
                rms=math.sqrt(sum(x*x for x in samples)/len(samples))/32768
                levels.append(rms)
    if not levels: return []
    floor=median(levels)
    threshold=max(0.012,floor*(3.5-2.3*sensitivity/100))
    events=[]
    for i,level in enumerate(levels):
        if level>=threshold and (i==0 or levels[i-1]<threshold):
            t=i*.25
            events.append((max(0,t-before),min(duration,t+after)))
    if not remove_inactivity:
        return [(0,duration)] if duration else []
    if not merge: return events
    result=[]
    for start,end in events:
        if result and start<=result[-1][1]+1:
            result[-1]=(result[-1][0],max(end,result[-1][1]))
        elif end>start:
            result.append((start,end))
    return result
