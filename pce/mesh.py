"""Incoherent power-domain butterfly. NOT a coherent field or PDK model.

A pair has matrix [[t,1-t],[1-t,t]] and common excess power loss.
Interference, shot noise, receiver noise, bandwidth, thermal dynamics,
electronic overhead and physical timing are excluded.
"""
from dataclasses import dataclass
import math
import numpy as np
from .golden import validate_inputs

def power_gain(db):
    a = np.asarray(db, dtype=float)
    if not np.isfinite(a).all() or (a < 0).any():
        raise ValueError("loss dB must be finite and nonnegative")
    return 10.**(-a/10.)

@dataclass(frozen=True)
class PowerButterfly:
    ranks: int
    split: np.ndarray
    stage_loss_db: np.ndarray
    input_loss_db: np.ndarray
    output_loss_db: np.ndarray

    def __post_init__(self):
        if self.ranks not in (2,4,8):
            raise ValueError("ranks must be 2,4,8")
        shape = (int(math.log2(self.ranks)), self.ranks//2)
        for name, expected in (("split",shape),("stage_loss_db",shape),
                               ("input_loss_db",(self.ranks,)),("output_loss_db",(self.ranks,))):
            a=np.array(getattr(self,name),dtype=float,copy=True)
            if a.shape != expected:
                raise ValueError(f"{name} must have shape {expected}")
            if name == "split":
                if not np.isfinite(a).all() or ((a<0)|(a>1)).any():
                    raise ValueError("invalid power split fraction")
            else:
                power_gain(a)
            a.setflags(write=False)
            object.__setattr__(self,name,a)

    @classmethod
    def ideal(cls,n):
        if n not in (2,4,8):
            raise ValueError("ranks must be 2,4,8")
        shape=(int(math.log2(n)),n//2)
        return cls(n,np.full(shape,0.5),np.zeros(shape),np.zeros(n),np.zeros(n))

    def transfer_matrix(self):
        n=self.ranks
        a=np.diag(power_gain(self.input_loss_db))
        for s in range(int(math.log2(n))):
            stage=np.zeros((n,n))
            pair=0
            for i in range(n):
                j=i^(1<<s)
                if i>=j: continue
                t=self.split[s,pair]
                g=power_gain(self.stage_loss_db[s,pair])
                stage[i,i]=stage[j,j]=g*t
                stage[i,j]=stage[j,i]=g*(1-t)
                pair+=1
            a=stage@a
        return np.diag(power_gain(self.output_loss_db))@a

    def propagate(self,powers):
        p=np.asarray(powers,dtype=float)
        if p.ndim!=2 or p.shape[0]!=self.ranks or not np.isfinite(p).all() or (p<0).any():
            raise ValueError("expected finite nonnegative [ranks,symbols]")
        return self.transfer_matrix()@p

def quantize_unit(p,bits):
    if bits is None: return p
    if isinstance(bits,bool) or not isinstance(bits,int) or not 1<=bits<=24:
        raise ValueError("bits must be integer in [1,24]")
    if not np.isfinite(p).all() or (p < -1e-12).any() or (p > 1+1e-12).any():
        raise ValueError("outside normalized full scale")
    levels=(1<<bits)-1
    return np.round(np.clip(p,0,1)*levels)/levels

@dataclass(frozen=True)
class PerOutputCalibration:
    gains: np.ndarray

    def __post_init__(self):
        a=np.array(self.gains,dtype=float,copy=True)
        if a.ndim!=1 or not np.isfinite(a).all() or (a<=0).any():
            raise ValueError("invalid calibration gains")
        a.setflags(write=False)
        object.__setattr__(self,"gains",a)

    @classmethod
    def from_mesh(cls,mesh,min_gain=1e-4):
        a=mesh.propagate(np.ones((mesh.ranks,1)))[:,0]
        if (a<min_gain).any():
            raise ValueError("insufficient calibration gain")
        return cls(a)

    def residual_to_ideal_average(self,mesh):
        if self.gains.shape!=(mesh.ranks,):
            raise ValueError("gain vector mismatch")
        return float(np.max(np.sum(np.abs(mesh.transfer_matrix()/self.gains[:,None]-1/mesh.ranks),axis=1)))

def dual_rail_reduce(inputs,mesh,calibration,op,*,common_scale=None,dac_bits=None,adc_bits=None):
    """Signed dual-rail estimate at each output; not exact CCL.

    All ranks use common S, two conceptual optical rails max(±x,0)/S.
    Same transfer assumed for both. Scale negotiation, two rails and conversion
    require resources not represented by this static model.
    """
    x=validate_inputs(inputs)
    if x.shape[0]!=mesh.ranks or calibration.gains.shape!=(mesh.ranks,) or op not in ("sum","avg"):
        raise ValueError("mesh rank/gain or operation mismatch")
    peak=float(np.max(np.abs(x)))
    scale=(peak or 1.0) if common_scale is None else float(common_scale)
    if not np.isfinite(scale) or scale<=0 or peak>scale:
        raise ValueError("invalid shared scale")
    plus=quantize_unit(np.maximum(x,0)/scale,dac_bits)
    minus=quantize_unit(np.maximum(-x,0)/scale,dac_bits)
    yp=quantize_unit(mesh.propagate(plus),adc_bits)
    ym=quantize_unit(mesh.propagate(minus),adc_bits)
    return (yp-ym)/calibration.gains[:,None]*scale*(mesh.ranks if op=="sum" else 1)
