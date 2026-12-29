import math
import numpy as np

def error_metrics(y,ref):
    y=np.asarray(y,dtype=float); ref=np.asarray(ref,dtype=float)
    if y.ndim!=2 or ref.ndim!=1 or y.shape[1]!=ref.size or not ref.size:
        raise ValueError("expected [rank,elements], [elements]")
    if not np.isfinite(y).all() or not np.isfinite(ref).all():
        raise ValueError("nonfinite result")
    e=y-ref[None,:]; rmse=float(np.sqrt(np.mean(e*e))); rms=float(np.sqrt(np.mean(ref*ref)))
    return dict(rmse=rmse,nrmse_rms=(rmse/rms if rms else (0.0 if rmse==0 else None)),
                p99_abs_error=float(np.quantile(np.abs(e),.99)),max_abs_error=float(np.max(np.abs(e))),
                reference_rms=rms,reference_peak=float(np.max(np.abs(ref))),
                max_rank_disagreement=float(np.max(np.ptp(y,axis=0))))

def throughput_uplift(f,s,h):
    """Analytical G=1/(1-f+f/s+h)-1, not measured throughput."""
    if not all(math.isfinite(x) for x in (f,s,h)) or not 0<=f<=1 or s<1 or h<0:
        raise ValueError("invalid analytical assumptions")
    return 1/(1-f+f/s+h)-1
