"""Local fail-closed policy prototype; real all-rank runtime is not implemented."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Request:
    ranks:int; op:str; dtype:str; approximate_opt_in:bool=False

@dataclass(frozen=True)
class ApproximationContract:
    max_transfer_row_l1:float=.01
    min_gain:float=.1
    def __post_init__(self):
        if not 0<=self.max_transfer_row_l1<=2 or not 0<self.min_gain<=1:
            raise ValueError("invalid contract")

def choose_path(request,mesh,calibration,contract,*,health_ok=False,scale_agreed=False,
                calibration_valid=False,numeric_contract_valid=False):
    if not request.approximate_opt_in:
        return "digital","exact/default"
    if request.ranks not in (2,4) or request.ranks!=mesh.ranks:
        return "digital","unsupported rank count"
    if request.op not in ("sum","avg") or request.dtype not in ("fp16","bf16"):
        return "digital","unsupported operation or dtype"
    if not (health_ok and scale_agreed and calibration_valid and numeric_contract_valid):
        return "digital","missing qualification/health/scale/calibration"
    if calibration.gains.shape!=(mesh.ranks,) or (calibration.gains<contract.min_gain).any():
        return "digital","invalid gain"
    if calibration.residual_to_ideal_average(mesh)>contract.max_transfer_row_l1:
        return "digital","transfer residual outside contract"
    return "optical_candidate","reference admission only"
