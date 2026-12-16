from overlay15 import layer_graph

def animated_graph(index,w,h,o,total,video_map,n):
    graph=layer_graph(index,int(w),int(h),o,total,video_map,n)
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
    return graph
