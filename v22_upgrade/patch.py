from pathlib import Path
p=Path("main.py")
s=p.read_text(encoding="utf-8-sig")
def change(a,b):
    global s
    if s.count(a)!=1: raise RuntimeError("Unexpected original source: "+a)
    s=s.replace(a,b)
import re
s,n=re.subn(r"self[.]setWindowTitle[(]['\"]VISION FX Studio[^'\"]*['\"][)]", "self.setWindowTitle('VISION FX Studio 22.3 Ultimate')",s,count=1)
if n!=1: raise RuntimeError("Studio window title not found")
change("['1280x720','1920x1080','2560x1440','3840x2160','1080x1920','7680x4320']); self.res.setCurrentIndex(1)","['854x480','1280x720','1920x1080','2048x1080','2560x1440','3840x2160','4096x2160','5120x2880','7680x4320','1080x1920']); self.res.setCurrentText('3840x2160'); self.res.setEditable(True)")
change("['24','30','60','120']); f.addRow('FPS',self.fps)","['24','25','30','50','60','90','120','144','165','240']); self.fps.setCurrentText('120'); f.addRow('FPS',self.fps)")
change("['libx264','libx265','h264_nvenc','hevc_nvenc','h264_amf','h264_qsv']","['libx264','libx265','h264_nvenc','hevc_nvenc','h264_amf','hevc_amf','av1_amf','av1_nvenc','libsvtav1','h264_qsv']")
change("self.crf=QSpinBox();","self.bitrate=QSpinBox(); self.bitrate.setRange(1,300); self.bitrate.setValue(80); f.addRow('Bitrate GPU (Mbps)',self.bitrate); self.crf=QSpinBox();")
change("w,h=self.res.currentText().split('x'); fps=self.fps.currentText();","try:\n            w,h=map(int,self.res.currentText().lower().split('x'))\n            if min(w,h)<2 or max(w,h)>8192 or w%2 or h%2:raise ValueError()\n        except ValueError:return self.error('Resolução inválida: use largura x altura, valores pares até 8192')\n        fps=self.fps.currentText();")
change("args+=['-crf',str(self.crf.value()),'-preset','medium'] if codec.startswith('lib') else ['-b:v','20M']","args+=(['-crf',str(self.crf.value()),'-preset','medium'] if codec in ('libx264','libx265') else ['-crf',str(self.crf.value()),'-preset','6'] if codec=='libsvtav1' else ['-b:v',str(self.bitrate.value())+'M'])")
change("media.toggled.connect(self.toggle_media)","media.toggled.connect(self.toggle_media); QTimer.singleShot(0,lambda:media.setChecked(True))")
change("('Detectar cenas',self.detect),","('Auto Clipe FPS',self.auto_fps),('Detectar cenas',self.detect),")
change("    def auto(self):", """    def auto_fps(self):
        i=self.list.currentRow()
        if not 0<=i<len(self.clips):return self.error('Selecione um clipe')
        if self.neural_worker and self.neural_worker.isRunning():return self.error('Aguarde o processamento atual')
        if getattr(self,'fps_worker',None) and self.fps_worker.isRunning():return self.error('Aguarde a análise')
        c=dict(self.clips[i])
        if not c['audio']:return self.error('O clipe precisa de áudio')
        if QMessageBox.question(self,'Auto Clipe FPS','Detectar picos de áudio e manter 10 segundos antes e 5 depois?')!=QMessageBox.StandardButton.Yes:return
        class Worker(QThread):
            result=Signal(object)
            def run(worker):
                try:
                    from auto_clip22 import detect
                    worker.result.emit(detect(shutil.which('ffmpeg') or 'ffmpeg',c['path']))
                except Exception as e:worker.result.emit(str(e))
        def done(value):
            if isinstance(value,str):return self.error(value)
            if i>=len(self.clips) or self.clips[i]!=c:return self.error('Clipe alterado durante análise; tente novamente')
            cuts=[dict(c,start=max(a,c['start']),end=min(b,c['end'])) for a,b in value if min(b,c['end'])>max(a,c['start'])]
            if not cuts:return self.error('Nenhum destaque encontrado')
            if QMessageBox.question(self,'Auto Clipe FPS',f'{len(cuts)} destaques encontrados. Aplicar cortes?')==QMessageBox.StandardButton.Yes:
                self.clips[i:i+1]=cuts; self.refresh(i)
        self.fps_worker=Worker(self); self.fps_worker.result.connect(done); self.fps_worker.start()
    def auto(self):""")
