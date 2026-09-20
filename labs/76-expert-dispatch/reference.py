"""Dense CPU float64 reference. No candidate layout or arithmetic helper is imported."""

P_LITERAL = ((0.25, 0.0, 0.75, 0.0), (0.0, 0.5, 0.5, 0.0),
             (0.75, 0.25, 0.0, 0.0), (0.5, 0.0, 0.5, 0.0))


def forward(fixture, sink, persist):
    import torch
    if torch.__version__.split("+")[0] != "2.8.0":
        raise RuntimeError("This fixed reference uses the PyTorch 2.8.0 interface")
    if [list(row) for row in P_LITERAL] != fixture["independent_reference_P"]:
        raise ValueError("Independent literal P differs from fixed input")
    sink["software"] = {"torch": torch.__version__, "device": "cpu", "dtype": "torch.float64",
                         "num_threads": torch.get_num_threads()}
    sink["forward"] = {"complete": False}
    sink["backward"] = {"complete": False}
    data = sink["forward"]
    x = torch.tensor(fixture["X"], dtype=torch.float64, device="cpu", requires_grad=True)
    w = torch.tensor(fixture["W"], dtype=torch.float64, device="cpu", requires_grad=True)
    p = torch.tensor(P_LITERAL, dtype=torch.float64, device="cpu")
    g = torch.tensor(fixture["upstream_G"], dtype=torch.float64, device="cpu")
    for name, tensor in (("X", x), ("W", w), ("P", p), ("G", g)):
        data[name] = tensor.detach().tolist()
        persist()
    # All 4x4 rows are computed, including the unused expert: W axes are [expert,out,in].
    z = torch.einsum("ti,eoi->teo", x, w)
    data["all_expert_outputs"] = z.detach().tolist()
    data["token_expert_row_products"] = 16
    persist()
    weighted = z * p.unsqueeze(-1)
    data["weighted_expert_outputs"] = weighted.detach().tolist()
    persist()
    y = weighted.sum(dim=1)
    data["Y"] = y.detach().tolist()
    persist()
    loss = (g * y).sum()
    data["loss"] = loss.detach().item()
    data["complete"] = True
    persist()
    return {"x": x, "w": w, "loss": loss}


def backward(state, sink, calls, persist):
    import torch
    calls["attempted"] += 1
    persist()
    dx, dw = torch.autograd.grad(state["loss"], (state["x"], state["w"]))
    calls["completed"] += 1
    persist()
    # These are real returned tensors; None is not converted into a fictitious zero gradient.
    sink["backward"]["dX"] = dx.detach().tolist()
    persist()
    sink["backward"]["dW"] = dw.detach().tolist()
    persist()
    sink["backward"].update({"empty_expert_gradient_is_tensor": isinstance(dw[3], torch.Tensor),
                            "empty_expert_gradient_shape": list(dw[3].shape), "complete": True})
    persist()
