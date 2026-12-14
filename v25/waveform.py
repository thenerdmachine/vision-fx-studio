"""Extract normalized peak envelopes without loading entire audio into memory."""
import subprocess
from array import array

def peaks(ffmpeg,source,start=0,duration=None,bins=200):
    if bins<1 or start<0 or duration is None or duration<=0:
        raise ValueError("Positive duration and bins required")
    cmd=[ffmpeg,"-nostdin","-v","error","-ss",str(start),"-i",str(source),"-t",str(duration),"-vn","-ac","1","-ar","8000","-f","s16le","pipe:1"]
    result=[0.0]*bins
    index=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as p:
        while True:
            data=p.stdout.read(8192)
            if not data:break
            samples=array("h",data)
            for sample in samples:
                slot=min(bins-1,int(index*bins/(duration*8000)))
                result[slot]=max(result[slot],abs(sample)/32768)
                index+=1
        if p.wait()!=0:return []
    return result if index else []
