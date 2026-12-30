"""FP64 mathematical reference, not vendor bitwise CCL equivalence."""
import numpy as np

def validate_inputs(inputs):
    x = np.asarray(inputs, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] < 2 or x.shape[1] < 1:
        raise ValueError("expected [ranks >= 2, elements >= 1]")
    if not np.isfinite(x).all():
        raise ValueError("nonfinite input")
    return x

def reduce_reference(inputs, op):
    x = validate_inputs(inputs)
    if op == "sum":
        return x.sum(axis=0)
    if op == "avg":
        return x.mean(axis=0)
    raise ValueError("unsupported reduction")