change("if self.proc or (self.worker and self.worker.isRunning()) or (self.neural_worker and self.neural_worker.isRunning()):","if self.proc or (getattr(self,'fps_worker',None) and self.fps_worker.isRunning()) or (self.worker and self.worker.isRunning()) or (self.neural_worker and self.neural_worker.isRunning()):")
# Static import for PyInstaller discovery.
s="import auto_clip22\n"+s
Path("auto_clip22.py").write_bytes(Path("v25/auto_clip.py").read_bytes())
change("self.codec.addItems(['libx264','libx265','h264_nvenc','hevc_nvenc','h264_amf','hevc_amf','av1_amf','av1_nvenc','libsvtav1','h264_qsv'])","self.codec.addItems(['Auto HEVC','libx264','libx265','h264_nvenc','hevc_nvenc','h264_amf','hevc_amf','av1_amf','av1_nvenc','libsvtav1','h264_qsv'])")
change("codec=self.codec.currentText()","""codec=self.codec.currentText()
        if codec=='Auto HEVC':
            codec='libx265'
            for candidate in ('hevc_amf','hevc_nvenc','hevc_qsv'):
                try:
                    test=subprocess.run([shutil.which('ffmpeg') or 'ffmpeg','-v','error','-f','lavfi','-i','color=s=128x128:r=30','-frames:v','2','-c:v',candidate,'-f','null','-'],capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if test.returncode==0:
                        codec=candidate; break
                except (OSError,subprocess.TimeoutExpired):pass
            self.log.appendPlainText('Encoder selecionado: '+codec)""")
change("self.bitrate=QSpinBox();","self.depth=QComboBox(); self.depth.addItems(['8','10']); self.depth.setCurrentText('10'); f.addRow('Profundidade (bits)',self.depth); self.bitrate=QSpinBox();")
change("args+=['-filter_complex_threads','1','-filter_complex',';'.join(filters),'-map',video_map,'-map','[a]','-c:v',codec]","""if self.depth.currentText()=='10':
            if codec not in ('libx265','hevc_amf','hevc_nvenc','hevc_qsv','av1_amf','av1_nvenc','libsvtav1'):return self.error('Selecione HEVC ou AV1 para exportar em 10 bits')
            filters.append(video_map+'format=yuv420p10le[depthout]')
            video_map='[depthout]'
        args+=['-filter_complex_threads','1','-filter_complex',';'.join(filters),'-map',video_map,'-map','[a]','-c:v',codec]
        if self.depth.currentText()=='10':
            args+=['-pix_fmt','p010le' if codec.endswith(('_amf','_nvenc','_qsv')) else 'yuv420p10le']
            if codec.startswith('hevc_'):args+=['-profile:v','main10']""")
# Keep existing UI tests and legacy projects compatible: 8-bit remains default until hardware-specific tests pass.
s=s.replace("self.depth.setCurrentText('10')","self.depth.setCurrentText('8')")
change("('Aplicar corte',self.trim),('Dividir [S]',self.split_clip)","('Aplicar corte',self.trim),('Excluir intervalo',self.delete_range),('Dividir [S]',self.split_clip)")
change("    def trim(self):","""    def delete_range(self):
        i=self.list.currentRow()
        if not 0<=i<len(self.clips):return
        c=self.clips[i]; a=self.start.value(); b=self.end.value()
        if not c['start']<=a<b<=c['end']:return self.error('Marque um intervalo dentro do clipe')
        if QMessageBox.question(self,'Excluir intervalo','Remover o trecho marcado e fechar o espaço?')!=QMessageBox.StandardButton.Yes:return
        pieces=[]
        if a-c['start']>.001:pieces.append(dict(c,end=a))
        if c['end']-b>.001:pieces.append(dict(c,start=b))
        self.clips[i:i+1]=pieces; self.refresh(i)
    def trim(self):""")
