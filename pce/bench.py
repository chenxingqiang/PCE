"""Synthetic static-model benchmark. No GPU, PDK or hardware measurements."""
import argparse,json,csv
from pathlib import Path
import numpy as np
from .golden import reduce_reference
from .mesh import PowerButterfly,PerOutputCalibration,dual_rail_reduce
from .metrics import error_metrics,throughput_uplift
from .contract import Request,ApproximationContract,choose_path

def cases(n):
    ideal=PowerButterfly.ideal(n); shape=ideal.split.shape
    loss=PowerButterfly(n,np.full(shape,.5),np.full(shape,.5),np.full(n,2.),np.full(n,2.))
    perturbed=PowerButterfly(n,np.resize([.53,.47,.51,.49],shape),np.full(shape,.5),
                             np.linspace(1.8,2.2,n),np.linspace(1.8,2.2,n))
    return [("ideal",ideal,None,None),("uniform_loss",loss,None,None),
            ("nonuniform_stress",perturbed,None,None),("nonuniform_8bit_stress",perturbed,8,8)]

def run(n,elements,seed):
    if n not in (2,4) or elements<1: raise ValueError("invalid workload")
    x=np.random.default_rng(seed).normal(0,.25,(n,elements)).astype(np.float16).astype(float)
    ref=reduce_reference(x,"sum"); records=[]
    for name,mesh,dac,adc in cases(n):
        cal=PerOutputCalibration.from_mesh(mesh)
        y=dual_rail_reduce(x,mesh,cal,"sum",dac_bits=dac,adc_bits=adc)
        e=error_metrics(y,ref)
        ok=e["nrmse_rms"] is not None and e["nrmse_rms"]<=.01 and e["max_rank_disagreement"]<=.02*e["reference_peak"]
        path,reason=choose_path(Request(n,"sum","fp16",True),mesh,cal,ApproximationContract(),
                         health_ok=True,scale_agreed=True,calibration_valid=True,numeric_contract_valid=ok)
        records.append(dict(name=name,dac_bits=dac,adc_bits=adc,gains=cal.gains.tolist(),
                            row_l1_residual=cal.residual_to_ideal_average(mesh),synthetic_numeric_gate_pass=ok,
                            policy_path=path,policy_reason=reason,errors=e))
    return dict(evidence_class="synthetic_model_not_measurement",seed=seed,ranks=n,
                elements_per_rank=elements,logical_payload_bytes_per_rank_fp16=2*elements,cases=records,
                amdahl_assumptions={"local_speedup":2,"extra_overhead_fraction":.02,
                                    "uplift_by_comm_fraction":{str(f):throughput_uplift(f,2,.02) for f in (.1,.23,.4)}},
                excluded=["coherent cross terms","noise and thermal dynamics","EO/OE timing and energy",
                          "actual GPU baseline","foundry layouts and hardware"])

def sweep(out,seed):
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("w",newline="") as f:
        cols=["evidence_class","seed","ranks","payload_KiB_per_rank","case","row_l1_residual",
              "nrmse_rms","p99_abs_error","max_abs_error","max_rank_disagreement","policy_path"]
        w=csv.DictWriter(f,cols);w.writeheader()
        for n in (2,4):
            for kib in (4,16,64,256):
                for c in run(n,kib*512,seed)["cases"]:
                    w.writerow(dict(evidence_class="synthetic_model_not_measurement",seed=seed,ranks=n,
                                    payload_KiB_per_rank=kib,case=c["name"],row_l1_residual=c["row_l1_residual"],
                                    policy_path=c["policy_path"],**{k:c["errors"][k] for k in cols[6:10]}))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ranks",type=int,choices=(2,4),default=4)
    p.add_argument("--elements",type=int,default=2048);p.add_argument("--seed",type=int,default=20261228)
    p.add_argument("--out",type=Path);p.add_argument("--sweep",type=Path)
    a=p.parse_args()
    if a.sweep: sweep(a.sweep,a.seed);return
    data=json.dumps(run(a.ranks,a.elements,a.seed),indent=2,allow_nan=False)+"\n"
    if a.out: a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(data)
    else: print(data,end="")

if __name__=="__main__": main()
