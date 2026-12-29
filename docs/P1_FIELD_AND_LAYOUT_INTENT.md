# P1 — Compact field model and topology intent

## Decision
The static P0 power mesh is valid only under the incoherent-input average assumption. Implement forward-mode field transfer and covariance explicitly to falsify that assumption before selecting a device or PDK.

The symmetric coupler transfer is U = sqrt(g) [[sqrt(t), i sqrt(1-t)], [i sqrt(1-t), sqrt(t)]]. With zero loss U is unitary. A scalar forward waveguide factor uses amplitude attenuation and phase from explicit length, loss, wavelength and effective index; no PDK-derived parameters. An MZI uses two couplers with independently parameterized arm factors. This is a forward 2×2 transfer model, not a full reflected four-port S matrix or electromagnetic compact model.

For field transfer H and input covariance C, detected average power is diag(H C H†). When C is diagonal, and the butterfly has a unique path from each input to each output, |H|² matches the static power model. When C has off-diagonal terms, output power depends on relative phase and source correlation.

## Falsification result (ideal, synthetic)
Four equal normalized input powers have output [1,1,1,1] in the incoherent ideal. The same powers with a matched coherent phase configuration give [4,0,0,0]. A covariance mixture with coherent fraction 10% yields [1.3,0.9,0.9,0.9]. Total power remains four. This is redistribution, not gain or a device measurement. It demonstrates why a physical average cannot be claimed from a balanced MZI alone.

Random independent phases averaged across many independent draws approach the power-domain mean. The cost and feasibility of averaging at target symbol bandwidth are unproven. Alternatives such as independent optical carriers or decorrelation need a real optical link and detector-bandwidth experiment, not an assumption.

## Topology intent
The `topology` module generates a technology-neutral directed port-level graph. For 2/4/8 ranks there are respectively 1/4/12 two-input/two-output mixers; all ports are connected exactly once and every input has a unique path to every output. Logical lanes and stage indices are not physical geometry. The exported JSON is not GDS, DRC, LVS or a PDK claim.

## Physical next gate
1. Choose wavelength, polarization and modulation regime with device/bench experts; measure or specify mutual coherence and detector integration.
2. Characterize complex two-port transmission versus wavelength, heater phase, temperature and process parameters. Add reflection and differential rail response where needed.
3. Select licensed foundry PDK and validated model/routing adapter (GDSFactory/SAX or supported design tools).
4. Generate physical generic layouts and run geometry/connectivity checks; add crossings, bends, input couplers, monitor structures and thermal controls. Only an authorized PDK plus expert review can decide MPW readiness.
5. Measure calibrated transfer and dynamic error on a 2×2 bench; only then expand to four paths.