change("('Ctrl+Y',self.redo)","('Ctrl+Y',self.redo),('Delete',self.delete_range)")
change("self.resize(1200,780)","self.resize(1500,900)")
change("split.setSizes([210,140,700,230])","split.setSizes([240,170,850,240])")
change("f.addRow('Qualidade (CRF CPU)',self.crf)","f.addRow('Qualidade (CRF CPU)',self.crf); self.brightness=QDoubleSpinBox(); self.brightness.setRange(-.5,.5); self.brightness.setSingleStep(.05); f.addRow('Brilho',self.brightness); self.contrast=QDoubleSpinBox(); self.contrast.setRange(.5,2); self.contrast.setValue(1); self.contrast.setSingleStep(.05); f.addRow('Contraste',self.contrast); self.saturation=QDoubleSpinBox(); self.saturation.setRange(0,3); self.saturation.setValue(1); self.saturation.setSingleStep(.05); f.addRow('Saturação',self.saturation)")
change("if self.sharp.isChecked():vf.append('unsharp=5:5:0.5')","if self.sharp.isChecked():vf.append('unsharp=5:5:0.5')\n            vf.append(f'eq=brightness={self.brightness.value()}:contrast={self.contrast.value()}:saturation={self.saturation.value()}')")
change("if self.sharp.isChecked():v+=',unsharp=5:5:0.5'","if self.sharp.isChecked():v+=',unsharp=5:5:0.5'\n            v+=f',eq=brightness={self.brightness.value()}:contrast={self.contrast.value()}:saturation={self.saturation.value()}'")
change("'crf':self.crf.value(),","'crf':self.crf.value(),'brightness':self.brightness.value(),'contrast':self.contrast.value(),'saturation':self.saturation.value(),'depth':self.depth.currentText(),'bitrate':self.bitrate.value(),")
change("self.crf.setValue(d.get('crf',18));","self.crf.setValue(d.get('crf',18)); self.brightness.setValue(d.get('brightness',0)); self.contrast.setValue(d.get('contrast',1)); self.saturation.setValue(d.get('saturation',1)); self.depth.setCurrentText(d.get('depth','8')); self.bitrate.setValue(d.get('bitrate',80));")
change("panel=QWidget(); f=QFormLayout(panel); split.addWidget(panel);","panel=QWidget(); f=QFormLayout(panel); inspector=QScrollArea(); inspector.setWidgetResizable(True); inspector.setWidget(panel); inspector.setMinimumWidth(240); split.addWidget(inspector);")
change("self.log.setMaximumHeight(80)","self.log.setMaximumHeight(100)")
change("self.setStyleSheet('QWidget{background:#171922","self.setStyleSheet('QSplitter::handle{background:#414556} QScrollBar:vertical{background:#171922;width:12px} QScrollBar::handle:vertical{background:#6452a0;min-height:25px;border-radius:5px} QSlider::groove:horizontal{height:5px;background:#414556} QSlider::handle:horizontal{background:#a99aff;width:14px;margin:-5px 0;border-radius:7px} QWidget{background:#171922")
change("f.addRow('Brilho',self.brightness);","f.addRow(QLabel('COLOR GRADING FX')); f.addRow('Brilho',self.brightness);")
change("f.addRow('Saturação',self.saturation)","f.addRow('Saturação',self.saturation); reset_color=QPushButton('Restaurar cores'); reset_color.clicked.connect(lambda:(self.brightness.setValue(0),self.contrast.setValue(1),self.saturation.setValue(1))); f.addRow(reset_color); preview_color=QPushButton('Visualizar ajustes'); preview_color.clicked.connect(self.preview); f.addRow(preview_color)")
change("f.addRow('Posição',position)","f.addRow('Posição',position); animation=QComboBox(); animation.addItems(['Sem movimento','Esquerda para direita','Direita para esquerda','Baixo para cima','Cima para baixo']); animation.setCurrentText(current.get('animation','Sem movimento')); f.addRow('Animação linear',animation); animation.addItem('Posição personalizada'); animation.setCurrentText(current.get('animation','Sem movimento')); easing=QComboBox(); easing.addItems(['Linear','Suave']); easing.setCurrentText(current.get('easing','Linear')); f.addRow('Interpolação',easing); keyframes={}; [keyframes.update({k:QDoubleSpinBox()}) for k in ('x0','y0','x1','y1')]; [(w.setRange(0,100),w.setValue(current.get(k,100 if k=='x1' else 50 if k.startswith('y') else 0)),f.addRow(k+' (%)',w)) for k,w in keyframes.items()]; rotation=QDoubleSpinBox(); rotation.setRange(-360,360); rotation.setValue(current.get('rotation',0)); f.addRow('Rotação inicial (graus)',rotation); rotation_end=QDoubleSpinBox(); rotation_end.setRange(-360,360); rotation_end.setValue(current.get('rotation_end',current.get('rotation',0))); f.addRow('Rotação final (graus)',rotation_end); zoom_end=QDoubleSpinBox(); zoom_end.setRange(.25,2); zoom_end.setSingleStep(.05); zoom_end.setValue(current.get('zoom_end',1)); f.addRow('Zoom final (multiplicador)',zoom_end); alpha_start=QDoubleSpinBox(); alpha_start.setRange(0,1); alpha_start.setSingleStep(.05); alpha_start.setValue(current.get('alpha_start',1)); f.addRow('Transparência inicial (fator de opacidade)',alpha_start); alpha_end=QDoubleSpinBox(); alpha_end.setRange(0,1); alpha_end.setSingleStep(.05); alpha_end.setValue(current.get('alpha_end',1)); f.addRow('Opacidade final (fator)',alpha_end)")
change("cfg.update(path=path.text(),position=position.currentText())","cfg.update(path=path.text(),position=position.currentText(),animation=animation.currentText(),easing=easing.currentText(),rotation=rotation.value(),rotation_end=rotation_end.value(),zoom_end=zoom_end.value(),alpha_start=alpha_start.value(),alpha_end=alpha_end.value(),**{k:w.value() for k,w in keyframes.items()})")
change("try:filters.extend(layer_graph(len(self.clips)+int(bool(self.music))+n,int(w),int(h),o,total,video_map,n))","""try:
                graph=layer_graph(len(self.clips)+int(bool(self.music))+n,int(w),int(h),o,total,video_map,n)
                animation=o.get('animation','Sem movimento')
                if animation!='Sem movimento':
                    start=float(o['start']); span=max(.001,min(total,float(o['end']))-start)
                    progress=f'clip((t-{start})/{span},0,1)'
                    if o.get('easing')=='Suave':progress=f'({progress})*({progress})*(3-2*({progress}))'
                    x,y='(W-w)/2','(H-h)/2'
                    if animation=='Posição personalizada':
                        x0,y0,x1,y1=(max(0,min(100,float(o.get(k,0))))/100 for k in ('x0','y0','x1','y1'))
                        x=f'(W-w)*({x0}+({x1-x0})*({progress}))'; y=f'(H-h)*({y0}+({y1-y0})*({progress}))'
                    if animation=='Esquerda para direita':x=f'(W-w)*{progress}'
                    elif animation=='Direita para esquerda':x=f'(W-w)*(1-{progress})'
                    elif animation=='Baixo para cima':y=f'(H-h)*(1-{progress})'
                    elif animation=='Cima para baixo':y=f'(H-h)*{progress}'
                    for gi,g in enumerate(graph):
                        if 'overlay=' in g:
                            prefix,opts=g.split('overlay=',1)
                            import re
                            opts,count=re.subn(r"^x=[^:]+:y=[^:]+:",f"x='{x}':y='{y}':",opts,count=1)
                            if not count:raise ValueError('Formato de composição incompatível com animação')
                            graph[gi]=prefix+'overlay='+opts
                angle=max(-360,min(360,float(o.get('rotation',0))))
                end_angle=max(-360,min(360,float(o.get('rotation_end',angle))))
                if angle or end_angle:
                    span=max(.001,min(total,float(o['end']))-float(o['start']))
                    rotation_start=float(o['start'])
                    p_rot=f'clip((t-{rotation_start})/{span},0,1)'
                    if o.get('easing')=='Suave':p_rot=f'({p_rot})*({p_rot})*(3-2*({p_rot}))'
                    rotation_expr=f'({angle}+({end_angle-angle})*({p_rot}))*PI/180'
                    for gi,g in enumerate(graph):
                        if 'overlay=' in g:
                            import re
                            prefix,opts=g.split('overlay=',1)
                            boundary=prefix.find(']')+1
                            if boundary<=0 or not prefix[boundary:].startswith('['):raise ValueError('Composição incompatível com rotação')
                            label=f'[rotated{n}]'
                            graph[gi]=prefix[:boundary]+label+'overlay='+opts
                            graph.insert(gi,prefix[boundary:]+f"rotate='{rotation_expr}':ow=ceil(hypot(iw,ih)/2)*2:oh=ceil(hypot(iw,ih)/2)*2:c=none"+label)
                            break
                zoom_end=max(.25,min(2,float(o.get('zoom_end',1))))
                if zoom_end!=1:
                    zoom_start=float(o['start'])
                    zoom_span=max(.001,min(total,float(o['end']))-zoom_start)
                    zp=f'clip((t-{zoom_start})/{zoom_span},0,1)'
                    if o.get('easing')=='Suave':zp=f'({zp})*({zp})*(3-2*({zp}))'
                    factor=f'(1+({zoom_end-1})*({zp}))'
                    for gi,g in enumerate(graph):
                        if 'overlay=' in g:
                            prefix,opts=g.split('overlay=',1)
                            boundary=prefix.find(']')+1
                            if boundary<=0 or not prefix[boundary:].startswith('['):raise ValueError('Composição incompatível com zoom')
                            label=f'[zoomed{n}]'
                            graph[gi]=prefix[:boundary]+label+'overlay='+opts
                            graph.insert(gi,prefix[boundary:]+f"scale=w='max(2,trunc(iw*{factor}/2)*2)':h='max(2,trunc(ih*{factor}/2)*2)':eval=frame"+label)
                            break
                a0=max(0,min(1,float(o.get('alpha_start',1))))
                a1=max(0,min(1,float(o.get('alpha_end',1))))
                if a0!=1 or a1!=1:
                    alpha_time=float(o['start'])
                    alpha_span=max(.001,min(total,float(o['end']))-alpha_time)
                    ap=f'clip((T-{alpha_time})/{alpha_span},0,1)'
                    if o.get('easing')=='Suave':ap=f'({ap})*({ap})*(3-2*({ap}))'
                    for gi,g in enumerate(graph):
                        if 'overlay=' in g:
                            prefix,opts=g.split('overlay=',1)
                            boundary=prefix.find(']')+1
                            if boundary<=0 or not prefix[boundary:].startswith('['):raise ValueError('Composição incompatível com opacidade')
                            label=f'[alpha{n}]'
                            graph[gi]=prefix[:boundary]+label+'overlay='+opts
                            graph.insert(gi,prefix[boundary:]+f"format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*({a0}+({a1-a0})*({ap}))'"+label)
                            break
                filters.extend(graph)""")
