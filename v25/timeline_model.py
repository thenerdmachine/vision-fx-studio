"""Non-destructive timeline model; times are integer frames."""
from dataclasses import dataclass, replace
from uuid import uuid4

@dataclass(frozen=True)
class Clip:
    source: str
    start: int
    end: int
    position: int = 0
    track: int = 0
    uid: str = ""
    @property
    def duration(self):
        return self.end - self.start

class Timeline:
    def __init__(self):
        self.clips = []
        self.history = []
        self.future = []
    def _commit(self, clips):
        self.history.append(tuple(self.clips))
        self.future.clear()
        self.clips = sorted(clips,key=lambda c:(c.track,c.position))
    def add(self, source, start, end, position=0, track=0):
        if min(start,position,track)<0 or end<=start:
            raise ValueError("Invalid clip range")
        if any(c.track==track and c.position<position+end-start and position<c.position+c.duration for c in self.clips):
            raise ValueError("Overlapping clip")
        clip=Clip(source,start,end,position,track,uuid4().hex)
        self._commit([*self.clips,clip])
        return clip.uid
    def split(self, uid, frame):
        c=next(c for c in self.clips if c.uid==uid)
        offset=frame-c.position
        if not 0<offset<c.duration:
            raise ValueError("Split must be inside clip")
        right=replace(c,start=c.start+offset,position=frame,uid=uuid4().hex)
        self._commit([x for x in self.clips if x.uid!=uid]+[replace(c,end=c.start+offset),right])
        return right.uid
    def delete(self, uid, ripple=True):
        c=next(c for c in self.clips if c.uid==uid)
        self._commit([replace(x,position=x.position-c.duration) if ripple and x.track==c.track and x.position>=c.position+c.duration else x for x in self.clips if x.uid!=uid])
    def keep_range(self, uid, first, last, ripple=True):
        c=next(c for c in self.clips if c.uid==uid)
        if not c.position<=first<last<=c.position+c.duration:
            raise ValueError("Selection outside clip")
        kept=replace(c,start=c.start+first-c.position,end=c.start+last-c.position,position=c.position if ripple else first)
        removed=c.duration-kept.duration
        self._commit([kept if x.uid==uid else replace(x,position=x.position-removed) if ripple and x.track==c.track and x.position>=c.position+c.duration else x for x in self.clips])
    def undo(self):
        if self.history:
            self.future.append(tuple(self.clips))
            self.clips=list(self.history.pop())
    def redo(self):
        if self.future:
            self.history.append(tuple(self.clips))
            self.clips=list(self.future.pop())
