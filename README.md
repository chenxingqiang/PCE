# PCE — Photonic Collective Engine

PCE explores calibrated photonic reduction for small-message tensor-parallel inference. V0.1 is a **pre-PDK numerical reference**, not a fabricated chip or measured acceleration.

- [Product & architecture specification](docs/PRODUCT_SPEC_V0.1.md)
- [Next engineering gate](docs/NEXT_GATE.md)
- FP64 golden SUM/AVG, signed dual-rail model, 2/4/8-rank incoherent power butterfly.
- Local fail-closed policy prototype; exact/default stays digital.
- Deterministic synthetic sweeps and unit tests.

## Run on macOS/Linux
Python 3.10+ and NumPy; no GPU or PDK required.
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m unittest discover -s tests -v
python -m pce.bench --ranks 4 --elements 2048
python -m pce.bench --sweep results/sweep.csv
```

Results in `results/` are synthetic. Split ratios and loss parameters are hypotheses, not foundry data. Coherent fields, noise, physical timing, energy, native CCL and layout verification are future work.

Next: compact field models, generic GDS/netlist and real digital workload profiling.

## P1: Field and topology intent
- [Compact complex field models and coherence limitation](docs/P1_FIELD_AND_LAYOUT_INTENT.md)
- `python -m pce.field_bench --ranks 4 --out results/field_4rank.json`
- `python -m pce.topology --ranks 4 --out results/topology_4rank.json`

The topology output is logical connectivity, not GDS. Coherence is an explicit model limitation; no photonic chip claim.

## P2: Generic coupon export (optional EDA)
On Python 3.12, install `requirements-eda.txt` then run `python -m pce.generic_eda --out-dir generated/coupons`. GitHub Actions also attempts export and readback; use its artifact only after the job succeeds. See [P2 generic coupons](docs/P2_GENERIC_COUPONS.md). Standalone generic geometries are not a complete routed PIC or foundry-ready design.
