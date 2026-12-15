import unittest
import tempfile
import subprocess
import os
from pathlib import Path
from .timeline_model import Timeline
from .sequence_export import export_sequence
from .overlay_export import export_overlay
from .waveform import peaks
from .layers import Layer

class MediaTests(unittest.TestCase):
    def test_media_pipeline(self):
        ff=os.environ.get("VISION_FFMPEG","ffmpeg")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            source=p/"source.mp4"
            subprocess.run([ff,"-v","error","-f","lavfi","-i","testsrc2=size=160x120:rate=24","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","2","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(source)],check=True)
            values=peaks(ff,source,0,2,20)
            self.assertEqual(len(values),20)
            self.assertGreater(max(values),0)
            timeline=Timeline()
            timeline.add(str(source),0,12)
            timeline.add(str(source),24,36,12)
            config=dict(width=160,height=120,fps=24,bitrate=1,depth=8)
            for mode in ("lossless","compact"):
                target=p/(mode+".mp4")
                export_sequence(ff,timeline.clips,24,target,codec="h264",device="cpu",transition=.1,intermediate=mode,**config)
                self.assertGreater(target.stat().st_size,0)
                subprocess.run([ff,"-v","error","-xerror","-i",str(target),"-f","null","-"],check=True)
            target=p/"overlay.mp4"
            export_overlay(ff,source,source,target,image=False,overlay_width=64,codec="h264",device="cpu",**config)
            self.assertGreater(target.stat().st_size,0)
            subprocess.run([ff,"-v","error","-xerror","-i",str(target),"-f","null","-"],check=True)

            target=p/"animated_layers.mp4"
            layers=[Layer(str(source),0,.8,0,0,48,.8,False,60,20),Layer(str(source),.2,.9,80,40,32,1,False)]
            self.assertEqual(layers[0].position_at(.4),(30,10))
            export_sequence(ff,timeline.clips,24,target,codec="h264",device="cpu",layers=layers,**config)
            subprocess.run([ff,"-v","error","-xerror","-i",str(target),"-f","null","-"],check=True)
