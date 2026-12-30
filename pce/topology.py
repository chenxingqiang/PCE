"""Technology-neutral butterfly connectivity intent (NOT GDS or physical routing).

Coordinates are logical stage/lane indices, not micrometers. Every physical
MZI, crossing, bend, port pitch and PDK rule still needs a technology adapter.
"""
from collections import defaultdict
import json
from pathlib import Path
import argparse

def build_netlist(ranks: int) -> dict:
    if ranks not in (2,4,8): raise ValueError("supported topology ranks: 2,4,8")
    devices=[]; edges=[]; source={}
    for lane in range(ranks):
        name=f"src{lane}"
        devices.append(dict(id=name,kind="source",stage=-1,lanes=[lane],in_ports=[],out_ports=["out"]))
        source[lane]=f"{name}.out"
    stages=ranks.bit_length()-1
    for s in range(stages):
        next_source={}
        for i in range(ranks):
            j=i^(1<<s)
            if i>=j: continue
            name=f"mix_s{s}_l{i}_{j}"
            devices.append(dict(id=name,kind="mix_2x2",stage=s,lanes=[i,j],in_ports=["in0","in1"],out_ports=["out0","out1"]))
            edges.extend([dict(src=source[i],dst=f"{name}.in0",lane=i),dict(src=source[j],dst=f"{name}.in1",lane=j)])
            next_source[i]=f"{name}.out0";next_source[j]=f"{name}.out1"
        source=next_source
    for lane in range(ranks):
        name=f"det{lane}"
        devices.append(dict(id=name,kind="detector",stage=stages,lanes=[lane],in_ports=["in"],out_ports=[]))
        edges.append(dict(src=source[lane],dst=f"{name}.in",lane=lane))
    d=dict(evidence_class="logical_connectivity_not_layout",ranks=ranks,stages=stages,devices=devices,edges=edges)
    verify_netlist(d)
    return d

def verify_netlist(d: dict) -> None:
    ranks=d["ranks"]; stages=d["stages"]
    if ranks not in (2,4,8) or stages!=ranks.bit_length()-1: raise ValueError("rank/stage")
    ids={x["id"]:x for x in d["devices"]}
    if len(ids)!=len(d["devices"]): raise ValueError("duplicate device")
    ins={f"{x['id']}.{p}" for x in ids.values() for p in x["in_ports"]}
    outs={f"{x['id']}.{p}" for x in ids.values() for p in x["out_ports"]}
    seen_in=set();seen_out=set();incoming={}
    for e in d["edges"]:
        a,b=e["src"],e["dst"]
        if a not in outs or b not in ins or a in seen_out or b in seen_in: raise ValueError("invalid or multiply connected port")
        aa,bb=a.split(".")[0],b.split(".")[0]
        if ids[aa]["stage"]+1!=ids[bb]["stage"]: raise ValueError("nonadjacent stage")
        seen_out.add(a);seen_in.add(b);incoming[b]=a
    if seen_in!=ins or seen_out!=outs: raise ValueError("unconnected port")
    # Count input-to-output paths. Mixers connect each input to both outputs.
    paths={}
    for k in range(ranks): paths[f"src{k}.out"]={k:1}
    for x in sorted(ids.values(),key=lambda x:x["stage"]):
        if x["kind"]=="mix_2x2":
            counts=defaultdict(int)
            for p in x["in_ports"]:
                for rank,count in paths[incoming[f"{x['id']}.{p}"]].items(): counts[rank]+=count
            for p in x["out_ports"]:paths[f"{x['id']}.{p}"]=dict(counts)
    for k in range(ranks):
        src=incoming[f"det{k}.in"]
        if paths[src]!={i:1 for i in range(ranks)}: raise ValueError("not unique all-input reachability")
    if sum(x["kind"]=="mix_2x2" for x in ids.values())!=stages*ranks//2: raise ValueError("unexpected number of mixers")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--ranks",type=int,choices=(2,4,8),default=4)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(build_netlist(a.ranks),indent=2)+"\n")

if __name__=="__main__": main()
