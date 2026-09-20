"""Independent dense Torch/autograd paths. Importing this file does not import Torch."""


def load_torch():
    import torch
    version = str(torch.__version__)
    if not version.split("+")[0].startswith("2.8.") or "+cpu" not in version:
        raise RuntimeError("This fixed run requires PyTorch 2.8.x+cpu; found " + version)
    torch.set_num_threads(1)
    return torch


def mlp_forward(torch, fixture, sink):
    context = {}
    for name in ("X", "A", "a", "B", "c"):
        context[name] = torch.tensor(fixture[name], dtype=torch.float64,
                                     device="cpu", requires_grad=True)
    g = torch.tensor(fixture["upstream_numerator"], dtype=torch.float64, device="cpu")
    u = context["X"] @ context["A"] + context["a"]
    sink["U"] = u.detach().tolist()
    h = torch.nn.functional.gelu(u, approximate="none")
    sink["H"] = h.detach().tolist()
    z = h @ context["B"] + context["c"]
    sink["Z"] = z.detach().tolist()
    context["loss"] = (z * g).sum() / fixture["n"]
    sink["L"] = context["loss"].detach().item()
    return context


def mlp_backward(torch, context, sink, costs):
    names = ("X", "A", "a", "B", "c")
    costs["autograd"]["attempted"] += 1
    grads = torch.autograd.grad(context["loss"], tuple(context[name] for name in names))
    costs["autograd"]["completed"] += 1
    sink["gradients"] = {}
    for name, value in zip(names, grads):
        sink["gradients"][name] = value.detach().tolist()


def attention_forward(torch, fixture, sink):
    context = {name: torch.tensor(fixture[name], dtype=torch.float64,
                                 device="cpu", requires_grad=True) for name in ("Q", "K", "V")}
    positions = torch.arange(fixture["sequence_length"], device="cpu")
    mask = positions[None, :] <= positions[:, None]
    scores = (context["Q"] @ context["K"].T) / torch.sqrt(
        torch.tensor(float(fixture["head_width"]), dtype=torch.float64, device="cpu"))
    sink["raw_scores"], sink["mask"] = scores.detach().tolist(), mask.tolist()
    probabilities = torch.softmax(scores.masked_fill(~mask, float("-inf")), dim=-1)
    sink["P"] = probabilities.detach().tolist()
    output = probabilities @ context["V"]
    sink["O"] = output.detach().tolist()
    g = torch.tensor(fixture["upstream_numerator"], dtype=torch.float64, device="cpu")
    context["loss"] = (output * g).sum() / fixture["sequence_length"]
    sink["L"] = context["loss"].detach().item()
    return context


def attention_backward(torch, context, sink, costs):
    names = ("Q", "K", "V")
    costs["autograd"]["attempted"] += 1
    grads = torch.autograd.grad(context["loss"], tuple(context[name] for name in names))
    costs["autograd"]["completed"] += 1
    sink["gradients"] = {}
    for name, value in zip(names, grads):
        sink["gradients"][name] = value.detach().tolist()
