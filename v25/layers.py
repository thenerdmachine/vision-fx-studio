"""Timed visual layers, ordered from bottom to top."""
from dataclasses import dataclass
from pathlib import Path
import math

@dataclass(frozen=True)
class Layer:
    source: str
    start: float = 0
    end: float = 1
    x: int = 20
    y: int = 20
    width: int = 320
    opacity: float = 1
    image: bool = True
    end_x: int | None = None
    end_y: int | None = None

    def position_at(self,t):
        f=max(0,min(1,(t-self.start)/(self.end-self.start)))
        return (round(self.x+((self.end_x if self.end_x is not None else self.x)-self.x)*f),round(self.y+((self.end_y if self.end_y is not None else self.y)-self.y)*f))

    def position_expr(self,axis):
        a=getattr(self,axis)
        b=getattr(self,'end_'+axis)
        if b is None:return str(a)
        return f"'{a}+({b-a})*clip((t-{self.start})/{self.end-self.start},0,1)'"

    def validate(self):
        if not self.source or not all(math.isfinite(v) for v in (self.start,self.end,self.opacity)):
            raise ValueError("Invalid layer")
        if not 0<=self.start<self.end or self.width<2 or not 0<=self.opacity<=1:
            raise ValueError("Invalid layer bounds")

def composition(layers,base_filter):
    """Return additional input arguments and a labeled filter graph."""
    args=[]
    graph=[f"[0:v]{base_filter}[base0]"]
    for i,layer in enumerate(layers,1):
        layer.validate()
        if layer.image:args.extend(["-loop","1"])
        args.extend(["-i",str(Path(layer.source))])
        graph.append(f"[{i}:v]scale={layer.width}:-2,format=rgba,colorchannelmixer=aa={layer.opacity},setpts=PTS-STARTPTS+{layer.start}/TB[layer{i}]")
        graph.append(f"[base{i-1}][layer{i}]overlay={layer.position_expr('x')}:{layer.position_expr('y')}:eof_action=pass:repeatlast=0:enable='between(t,{layer.start},{layer.end})'[base{i}]")
    return args,";".join(graph),f"[base{len(layers)}]"
