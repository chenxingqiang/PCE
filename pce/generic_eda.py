"""Generic-PDK coupon GDS export. No foundry rules or calibrated device claims.

Requires optional GDSFactory 9.51.0, Python 3.12+ and its KLayout dependency.
The exported cells are standalone test structures, not a routed system PIC.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

GDSFACTORY_VERSION="9.51.0"

def generate_coupons(out: Path) -> dict:
    import gdsfactory as gf
    import klayout.db as kdb
    from gdsfactory.gpdk import get_generic_pdk

    version=importlib.metadata.version("gdsfactory")
    if version!=GDSFACTORY_VERSION:
        raise RuntimeError(f"expected GDSFactory {GDSFACTORY_VERSION}; got {version}")
    get_generic_pdk().activate()
    out=out.resolve()
    out.mkdir(parents=True,exist_ok=True)

    # PDK-generic library defaults are deliberately not represented as
    # foundry settings or as proof of a 50/50 transfer at any wavelength.
    recipes=[
        ("wg_100um",gf.components.straight,{"length":100.0},2),
        ("mmi_2x2",gf.components.mmi2x2,{},4),
        ("mzi_2x2_balanced",gf.components.mzi2x2_2x2,{"delta_length":0.0,"length_x":50.0},4),
        ("mzi_2x2_unbalanced",gf.components.mzi2x2_2x2,{"delta_length":20.0,"length_x":50.0},4),
    ]
    records=[]
    for name,factory,settings,expected in recipes:
        c=factory(**settings)
        optical=sorted(c.get_ports_list(port_type="optical"),key=lambda p:p.name)
        if len(optical)!=expected:
            raise AssertionError(f"{name}: expected {expected} optical ports, got {len(optical)}")
        if len({p.name for p in optical}) != expected:
            raise AssertionError(f"{name}: duplicate port")
        # These components are expected to have equally many left/right ports.
        orientations=[round(float(p.orientation)%360,6) for p in optical]
        if orientations.count(0.0)!=expected//2 or orientations.count(180.0)!=expected//2:
            raise AssertionError(f"{name}: unexpected optical port orientation: {orientations}")
        path=out/f"{name}.gds"
        c.write_gds(gdspath=path)
        if not path.is_file() or path.stat().st_size<=0:
            raise AssertionError(f"{name}: empty output")
        # Independently re-read the binary GDS via KLayout's database reader.
        layout=kdb.Layout()
        layout.read(str(path))
        tops=list(layout.top_cells())
        if len(tops)!=1:
            raise AssertionError(f"{name}: expected one top cell; got {len(tops)}")
        box=tops[0].bbox()
        if box.width()<=0 or box.height()<=0:
            raise AssertionError(f"{name}: empty readback geometry")
        records.append(dict(name=name,settings=settings,gds_file=path.name,
                            optical_ports=[dict(name=p.name,orientation_deg=float(p.orientation)) for p in optical],
                            top_cell=tops[0].name,
                            bbox_um=[box.width()*layout.dbu,box.height()*layout.dbu],
                            cell_count=layout.cells(),bytes=path.stat().st_size,
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    manifest=dict(evidence_class="generic_pdk_coupon_geometry_not_foundry_ready",
                  gdsfactory_version=version,record_count=len(records),coupons=records,
                  checks=["expected optical port count and orientation","binary GDS KLayout readback",
                          "single top cell and positive bounding box"],
                  excluded=["foundry DRC/DFM/LVS","measured optical transfer","heater electrical ports and packaging",
                            "routed 4x4 system PIC","tapeout approval"])
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args()
    manifest=generate_coupons(a.out_dir)
    print(json.dumps(manifest,indent=2))

if __name__=="__main__":main()
