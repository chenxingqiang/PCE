"""Passive forward-mode complex-field models; parameters are hypothetical.

This is a two-input/two-output forward transfer matrix, NOT a full reflected
four-port S matrix, electromagnetic simulation, or foundry compact model.
"""
from __future__ import annotations
import math
import numpy as np
from .mesh import PowerButterfly, power_gain

def coupler(t: float=.5, loss_db: float=0.) -> np.ndarray:
    """Reciprocal symmetric lossless coupler times common amplitude loss."""
    if not math.isfinite(t) or not 0<=t<=1:
        raise ValueError("power fraction outside [0,1]")
    g=float(np.sqrt(power_gain(loss_db)))
    return g*np.array([[math.sqrt(t),1j*math.sqrt(1-t)],
                       [1j*math.sqrt(1-t),math.sqrt(t)]],dtype=complex)

def waveguide(length_um: float, wavelength_um: float, neff: float, loss_db_per_cm: float) -> complex:
    """Scalar guided-mode propagation; all inputs explicit; no PDK defaults."""
    if not all(math.isfinite(v) for v in (length_um,wavelength_um,neff,loss_db_per_cm)):
        raise ValueError("nonfinite parameter")
    if length_um<0 or wavelength_um<=0 or neff<=0 or loss_db_per_cm<0:
        raise ValueError("invalid waveguide parameter")
    loss_db=loss_db_per_cm*length_um/1e4
    return complex(10**(-loss_db/20)*np.exp(2j*np.pi*neff*length_um/wavelength_um))

def mzi(t_in: float,t_out: float,upper: complex,lower: complex,*,coupler_loss_db: float=0.) -> np.ndarray:
    """Two forward couplers and separate arm propagation factors."""
    if not all(np.isfinite(z) and abs(z)<=1+1e-12 for z in (upper,lower)):
        raise ValueError("arm factor must be passive and finite")
    return coupler(t_out,coupler_loss_db)@np.diag([upper,lower])@coupler(t_in,coupler_loss_db)

def butterfly_field(mesh: PowerButterfly, stage_phase_rad: np.ndarray|None=None) -> np.ndarray:
    """Complex transfer across the bit-stage butterfly.

    On this unique-path topology |H|² equals the product of stage power
    matrices for incoherent inputs, but coherent superpositions are different.
    """
    n=mesh.ranks; ns=int(math.log2(n))
    phase=np.zeros((ns,n)) if stage_phase_rad is None else np.asarray(stage_phase_rad,float)
    if phase.shape!=(ns,n) or not np.isfinite(phase).all():
        raise ValueError("phase shape must be [stages,ranks]")
    h=np.diag(np.sqrt(power_gain(mesh.input_loss_db))).astype(complex)
    for s in range(ns):
        b=np.zeros((n,n),complex); pair=0
        for i in range(n):
            j=i^(1<<s)
            if i>=j: continue
            b[np.ix_([i,j],[i,j])]=coupler(mesh.split[s,pair],mesh.stage_loss_db[s,pair])
            pair+=1
        h=(np.exp(1j*phase[s])[:,None]*b)@h
    return np.diag(np.sqrt(power_gain(mesh.output_loss_db)))@h

def output_power(h: np.ndarray, covariance: np.ndarray) -> np.ndarray:
    """Average detector power diag(H C H^H) for a Hermitian PSD covariance."""
    h=np.asarray(h,complex); c=np.asarray(covariance,complex)
    if h.ndim!=2 or c.shape!=(h.shape[1],h.shape[1]) or not np.isfinite(h).all() or not np.isfinite(c).all():
        raise ValueError("invalid transfer/covariance")
    scale=max(1.0,float(np.max(np.abs(c))))
    if not np.allclose(c,c.conj().T,rtol=1e-10,atol=1e-12*scale):
        raise ValueError("non-Hermitian covariance")
    if np.min(np.linalg.eigvalsh(c)) < -1e-10*scale:
        raise ValueError("covariance must be PSD")
    p=np.real(np.diag(h@c@h.conj().T))
    if np.min(p)<-1e-9*scale: raise ValueError("negative modeled power")
    return np.maximum(p,0.)

def covariance_from_power(power,phase_rad,coherence: float) -> np.ndarray:
    """One PSD family: mixture of independent and fully phase-locked inputs.

    coherence is a dimensionless scenario parameter, not measured visibility.
    """
    p=np.asarray(power,float); phase=np.asarray(phase_rad,float)
    if p.ndim!=1 or phase.shape!=p.shape or not np.isfinite(p).all() or (p<0).any() or not np.isfinite(phase).all():
        raise ValueError("invalid per-input power or phase")
    if not math.isfinite(coherence) or not 0<=coherence<=1:
        raise ValueError("coherence outside [0,1]")
    a=np.sqrt(p)*np.exp(1j*phase)
    return (1-coherence)*np.diag(p)+coherence*np.outer(a,a.conj())

def phase_averaged_power(h,power,samples: int,seed: int) -> np.ndarray:
    """Monte Carlo independent uniform input phase samples (offline)."""
    h=np.asarray(h,complex);p=np.asarray(power,float)
    if h.ndim!=2 or p.shape!=(h.shape[1],) or not np.isfinite(h).all() or not np.isfinite(p).all() or (p<0).any() or samples<1:
        raise ValueError("invalid inputs")
    rng=np.random.default_rng(seed)
    a=np.sqrt(p)[:,None]*np.exp(2j*np.pi*rng.random((p.size,samples)))
    return np.mean(np.abs(h@a)**2,axis=1)