change("preview_color.clicked.connect(self.preview); f.addRow(preview_color)","preview_color.clicked.connect(self.preview); f.addRow(preview_color); self.preview_length=QComboBox(); self.preview_length.addItems(['3','5','10','15','30']); self.preview_length.setCurrentText('10'); f.addRow('Duração da prévia (s)',self.preview_length)")
change("str(min(3,c['end']-c['start']))","str(min(int(self.preview_length.currentText()),c['end']-c['start']))")
change("'scale=640:-2',cadence(c,30)","'scale=960:-2',cadence(c,30)")

change("    def timeline_seek(self,i,t):","""    def preview_key(self,c):
        return repr((c,self.color.isChecked(),self.sharp.isChecked(),self.brightness.value(),self.contrast.value(),self.saturation.value()))
    def proxy_info(self):
        info=getattr(self,'active_proxy',None)
        return info if info and self.player.source().toLocalFile()==info[0] else None
    def timeline_seek(self,i,t):""")
change("""        if self.player.source().toLocalFile()!=c['path']:
            self.player.setSource(QUrl.fromLocalFile(c['path']))
        self.player.pause(); self.player.setPosition(round(t*1000))""","""        cache=getattr(self,'fx_cache',{})
        key=self.preview_key(c)
        if key in cache and Path(cache[key]).is_file():
            path=cache[key]; self.active_proxy=(path,c['start'],speed(c))
            if self.player.source().toLocalFile()!=path:self.player.setSource(QUrl.fromLocalFile(path))
            self.player.setPlaybackRate(1); self.player.pause()
            self.player.setPosition(max(0,round((t-c['start'])*1000/speed(c))))
            return
        if getattr(self,'pending_proxy',None)==key and self.proc:
            self.proxy_seek=t
            return
        if self.player.source().toLocalFile()!=c['path']:
            self.player.setSource(QUrl.fromLocalFile(c['path']))
        self.player.setPlaybackRate(speed(c)); self.player.pause(); self.player.setPosition(round(t*1000))
        if getattr(self,'fx_cache',{}) and not self.proc:
            self.proxy_seek=t; self.preview()""")
