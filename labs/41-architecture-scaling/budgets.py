"""Original CPU arithmetic: parameters, dense FLOPs, KV, scaling surfaces.

No optimizer, training data, model download, API or GPU is used. Surface losses
are evaluations of a predeclared function, never measured language-model NLL.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass, replace
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import sys

import torch
from torch import nn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DTYPE = torch.float64


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def positive_int(value, name: str) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer (not bool)")
    return value


def finite(value, name: str, *, positive: bool = True) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a real number")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} is outside finite float range") from exc
    if not math.isfinite(value) or (positive and value <= 0):
        raise ValueError(f"{name} must be finite" + (" and positive" if positive else ""))
    return value


@dataclass(frozen=True)
class Architecture:
    vocab: int = 11
    context: int = 8
    width: int = 6
    layers: int = 2
    query_heads: int = 2
    kv_heads: int = 1
    key_dim: int = 4
    value_dim: int = 3
    ffn_hidden: int = 12
    gated: bool = False
    tied: bool = True

    def __post_init__(self):
        for name, value in asdict(self).items():
            if name in ("gated", "tied"):
                if type(value) is not bool:
                    raise ValueError(f"{name} must be bool")
            else:
                positive_int(value, name)
        if self.query_heads % self.kv_heads:
            raise ValueError("query_heads must be divisible by kv_heads")


def parameters(c: Architecture) -> dict:
    """Bias-free projections, two scale-only RMSNorms/block, final RMSNorm.

    Learned absolute positions have context*width parameters. The gate is an
    additional width→hidden projection; a tied output head adds zero UNIQUE
    parameters but still performs its output matrix multiplication.
    """
    d, q, k, a, b = c.width, c.query_heads, c.kv_heads, c.key_dim, c.value_dim
    att = {"q": d*q*a, "k": d*k*a, "v": d*k*b, "o": q*b*d}
    ff = {"up": d*c.ffn_hidden, "down": c.ffn_hidden*d,
          "gate": d*c.ffn_hidden if c.gated else 0}
    att_total, ff_total = sum(att.values()), sum(ff.values())
    parts = {"embedding": c.vocab*d, "positions": c.context*d,
             "blocks": c.layers*(att_total + ff_total + 2*d),
             "final_norm": d, "extra_head": 0 if c.tied else d*c.vocab}
    return {"attention_per_block": att, "ffn_per_block": ff,
            "norms_per_block": 2*d, "parts": parts, "unique_total": sum(parts.values()),
            "matrix_weights_used_per_token": c.layers*(att_total + ff_total) + d*c.vocab}


def compute(c: Architecture, batch: int, length: int, steps: int) -> dict:
    for name, value in (("batch", batch), ("length", length), ("steps", steps)):
        positive_int(value, name)
    if length > c.context:
        raise ValueError("length exceeds configured absolute-position table")
    n = parameters(c)
    tokens = batch*length
    projection = 2*tokens*n["matrix_weights_used_per_token"]
    # Dense implementations compute all T*T entries before masking.
    core = 2*batch*c.layers*length**2*c.query_heads*(c.key_dim+c.value_dim)
    causal_pairs = length*(length+1)//2
    useful_core = 2*batch*c.layers*causal_pairs*c.query_heads*(c.key_dim+c.value_dim)
    forward = projection + core
    return {"processed_tokens_per_step": tokens, "processed_tokens_total": tokens*steps,
            "forward_projection_matmul_flops": projection,
            "forward_dense_attention_core_flops": core,
            "forward_causal_visible_core_flops_not_kernel_measurement": useful_core,
            "forward_main_matmul_flops": forward,
            "training_main_matmul_approx_flops": 3*forward*steps,
            "six_unique_N_D_rough_flops": 6*n["unique_total"]*tokens*steps,
            "six_matrix_uses_D_flops": 6*n["matrix_weights_used_per_token"]*tokens*steps,
            "excluded": ["embedding gather", "norm/activation/softmax and loss",
                         "optimizer", "activation recomputation", "padding efficiency",
                         "data transfer and kernel scheduling"],
            "backward_assumption": "approximately twice main-matmul forward cost; all dense projections trainable"}


def storage(c: Architecture, batch: int, length: int, bytes_per_scalar: int = 2) -> dict:
    for name, value in (("batch", batch), ("length", length), ("bytes_per_scalar", bytes_per_scalar)):
        positive_int(value, name)
    if length > c.context:
        raise ValueError("length exceeds configured context")
    total = parameters(c)["unique_total"]
    kv = batch*c.layers*length*c.kv_heads*(c.key_dim+c.value_dim)*bytes_per_scalar
    return {"unique_parameters": total, "weight_bytes": total*bytes_per_scalar,
            "kv_bytes": kv, "kv_gib": kv/2**30,
            "fp32_adam_four_arrays_bytes": 16*total,
            "four_arrays": "FP32 parameters + gradients + first moments + second moments; no peak-memory claim",
            "kv_condition": "all layers keep full length, compact KV heads, equal K/V dtype; no replicas/allocator overhead"}


class ScaleNorm(nn.Module):
    def __init__(self, width: int):
        super().__init__()
        self.scale = nn.Parameter(torch.ones(width))

    def forward(self, x):
        return x*torch.rsqrt(x.square().mean(-1, keepdim=True)+1e-5)*self.scale


class Block(nn.Module):
    def __init__(self, c: Architecture):
        super().__init__()
        self.c = c
        self.q = nn.Linear(c.width, c.query_heads*c.key_dim, bias=False)
        self.k = nn.Linear(c.width, c.kv_heads*c.key_dim, bias=False)
        self.v = nn.Linear(c.width, c.kv_heads*c.value_dim, bias=False)
        self.o = nn.Linear(c.query_heads*c.value_dim, c.width, bias=False)
        self.up = nn.Linear(c.width, c.ffn_hidden, bias=False)
        self.down = nn.Linear(c.ffn_hidden, c.width, bias=False)
        self.gate = nn.Linear(c.width, c.ffn_hidden, bias=False) if c.gated else None
        self.norm1, self.norm2 = ScaleNorm(c.width), ScaleNorm(c.width)

    def forward(self, x):
        c = self.c
        b, t, _ = x.shape
        z = self.norm1(x)
        q = self.q(z).reshape(b,t,c.query_heads,c.key_dim).transpose(1,2)
        k = self.k(z).reshape(b,t,c.kv_heads,c.key_dim).transpose(1,2)
        v = self.v(z).reshape(b,t,c.kv_heads,c.value_dim).transpose(1,2)
        # A mathematical reference; repeat_interleave allocates temporary copies.
        k = k.repeat_interleave(c.query_heads//c.kv_heads, dim=1)
        v = v.repeat_interleave(c.query_heads//c.kv_heads, dim=1)
        scores = q @ k.transpose(-1,-2)/math.sqrt(c.key_dim)
        allowed = torch.ones(t,t,dtype=torch.bool).tril()
        weights = torch.softmax(scores.masked_fill(~allowed,-torch.inf), dim=-1)
        joined = (weights @ v).transpose(1,2).reshape(b,t,c.query_heads*c.value_dim)
        x = x + self.o(joined)
        z = self.norm2(x)
        hidden = self.up(z)
        hidden = torch.nn.functional.silu(self.gate(z))*hidden if c.gated else torch.relu(hidden)
        return x + self.down(hidden)


class TinyModel(nn.Module):
    """CPU shape/parameter oracle, not a trained language assistant."""
    def __init__(self, c: Architecture):
        super().__init__()
        self.c = c
        self.embedding = nn.Embedding(c.vocab, c.width)
        self.positions = nn.Embedding(c.context, c.width)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.layers))
        self.norm = ScaleNorm(c.width)
        self.head = nn.Linear(c.width, c.vocab, bias=False)
        if c.tied:
            self.head.weight = self.embedding.weight
        self.to(dtype=DTYPE, device="cpu")

    def forward(self, ids):
        if ids.device.type != "cpu" or ids.dtype != torch.long or ids.ndim != 2:
            raise ValueError("ids must be a CPU long tensor of shape [B,T]")
        if not ids.shape[0] or not 1 <= ids.shape[1] <= self.c.context:
            raise ValueError("empty or over-context ids")
        if torch.any(ids<0) or torch.any(ids>=self.c.vocab):
            raise ValueError("token ID outside vocabulary")
        x = self.embedding(ids)+self.positions(torch.arange(ids.shape[1]))
        for block in self.blocks:
            x = block(x)
        return self.head(self.norm(x))


def scalar_matmul(left: list[list[float]], right: list[list[float]]) -> dict:
    if not left or not right or not left[0] or not right[0]:
        raise ValueError("nonempty matrices required")
    m,k,n = len(left),len(left[0]),len(right[0])
    if any(len(row)!=k for row in left) or len(right)!=k or any(len(row)!=n for row in right):
        raise ValueError("rectangular compatible matrices required")
    for value in [v for row in left+right for v in row]:
        finite(value,"matrix scalar",positive=False)
    out, multiplies, adds = [],0,0
    for row in left:
        result=[]
        for j in range(n):
            value = row[0]*right[0][j]
            multiplies += 1
            for p in range(1,k):
                value += row[p]*right[p][j]
                multiplies += 1
                adds += 1
            result.append(value)
        out.append(result)
    return {"left":left,"right":right,"output":out,"multiplications":multiplies,
            "additions":adds,"arithmetic_operations":multiplies+adds,"usual_2mkn":2*m*k*n}


@dataclass(frozen=True)
class Surface:
    E: float=1.0
    A: float=4.0
    B: float=8.0
    alpha: float=.5
    beta: float=.5
    N_unit: float=1e6
    D_unit: float=1e6
    k: float=6.0

    def __post_init__(self):
        for name,value in asdict(self).items():
            finite(value,name,positive=name!="E")
        if self.E<0:
            raise ValueError("E must be nonnegative")

    def loss(self,N: float,D: float) -> float:
        N,D=finite(N,"N"),finite(D,"D")
        return self.E+self.A*(N/self.N_unit)**(-self.alpha)+self.B*(D/self.D_unit)**(-self.beta)

    def optimum(self,C: float) -> dict:
        C=finite(C,"compute")
        product=C/(self.k*self.N_unit*self.D_unit)
        log_x=(math.log(self.alpha*self.A/(self.beta*self.B))+self.beta*math.log(product))/(self.alpha+self.beta)
        x=math.exp(log_x)
        y=product/x
        N,D=x*self.N_unit,y*self.D_unit
        return {"N":N,"D":D,"x":x,"y":y,"loss":self.loss(N,D),"compute":self.k*N*D,
                "N_compute_exponent":self.beta/(self.alpha+self.beta),
                "D_compute_exponent":self.alpha/(self.alpha+self.beta)}

    def derivative_along_budget(self,N: float,C: float) -> float:
        N,C=finite(N,"N"),finite(C,"C")
        D=C/(self.k*N)
        return (-self.alpha*self.A*(N/self.N_unit)**(-self.alpha)
                +self.beta*self.B*(D/self.D_unit)**(-self.beta))/N


def lifecycle(surface: Surface, reference: dict, smaller_x: float) -> dict:
    N=finite(smaller_x,"smaller x")*surface.N_unit
    remainder=reference["loss"]-surface.E-surface.A*(N/surface.N_unit)**(-surface.alpha)
    if remainder<=0:
        raise ValueError("this size cannot reach reference loss at any finite positive D in the teaching function")
    D=surface.D_unit*(surface.B/remainder)**(1/surface.beta)
    extra=surface.k*N*D-reference["compute"]
    saving_per_token=2*(reference["N"]-N)
    if saving_per_token<=0 or extra<=0:
        raise ValueError("requires smaller model with extra training cost")
    return {"N":N,"D":D,"loss":surface.loss(N,D),"training_flops":surface.k*N*D,
            "extra_training_flops":extra,"inference_saving_flops_per_token":saving_per_token,
            "break_even_inference_tokens":extra/saving_per_token,
            "condition":"teaching function equal loss, train 6ND/infer 2N per token only; ignores attention, prompt/decode, hardware and served quality"}


def repetition(unique: float, delta: float, additional_epochs: int) -> dict:
    unique,delta=finite(unique,"unique"),finite(delta,"delta")
    if delta>=1:
        raise ValueError("delta must be strictly between 0 and 1")
    if type(additional_epochs) is not int or additional_epochs<0:
        raise ValueError("additional_epochs must be a nonnegative integer")
    rstar=(1-delta)/delta
    exact=unique*math.fsum((1-delta)**r for r in range(additional_epochs+1))
    approx=unique*(1+rstar*(-math.expm1(-additional_epochs/rstar)))
    return {"additional_epochs":additional_epochs,"presentations":unique*(1+additional_epochs),
            "effective_exact_geometric":exact,"effective_exponential_approx":approx,
            "asymptotic_effective":unique*(1+rstar),"R_star":rstar}


def old_lab28_oracle(expected_sha: str) -> dict:
    path=ROOT/"labs/28-transformer-block/decoder.py"
    actual_sha=sha(path)
    if actual_sha!=expected_sha:
        raise ValueError("Lab28 source differs from pinned SHA; review interface before recomputing")
    spec=importlib.util.spec_from_file_location("lab41_readonly_lab28",path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    results=[]
    for tied in (False,True):
        config=module.Config(tie_weights=tied)
        model=module.TinyDecoder(config)
        actual=sum(p.numel() for p in model.parameters())
        # Recalculate from actual matrix shapes and bias/norm conventions,
        # without calling Lab28.parameter_budget.
        d,m,V,T,L=config.width,config.hidden,config.vocab_size,config.context,config.layers
        count=V*d+T*d+L*(4*d*d+4*d+2*d*m+m+d+4*d)+2*d+(0 if tied else V*d)
        results.append({"tied":tied,"actual":actual,"independent_formula":count})
    return {"path":"labs/28-transformer-block/decoder.py","sha256":actual_sha,"counts":results}


def paper_arithmetic() -> dict:
    """Small transcribed fields, not a copy of papers or reconstructed raw runs."""
    variants=[("Chinchilla reported rounded N/D",70e9,1.4e12,5.76e23),
              ("Gopher reported rounded N/D",280e9,300e9,None),
              ("Data-constrained Table15 8.672B / Table8 178B",8.672e9,178e9,9.3e21),
              ("Data-constrained Table15 6.355B / main242B",6.355e9,242e9,9.3e21)]
    rows=[{"label":name,"N":N,"D":D,"six_N_D":6*N*D,"paper_budget":budget} for name,N,D,budget in variants]
    return {"budget_rows":rows,
            "chinchilla_appendix_F_more_detailed_budget":6.3e23,
            "note":"Published rounded N/D and detailed FLOP estimates have different precision/operation definitions; do not force equality.",
            "exponents":[{"source":"Kaplan Table6","compute_axis":"C_min batch-adjusted compute","N":.73,"D":.27},
                         {"source":"Chinchilla Table2 method1","N":.50,"D":.50},
                         {"source":"Chinchilla Table2 method2","N":.49,"D":.51},
                         {"source":"Chinchilla Table2 method3","N":.46,"D":.54}],
            "rounded_chinchilla_fit_exponents":{"alpha":.34,"beta":.28,"derived_N_exponent":.28/(.34+.28),"derived_D_exponent":.34/(.34+.28)},
            "repetition_paper_effective_D": [{"U":25e9,"epochs":epochs,"D":25e9*epochs,
                "D_prime":25e9*(1+15.387756*(-math.expm1(-(epochs-1)/15.387756)))} for epochs in [1,4,10,100]],
            "repetition_source":"Data-Constrained v5 Eq6/AppendixA Eq14: fitted R_D*=15.387756; N prime also needed to predict loss"}


def run() -> dict:
    raw=json.loads((HERE/"config.json").read_text(encoding="utf-8"))
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(raw["seed"])
    c=Architecture(**raw["tiny"])
    w=raw["workload"]
    surface=Surface(**{key:raw["surface"][key] for key in Surface.__dataclass_fields__})
    C=raw["surface"]["compute"]
    optimum=surface.optimum(C)
    rows=[]
    for index in range(raw["surface"]["grid_intervals"]+1):
        lo,hi=raw["surface"]["grid_x_min"],raw["surface"]["grid_x_max"]
        x=math.exp(math.log(lo)+index/raw["surface"]["grid_intervals"]*math.log(hi/lo))
        N=x*surface.N_unit
        D=C/(surface.k*N)
        rows.append({"N":N,"D":D,"loss":surface.loss(N,D),"six_N_D":surface.k*N*D})
    variants=[]
    for gated,tied,kv in [(False,True,1),(False,False,1),(True,True,1),(False,True,2)]:
        cfg=replace(c,gated=gated,tied=tied,kv_heads=kv)
        model=TinyModel(cfg).eval()
        ids=torch.tensor([[0,1,2],[0,3,4]],dtype=torch.long)
        with torch.no_grad():
            logits=model(ids)
        listing={name:{"shape":list(p.shape),"numel":p.numel()} for name,p in model.named_parameters()}
        variants.append({"config":asdict(cfg),"budget":parameters(cfg),"actual_unique_count":sum(p.numel() for p in model.parameters()),
                         "parameter_listing":listing,"logits_shape":list(logits.shape),"finite_logits":bool(torch.isfinite(logits).all()),
                         "embedding_head_same_object":model.embedding.weight is model.head.weight,
                         "compute":compute(cfg,w["batch"],w["length"],w["steps"]),
                         "storage":storage(cfg,w["batch"],w["length"],w["cache_bytes_per_scalar"])})
    rep=raw["repetition"]
    return {"kind":raw["kind"],"environment":{"python":platform.python_version(),"torch":torch.__version__,"device":"cpu","dtype":"float64","seed":raw["seed"],"threads":1},
            "sources":{"script_sha256":sha(Path(__file__)),"config_sha256":sha(HERE/"config.json"),"paper_fields_sha256":sha(HERE/"sources.json")},
            "config":raw,"matrix":scalar_matmul([[1,2,3],[4,5,6]],[[1,2],[0,1],[2,0]]),
            "architectures":variants,"lab28_readonly":old_lab28_oracle(raw["lab28_sha256"]),
            "surface":{"assumption":raw["surface"]["label"],"coefficients":asdict(surface),"optimum":optimum,
                       "grid_minimum":min(rows,key=lambda x:x["loss"]),"grid":rows,
                       "raised_floor_optimum":replace(surface,E=2).optimum(C),
                       "outside_scanned_interval_example":{"x":.01,"loss_at_same_budget":surface.loss(.01*surface.N_unit,C/(surface.k*.01*surface.N_unit)),"evidence":"function defined here, no empirical validation"},
                       "lifecycle":lifecycle(surface,optimum,raw["surface"]["lifecycle_smaller_x"])},
            "repetition":{"kind":"geometric diminishing-return construction, no new training", "config":rep,
                          "rows":[repetition(rep["unique_tokens"],rep["delta"],r) for r in rep["additional_epochs"]]},
            "paper_arithmetic":paper_arithmetic()}


def save_new(report: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=False)
    with (out/"report.json").open("x",encoding="utf-8") as f:
        f.write(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    with (out/"surface.csv").open("x",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["N","D","loss","six_N_D"])
        writer.writeheader()
        writer.writerows(report["surface"]["grid"])
    for name in ("config.json","sources.json"):
        with (out/name).open("xb") as f:
            f.write((HERE/name).read_bytes())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="optional NEW directory; refuses existing paths")
    args=parser.parse_args()
    if args.out is not None and args.out.exists():
        parser.error("output path already exists; choose a new directory")
    report=run()
    if args.out is not None:
        save_new(report,args.out)
    brief={"kind":report["kind"],"parameter_counts":[r["actual_unique_count"] for r in report["architectures"]],
           "optimum":report["surface"]["optimum"],"saved_to":str(args.out) if args.out else None}
    print(json.dumps(brief,ensure_ascii=False,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
