"""Finite CPU VQ gradient paths and analytic counterexamples, no training."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math
import sys
import torch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/latent-image-vq-check-v1.json'
checks = []


def plain(x):
    if isinstance(x, torch.Tensor):
        return x.detach().tolist()
    return x


def close(a, b):
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-10)
    return a == b


def check(name, observed, expected, boundary):
    observed = plain(observed)
    ok = close(observed, expected)
    checks.append(dict(name=name, observed=observed, expected=expected, passed=ok, boundary=boundary))
    assert ok, name


def moments(xs):
    mean = sum(xs) / len(xs)
    return mean, sum((x - mean) ** 2 for x in xs) / len(xs)


def gaussian_distance(xs, ys):
    mx, vx = moments(xs); my, vy = moments(ys)
    return (mx - my) ** 2 + (math.sqrt(vx) - math.sqrt(vy)) ** 2


def run():
    ze = torch.tensor([0.6, 0.2], dtype=torch.float64, requires_grad=True)
    book = torch.tensor([[0., 0.], [1., 0.], [0., 1.]], dtype=torch.float64, requires_grad=True)
    target = torch.tensor([0.8, 0.5], dtype=torch.float64)
    decoder_scale = torch.tensor(1., dtype=torch.float64, requires_grad=True)
    distances = (ze.unsqueeze(0) - book).square().sum(-1)
    k = torch.argmin(distances)
    eq = book[k]
    zst = ze + (eq - ze).detach()
    rec = 0.5 * (decoder_scale * zst - target).square().sum()
    dictionary = (ze.detach() - eq).square().sum()
    commitment = 0.25 * (ze - eq.detach()).square().sum()
    check('squared-distances', distances, [.4, .2, 1.0], 'K=3, D=2; distance operates on code vectors, not integer labels')
    check('selected-code', int(k), 1, 'Zero-based index; only one nearest vector is selected')
    check('forward-st-value', zst, [1., 0.], 'Forward value equals the selected code although backward route differs')
    check('three-loss-values', [rec.item(), dictionary.item(), commitment.item()], [.145, .2, .05], 'Squared sums; reconstruction includes one-half; beta=.25 on commitment')
    g_rec = torch.autograd.grad(rec, (ze, book, decoder_scale), retain_graph=True, allow_unused=True)
    check('reconstruction-to-encoder', g_rec[0], [.2, -.5], 'Straight-through surrogate copies decoder-input gradient')
    check('reconstruction-to-codebook', g_rec[1] is None, True, 'This chosen straight-through expression gives no reconstruction graph path to book')
    check('reconstruction-to-decoder', g_rec[2], .2, 'Tiny scalar decoder derivative, not a trained image model')
    g_book = torch.autograd.grad(dictionary, (ze, book), retain_graph=True, allow_unused=True)
    check('dictionary-to-encoder', g_book[0] is None, True, 'Encoder target is stopped for dictionary loss')
    check('dictionary-to-codebook', g_book[1], [[0., 0.], [.8, -.4], [0., 0.]], 'Selected row moves toward encoder output; other rows get zero from this sample')
    g_commit = torch.autograd.grad(commitment, (ze, book), retain_graph=True, allow_unused=True)
    check('commitment-to-encoder', g_commit[0], [-.2, .1], 'beta times squared-sum derivative goes to encoder')
    check('commitment-to-codebook', g_commit[1] is None, True, 'Codebook target is stopped for commitment')
    (rec + dictionary + commitment).backward()
    check('total-encoder-gradient', ze.grad, [0., -.4], 'Two encoder paths add, not three')
    check('total-codebook-gradient', book.grad, [[0., 0.], [.8, -.4], [0., 0.]], 'Reconstruction and commitment do not secretly update book in this expression')

    # Recompute actual nearest-neighbor forward values, without a surrogate.
    code_values = [[0., 0.], [1., 0.], [0., 1.]]
    def hard_rec(z):
        index = min(range(3), key=lambda j: sum((x-y)**2 for x,y in zip(z, code_values[j])))
        return .5 * sum((x-y)**2 for x,y in zip(code_values[index], [.8,.5]))
    h = 1e-5
    fd = [(hard_rec([.6 + h, .2]) - hard_rec([.6 - h, .2])) / (2*h),
          (hard_rec([.6, .2+h]) - hard_rec([.6, .2-h])) / (2*h)]
    check('true-hard-forward-local-gradient', fd, [0., 0.], 'True finite difference away from a Voronoi boundary differs from straight-through gradient')
    pair = torch.tensor([0., 1.], dtype=torch.float64)
    check('boundary-and-tie-rule', [int(torch.argmin((pair-z)**2)) for z in [.49,.5,.51]], [0,0,1], 'Pinned torch.argmin returns first minimal index for a tie; not a smooth derivative')
    permutation = [1,2,0]
    perm_book = [code_values[j] for j in permutation]
    new_k = min(range(3), key=lambda j: sum((x-y)**2 for x,y in zip([.6,.2],perm_book[j])))
    check('relabeling-preserves-vector', [new_k, perm_book[new_k]], [0, [1.,0.]], 'Code IDs can change while the decoded vector is identical')
    check('id-distance-is-not-geometry', [abs(1-0), abs(permutation.index(1)-permutation.index(0))], [1,2], 'Renumbering changes ID distances but not code vectors; do not add Gaussian noise to arbitrary IDs as if geometric')

    single_kl = math.log(1 / (1/512))
    check('uniform-prior-kl-per-position', single_kl / math.log(2), 9., 'Deterministic one-hot posterior to uniform K512 prior, measured in bits')
    check('uniform-prior-kl-for-grid', 32*32*single_kl / math.log(2), 9216., 'Independent uniform prior for all positions; not one log K for the entire image')
    check('payload-only-compression', [128*128*3*8/(32*32*9),32*32*9/8], [128/3,1152.], 'Ideal 9-bit packing only; excludes decoder, codebook and file overhead')
    def perplexity(counts):
        n=sum(counts)
        return math.exp(-sum(c/n*math.log(c/n) for c in counts if c))
    check('usage-perplexity', [perplexity([4,0,0]),perplexity([2,1,1]),perplexity([1,1,1])], [1,math.sqrt(8),3], 'Finite usage statistic, not semantic quality or proof of no posterior collapse')
    check('single-code-evidence-bound', math.log(.5*.8+.5*.6)-math.log(.5*.8), math.log(1.75), 'Other codes may assign nonzero likelihood; one selected joint term need not tightly approximate evidence')

    xs = [[1.,-1.],[-1.,1.]]
    def mse(x,y):return sum((a-b)**2 for a,b in zip(x,y))/len(x)
    check('mean-reconstruction-vs-sharp-output', [sum(mse(x,[0.,0.]) for x in xs)/2,sum(mse(x,[1.,-1.]) for x in xs)/2], [1.,2.], 'For ambiguous inputs, squared error rewards the conditional mean even when it is not a sharp valid pattern')
    check('feature-distance-alias', [sum((abs(x)-abs(y))**2 for x,y in zip(xs[0],xs[1])),mse(xs[0],xs[1])], [0.,4.], 'Custom absolute-value features can ignore important differences; this is not LPIPS')
    check('local-patch-bag-ambiguity', sorted([1,1,-1,-1])==sorted([1,-1,1,-1]), True, 'A toy discriminator seeing only independent one-pixel patches cannot distinguish these global arrangements')

    # Four original scalar features, fixed deterministic encoder/decoder, both codes used.
    original = [-1.5,-.5,.5,1.5]
    amp = math.sqrt(1.25)
    rec_features = [-amp if x<1 else amp for x in original]
    generated_features = [-amp,-amp,amp,amp]
    check('fixed-decoder-reconstruction-moment-distance', gaussian_distance(original,rec_features), 2.5-1.25*math.sqrt(3), '1D Gaussian feature distance analogue; encoder uses codes with probabilities .75/.25')
    check('fixed-decoder-generation-moment-distance', gaussian_distance(original,generated_features), 0., 'Changing prior to .5/.5 lowers the distance below reconstruction distance; not a real Inception FID run')
    check('zero-moment-distance-not-identical-data', set(original).isdisjoint(set(generated_features)), True, 'Finite distributions differ even when their first two moments match')


if __name__ == '__main__':
    if OUT.exists():raise SystemExit('Frozen evidence exists; read it rather than rerunning unchanged.')
    r=dict(created_at=datetime.now(timezone.utc).isoformat(),scope='Tiny fixed CPU tensors, autograd paths and analytic counterexamples; no optimizer steps or image model',checks=checks,passed=False,
           runtime=dict(python=sys.version,torch=torch.__version__,device='cpu',dtype='float64',detach_doc=torch.Tensor.detach.__doc__,argmin_doc=torch.argmin.__doc__))
    try:
        run();r['passed']=True
    except Exception as exc:
        r['error']=repr(exc);raise
    finally:
        b=Path(__file__).read_bytes()
        r['source']=dict(path=Path(__file__).relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        r['check_count']=len(checks)
        OUT.write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
        print(json.dumps(dict(passed=r['passed'],checks=len(checks),path=OUT.relative_to(ROOT).as_posix())))