change("c=self.clips[i]; self.player.stop(); self.player.setSource(QUrl())","c=self.clips[i]; self.pending_proxy=self.preview_key(c); self.proxy_origin=(c['start'],speed(c)); self.player.stop(); self.player.setSource(QUrl())")
change("str(min(int(self.preview_length.currentText()),c['end']-c['start']))","str(c['end']-c['start'])")
change("self.player.setSource(QUrl.fromLocalFile(self.preview_output)); self.player.setPlaybackRate(1); self.player.play()","""if not hasattr(self,'fx_cache'):self.fx_cache={}
            self.fx_cache[self.pending_proxy]=self.preview_output
            i=self.list.currentRow()
            if 0<=i<len(self.clips) and self.preview_key(self.clips[i])==self.pending_proxy:
                self.active_proxy=(self.preview_output,*self.proxy_origin)
                self.player.setSource(QUrl.fromLocalFile(self.preview_output)); self.player.setPlaybackRate(1)
                t=getattr(self,'proxy_seek',None)
                if t is None:self.player.play()
                else:
                    self.player.pause(); self.player.setPosition(max(0,round((t-self.proxy_origin[0])*1000/self.proxy_origin[1])))
            self.proxy_seek=None; self.pending_proxy=None""")
change("if 0<=i<len(self.clips) and self.player.source().toLocalFile()==self.clips[i]['path']:\n                self.timeline_view.set_cursor(i,ms/1000)","""if 0<=i<len(self.clips):
                info=self.proxy_info()
                if info:self.timeline_view.set_cursor(i,info[1]+ms/1000*info[2])
                elif self.player.source().toLocalFile()==self.clips[i]['path']:self.timeline_view.set_cursor(i,ms/1000)""")
