"""Small CPU-only helpers. All model functions are original teaching code."""
from pathlib import Path
import hashlib
import json
import torch

HERE = Path(__file__).resolve().parent
DTYPE = torch.float64


def load_config():
    return json.loads((HERE / "config.json").read_text(encoding="utf8"))


def setup():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)


def tensor(value, grad=False):
    return torch.tensor(value, dtype=DTYPE, device="cpu", requires_grad=grad)


def clone_parameters(parameters):
    return {name: value.detach().clone().requires_grad_(True) for name, value in parameters.items()}


def gradients(loss, parameters, retain_graph=False):
    values = torch.autograd.grad(loss, tuple(parameters.values()), allow_unused=True, retain_graph=retain_graph)
    return {key: torch.zeros_like(parameters[key]) if value is None else value for key, value in zip(parameters, values)}


def gradient_error(left, right):
    assert left.keys() == right.keys()
    return max((float((left[k] - right[k]).abs().max()) for k in left), default=0.0)


def plain(value):
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().tolist()
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return value


def source_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.iterdir())
            if p.is_file() and (p.suffix == ".py" or p.name in {"config.json", "requirements.txt"})}
