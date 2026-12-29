# P2 — Generic photonic test structures

The optional EDA job pins GDSFactory 9.51.0 with Python 3.12 and activates its generic PDK. Reference:
- GDSFactory v9 documentation: https://gdsfactory.github.io/gdsfactory/9/
- Pinned release: https://pypi.org/project/gdsfactory/9.51.0/
- Versioned MZI factory: https://github.com/gdsfactory/gdsfactory/blob/v9.51.0/gdsfactory/components/mzis/mzi.py

The standalone coupons are a 100 µm waveguide, generic 2×2 MMI, a nominally equal-arm 2×2 MZI and a specified differential-arm-length 2×2 MZI. The generic devices do not guarantee splitting balance, phase, loss or bandwidth; equal geometrical arms are not proof of balanced optical response. The MZI differential length is a generic geometry setting, not a calibrated phase shifter.

To generate and inspect locally:
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install . -r requirements-eda.txt
python -m unittest discover -s tests -p test_eda_optional.py -v
python -m pce.generic_eda --out-dir generated/coupons
```

CI runs the same commands and, on success, attaches GDS files and a JSON manifest. The export checks expected optical port count plus orientation, binary GDS file existence, independent KLayout readback, unique top cell and nonempty bounding box. SHA256, file size and geometry bounds make the export auditable. These are geometry smoke tests, **not DRC/DFM/LVS, optical simulation, fabrication qualification, or a routed PCE PIC**.

Next: characterize components and select authorized PDK; adapt port pitch, optical routing, crossings, heaters, fiber couplers and monitor structures; generate a connected 4×4 physical layout and run foundry signoff checks. No licensed PDK is stored here.