change("if self.player.source().toLocalFile()!=self.clips[i]['path']:return self.error('Selecione o vídeo original para marcar o corte.')\n        t=self.player.position()/1000","""info=self.proxy_info()
        if not info and self.player.source().toLocalFile()!=self.clips[i]['path']:return self.error('Selecione o vídeo para marcar o corte.')
        t=self.player.position()/1000
        if info:t=info[1]+t*info[2]""")
change("f.addRow('Duração da prévia (s)',self.preview_length)","self.preview_length.hide(); f.addRow(QLabel('Prévia FX: clipe completo'))")
change("'-an','-c:v','libx264','-pix_fmt','yuv420p',out","'-map','0:v:0','-map','0:a:0?','-af',tempo(c),'-c:a','aac','-b:a','128k','-c:v','libx264','-pix_fmt','yuv420p',out")
change("self.resize(1500,900)","self.resize(1600,950)")
change("font-size:24px;font-weight:bold;color:#a99aff","font-size:21px;font-weight:700;color:#e8edf7;letter-spacing:1px")
change("font-size:20px;font-weight:bold;color:#c4b5fd","font-family:Consolas;font-size:20px;font-weight:600;color:#62d6ce")
change("self.video=QVideoWidget(); c.addWidget(self.video,1)","self.video=QVideoWidget(); self.video.setStyleSheet('background:#080b10'); c.setContentsMargins(6,6,6,6); c.addWidget(self.video,1)")
change("workspace.setSizes([480,260])","workspace.setSizes([570,330]); workspace.setStretchFactor(0,3); workspace.setStretchFactor(1,2)")
change("QWidget{background:#171922;color:#e7e8ef;font-size:13px} QPushButton{background:#34304c;padding:9px;border-radius:5px} QPushButton:hover{background:#514779} QLineEdit,QSpinBox,QDoubleSpinBox,QComboBox,QListWidget,QPlainTextEdit{background:#242735;border:1px solid #414556;padding:5px} QListWidget::item:selected{background:#6452a0}","QWidget{background:#141922;color:#e8edf7;font-family:Segoe UI;font-size:13px} QPushButton{background:#263243;border:1px solid #35445a;padding:8px 12px;border-radius:6px} QPushButton:hover{background:#354963;border-color:#62d6ce} QPushButton:pressed{background:#17665f} QPushButton:disabled{color:#657183;background:#202733} QLineEdit,QSpinBox,QDoubleSpinBox,QComboBox,QListWidget,QPlainTextEdit{background:#10151e;border:1px solid #303d50;border-radius:5px;padding:6px} QListWidget::item{padding:8px;border-bottom:1px solid #263243} QListWidget::item:selected{background:#214c58;color:#eaffff} QToolTip{background:#263243;color:white;border:1px solid #62d6ce} QGroupBox{border:1px solid #303d50;border-radius:6px;margin-top:12px} QGroupBox::title{subcontrol-origin:margin;left:10px}")
change("self.preview_length.hide(); f.addRow(QLabel('Prévia FX: clipe completo'))","self.preview_length.hide(); self.proxy_quality=QComboBox(); self.proxy_quality.addItems(['Rápida (480p)','Equilibrada (720p)','Detalhada (1080p)']); self.proxy_quality.setCurrentIndex(1); f.addRow('Qualidade da prévia FX',self.proxy_quality)")
change("'scale=960:-2',cadence(c,30)","f'scale=-2:{[480,720,1080][self.proxy_quality.currentIndex()]}',cadence(c,30)")
change("self.saturation.value()))","self.saturation.value(),self.proxy_quality.currentIndex()))")
change("'-c:v','libx264','-pix_fmt','yuv420p',out","'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',out")
change("f.addRow('Qualidade da prévia FX',self.proxy_quality)","f.addRow('Qualidade da prévia FX',self.proxy_quality); self.proxy_gpu=QCheckBox('Acelerar codificação da prévia (GPU)'); self.proxy_gpu.setChecked(True); f.addRow(self.proxy_gpu)")
change("    def preview(self):","""    def proxy_encoder(self):
        if not self.proxy_gpu.isChecked():return ['-c:v','libx264','-preset','ultrafast','-crf','23']
        if not hasattr(self,'proxy_encoder_cache'):
            self.proxy_encoder_cache=['-c:v','libx264','-preset','ultrafast','-crf','23']
            for candidate in ('h264_amf','h264_nvenc','h264_qsv'):
                try:
                    result=subprocess.run([shutil.which('ffmpeg') or 'ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i','color=size=1280x720:rate=30','-frames:v','3','-pix_fmt','yuv420p','-c:v',candidate,'-f','null','-'],capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if result.returncode==0:
                        self.proxy_encoder_cache=['-c:v',candidate,'-b:v','8M']
                        break
                except (OSError,subprocess.TimeoutExpired):pass
        return self.proxy_encoder_cache
    def preview(self):""")
