"""Deterministic server-authoritative auto-battle simulation."""
from dataclasses import dataclass, asdict
from math import hypot
from random import Random

@dataclass
class Unit:
    uid:str; owner:int; unit_id:str; x:float; y:float; hp:int=100; max_hp:int=100
    damage:int=10; speed:float=1.0; range:float=3.0; cooldown:float=0.0; alive:bool=True

class Battle:
    def __init__(self, seed=1): self.rng=Random(seed); self.time=0.0; self.units=[]; self.done=False; self.winner=None
    def deploy(self, owner, unit_id, x, y, **stats):
        if self.done: raise ValueError('battle already ended')
        u=Unit(f'{owner}-{len(self.units)}',owner,unit_id,float(x),float(y),**stats); self.units.append(u); return u.uid
    def _target(self,u):
        alive=[v for v in self.units if v.alive and v.owner!=u.owner]
        return min(alive,key=lambda v:hypot(v.x-u.x,v.y-u.y),default=None)
    def tick(self,dt=0.1):
        if self.done:return
        self.time+=dt
        for u in self.units:
            if not u.alive: continue
            t=self._target(u)
            if not t: continue
            d=hypot(t.x-u.x,t.y-u.y)
            if d>u.range:
                step=min(u.speed*dt,d-u.range); u.x+=(t.x-u.x)/d*step; u.y+=(t.y-u.y)/d*step
            elif u.cooldown<=0:
                t.hp-=u.damage; u.cooldown=1.0
                if t.hp<=0:t.hp=0;t.alive=False
            else:u.cooldown=max(0,u.cooldown-dt)
        alive={u.owner for u in self.units if u.alive}
        if len(alive)<=1:self.done=True;self.winner=next(iter(alive),None)
    def snapshot(self): return {'time':round(self.time,3),'done':self.done,'winner':self.winner,'units':[asdict(u) for u in self.units]}
