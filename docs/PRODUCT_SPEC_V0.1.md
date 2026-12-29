# PCE V0.1 — Product and architecture specification

Status: P0 pre-PDK reference. Requirements are hypotheses unless verified by reference tests. No physical chip, trained-model quality, hardware timing, customer integration or measured acceleration is claimed.

## Product scope
Investigate whether calibrated optical arithmetic can reduce serialized small-message tensor-parallel AI decode collective overhead. Initial use case: 2/4 ranks, SUM/AVG, logical messages of 4/16/64/256 KiB per rank; 8 ranks is a later architecture target. Exact/default operation remains on optimized digital CCL. Approximate operation requires explicit opt-in and qualification. No claim to replace PCIe, NVLink or general interconnects.

```mermaid
flowchart LR
 A[Framework] --> B[CCL planner]
 B --> C{All-rank admission}
 C -->|Exact/default| F[Digital CCL]
 C -->|Approximate opt-in| D[DMA, framing, scale, signed encoding]
 D --> P[PIC power-domain reduction]
 P --> R[Detector, ADC, calibration]
 R --> K{All-rank commit}
 K -->|Reject, timeout, fault| F
 K -->|Accept| O[Return collective]
 F --> O
```

| Layer | Requirement | V0.1 evidence |
|---|---|---|
| Application | Real TP-decode collective traces, op/dtype/payload/placement/dependency | Pending |
| Planner | Rank-consistent selection; exact default, fail closed | Local policy prototype |
| Endpoint | DMA, immutable input buffers, epoch, scale agreement, slot alignment | Specification |
| PIC | Two-stage 4-way butterfly; future 8×8 | Incoherent power model |
| Receive | Detect/ADC, signed decode, gain/transfer calibration, health | Static model |
| Runtime | All-rank commit, no partial result, consistent digital fallback | Specification |
| Baseline | Same-SLO optimized digital CCL, mathematical reference | FP64 mathematical oracle |

Request: communicator, collective ID, epoch, rank count, op, dtype, element count, layout, dependency token, approximate opt-in, numeric contract, deadline. Admission: calibration version/expiry, valid scale/health, supported op, offline numeric qualification. Completion: path, epoch, output buffer, status, fallback reason. Inputs remain immutable until all ranks commit; all ranks must agree mode, epoch and retry. Local reference does not implement distributed commit.

## Optical model
For mutually incoherent inputs, ideal balanced two-port power mixing is represented by [[t,1-t],[1-t,t]] with t=.5. A 4-way butterfly has pairs (0,1),(2,3), followed by (0,2),(1,3): ideal transfer is an all-ones matrix divided by four. All output ports are included and ideal total optical power is conserved. This is an average, not an unscaled sum; electronic decode multiplies by rank count for SUM. A stage loss multiplies the power matrix by its power gain.

Signed x is represented using two conceptual rails max(±x,0)/S with shared scale S; subtract their separately calibrated outputs. Two rails, common-scale distribution, synchronization and DAC/ADC/EO/OE cannot be assumed free. Both rails are assumed to have the same transfer in V0.1. Coherent interference, differential response, crosstalk, detector/shot noise, bandwidth, drift and real process parameters must be measured or modeled separately.

Per-output calibration obtains common row gain from all-ones stimuli. It cannot correct unequal rank weights. One-input-at-a-time identification of the transfer matrix is required. The row L1 residual to a uniform average bounds normalized input-space error for the linear model, but does not certify the whole signal chain. Require numeric qualification, valid gain, health, scale and calibration validity before approximate admission. Synthetic thresholds (row L1 ≤1%, normalized gain ≥0.1, NRMSE ≤1%, rank disagreement ≤2% of reference peak) are illustrative, not customer acceptance or production specifications.

## Requirements and gates
- R01: signed SUM/AVG on every output against an FP64 oracle; no bitwise vendor-CCl equivalence claim.
- R02: 2/4/8 ideal transfer and passivity; first physical bench 2×2, then 4×4.
- R03: distinguish uniform loss from unequal rank weights; reject unqualified paths.
- R04: sweep logical payload sizes; real trace and optimized native digital benchmark remain pending.
- R05: all-rank protocol: immutable originals, stale calibrations/timeouts/missing ranks/bad frames -> reject or abort before commit, consistent fallback and duplicate suppression.
- R06: quantify total-system tokens/s, tokens/J, latency and quality/SLO, including analog conversion, laser, electronics, calibration and retries.
- R07: authorize PDK, design rules, test coupons, port/package and signoff review before MPW commitment.

## System value hypothesis
With offloadable fraction f, local acceleration s and extra overhead h relative to original end-to-end time, G=1/(1-f+f/s+h)-1. Example: f=.23, s=2, h=.02 gives +10.5% theoretical throughput, not measured. Future target is ≥10% tokens/s or ≥20% tokens/J at equivalent model quality and SLO, subject to actual customer requirements. Include scale negotiation, double rails, conversion, buffering, latency, calibration and retries in the accounting.

The next engineering stage adds complex S-parameter components, generic parametric layouts, and native digital trace collection. Foundry dimensions, wavelength, modulation, power, ADC/DAC, packaging and real rate remain deliberately unselected.