change("'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',out","*self.proxy_encoder(),'-pix_fmt','yuv420p',out")
change("    def proxy_info(self):","""    def prune_fx_cache(self):
        cache=getattr(self,'fx_cache',{})
        protected={self.player.source().toLocalFile(),getattr(self,'preview_output','')}
        def size(path):
            try:return Path(path).stat().st_size
            except OSError:return 0
        total=sum(size(path) for path in cache.values())
        for key,path in list(cache.items()):
            if len(cache)<=8 and total<=2*1024**3:break
            if path in protected:continue
            n=size(path)
            try:Path(path).unlink(missing_ok=True)
            except OSError:continue
            del cache[key]; total-=n
    def proxy_info(self):""")
change("path=cache[key]; self.active_proxy=(path,c['start'],speed(c))","path=cache.pop(key); cache[key]=path; self.active_proxy=(path,c['start'],speed(c))")
change("self.proxy_seek=None; self.pending_proxy=None","self.proxy_seek=None; self.pending_proxy=None; self.prune_fx_cache()")
change("f.addRow(self.proxy_gpu)","f.addRow(self.proxy_gpu); self.proxy_fps=QComboBox(); self.proxy_fps.addItems(['30','60','120']); self.proxy_fps.setCurrentText('30'); f.addRow('FPS da prévia FX',self.proxy_fps)")
change("self.proxy_quality.currentIndex()))","self.proxy_quality.currentIndex(),self.proxy_fps.currentText()))")
change("cadence(c,30),visual(c),cinema_filters(c,30)","cadence(c,int(self.proxy_fps.currentText())),visual(c),cinema_filters(c,int(self.proxy_fps.currentText()))")
change("self.proxy_encoder_cache=['-c:v',candidate,'-b:v','8M']","self.proxy_encoder_cache=['-c:v',candidate]")
change("return self.proxy_encoder_cache","return self.proxy_encoder_cache+(['-b:v',str([4,8,14][self.proxy_quality.currentIndex()]*max(1,int(self.proxy_fps.currentText())//30))+'M'] if len(self.proxy_encoder_cache)==2 else [])")
compile(s,str(p),'exec')
p.write_text(s,encoding='utf-8')

