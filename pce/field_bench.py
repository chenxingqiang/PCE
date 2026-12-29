"""Synthetic comparison of incoherent and coherent mixing; no hardware data."""
import argparse,json
from pathlib import Path
import numpy as np
from .mesh import PowerButterfly
from .field import butterfly_field,output_power,covariance_from_power,phase_averaged_power

def run(n: int=4,seed: int=20261229,samples: int=16384):
    m=PowerButterfly.ideal(n);h=butterfly_field(m)
    p=np.ones(n)
    # Fully coherent phase-lock worst-case for one output: matched phases.
    a=h.conj().T[:,0]*np.sqrt(n)
    phase=np.angle(a);records=[]
    expected=m.propagate(p[:,None])[:,0]
    for rho in (0.,.01,.05,.1,.25,.5,1.):
        y=output_power(h,covariance_from_power(p,phase,rho))
        records.append(dict(coherence_fraction=rho,power=y.tolist(),max_abs_error=float(np.max(np.abs(y-expected))),
                            total_output_power=float(y.sum())))
    random=phase_averaged_power(h,p,samples,seed)
    return dict(evidence_class="synthetic_forward_field_model_not_measurement",ranks=n,seed=seed,samples=samples,
                ideal_incoherent_power=expected.tolist(),matched_phase_cases=records,
                independent_uniform_phase_mean_power=random.tolist(),
                independent_uniform_phase_max_abs_error=float(np.max(np.abs(random-expected))),
                limitations=["ideal single-mode forward transfer","no reflections","no bandwidth/noise/thermal model",
                             "coherence fraction is a hypothetical covariance mixture","random-phase averaging consumes time"])

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--ranks",type=int,choices=(2,4,8),default=4)
    a.add_argument("--out",type=Path,required=True);p=a.parse_args()
    p.out.parent.mkdir(parents=True,exist_ok=True);p.out.write_text(json.dumps(run(p.ranks),indent=2)+"\n")

if __name__=="__main__":main()
