from pathlib import Path
p=Path("main.py")
s=p.read_text(encoding="utf-8-sig")
def change(a,b):
    global s
    if s.count(a)!=1: raise RuntimeError("Unexpected original source: "+a)
    s=s.replace(a,b)
change("VISION FX Studio 22.2 — Timeline FX","VISION FX Studio 22.3 Ultimate — Timeline FX")
change("['1280x720','1920x1080','2560x1440','3840x2160','1080x1920','7680x4320']); self.res.setCurrentIndex(1)","['854x480','1280x720','1920x1080','2048x1080','2560x1440','3840x2160','4096x2160','5120x2880','7680x4320','1080x1920']); self.res.setCurrentText('3840x2160'); self.res.setEditable(True)")
change("['24','30','60','120']); f.addRow('FPS',self.fps)","['24','25','30','50','60','90','120','144','165','240']); self.fps.setCurrentText('120'); f.addRow('FPS',self.fps)")
change("['libx264','libx265','h264_nvenc','hevc_nvenc','h264_amf','h264_qsv']","['libx264','libx265','h264_nvenc','hevc_nvenc','h264_amf','hevc_amf','av1_amf','av1_nvenc','libsvtav1','h264_qsv']")
change("self.crf=QSpinBox();","self.bitrate=QSpinBox(); self.bitrate.setRange(1,300); self.bitrate.setValue(80); f.addRow('Bitrate GPU (Mbps)',self.bitrate); self.crf=QSpinBox();")
change("w,h=self.res.currentText().split('x'); fps=self.fps.currentText();","try:\n            w,h=map(int,self.res.currentText().lower().split('x'))\n            if min(w,h)<2 or max(w,h)>8192 or w%2 or h%2:raise ValueError()\n        except ValueError:return self.error('Resolução inválida: use largura x altura, valores pares até 8192')\n        fps=self.fps.currentText();")
change("args+=['-crf',str(self.crf.value()),'-preset','medium'] if codec.startswith('lib') else ['-b:v','20M']","args+=(['-crf',str(self.crf.value()),'-preset','medium'] if codec in ('libx264','libx265') else ['-crf',str(self.crf.value()),'-preset','6'] if codec=='libsvtav1' else ['-b:v',str(self.bitrate.value())+'M'])")
change("media.toggled.connect(self.toggle_media)","media.toggled.connect(self.toggle_media); media.setChecked(True)")
compile(s,str(p),'exec')
p.write_text(s,encoding='utf-8')