# Avoid rebuilding the graphics scene for identical timeline state.
vp=Path('visual6.py')
vs=vp.read_text(encoding='utf-8-sig')
old="        self.mark=None; self.cursor=None; self.clips=clips;"
new="""        signature=repr((clips,music,cross,selected,self.scale_seconds,self.show_media))
        if getattr(self,'scene_signature',None)==signature:
            self.clips=clips
            return
        self.scene_signature=signature
        self.mark=None; self.cursor=None; self.clips=clips;"""
assert vs.count(old)==1
vs=vs.replace(old,new)
import re
vs=re.sub(r"(?m)^( +)for j,peak in enumerate\(peaks\):",lambda m:m[1]+"peaks=peaks[::max(1,len(peaks)//max(1,min(180,int(w/3))))]\n"+m[0],vs)
vs=vs.replace("#6652a0","#2b6570").replace("#326b70","#285448").replace("#ffce65","#ff746c").replace("#242735","#10151e")
# Load media data off the GUI thread; only create pixmaps on the GUI thread.
vs=vs.replace("from PySide6.QtCore import Signal,Qt","from PySide6.QtCore import Signal,Qt,QTimer\nfrom concurrent.futures import ThreadPoolExecutor")
vs=vs.replace("    def rebuild(self,clips,music,cross=False,selected=-1):","""    def media_data(self,fn,*args):
        if not hasattr(self,'media_pool'):
            self.media_pool=ThreadPoolExecutor(max_workers=2)
            self.media_jobs={}
            self.media_results={}
            self.media_timer=QTimer(self)
            self.media_timer.timeout.connect(self.poll_media)
        key=(fn,args)
        if key in self.media_results:return self.media_results[key]
        if key not in self.media_jobs and len(self.media_jobs)<64:
            self.media_jobs[key]=self.media_pool.submit(fn,*args)
            self.media_timer.start(150)
        return None
    def poll_media(self):
        changed=False
        for key,job in list(self.media_jobs.items()):
            if not job.done():continue
            del self.media_jobs[key]
            try:self.media_results[key]=job.result()
            except Exception:self.media_results[key]=None
            changed=True
        if changed and hasattr(self,'last_scene_args'):
            self.scene_signature=None
            self.rebuild(*self.last_scene_args)
        while len(self.media_results)>256:self.media_results.pop(next(iter(self.media_results)))
        if not self.media_jobs:self.media_timer.stop()
    def rebuild(self,clips,music,cross=False,selected=-1):
        self.last_scene_args=(clips,music,cross,selected)""")
vs=vs.replace("pix=QPixmap(); pix.loadFromData(thumbnail(c['path'],c['start']))","data=self.media_data(thumbnail,c['path'],c['start']); pix=QPixmap(); pix.loadFromData(data) if data else None")
vs=vs.replace("peaks=waveform(c['path'],c['start'],c['end'])","peaks=self.media_data(waveform,c['path'],c['start'],c['end']) or []")
compile(vs,str(vp),'exec')
vp.write_text(vs,encoding='utf-8')
