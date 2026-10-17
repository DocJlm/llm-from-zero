"""Record only the primary pages and selected files actually read in this turn."""
from pathlib import Path
import json,hashlib

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-image-diffusion/ddim-v1'
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

page_notes=[
 'Abstract and historical motivation. 10x-50x wall time is author experimental context, not a present hardware guarantee; original source date retained.',
 'Figure1 contrasts Markov and x0-conditioned joint. Paper alpha is this chapter bar_alpha. Printed Eq2 inequality points the wrong way for a lower bound; use Jensen-derived ELBO<=loglikelihood.',
 'Eq4 marginal alone determines denoising-pair distribution; Eq6-8 construct different joints. Eq7 square root requires sigma squared<=1-alpha_previous; not any unrestricted nonnegative sigma.',
 'Theorem1 concerns positive variances and weighted loss. The optimum-independence paragraph explicitly assumes parameters unshared across time; actual shared U-Net is not covered by that idealization.',
 'Eq12 has predicted-clean, remaining-noise-direction, fresh-noise parts. eta0 is deterministic conditional on initial latent; footnote5 excludes sigma0 from positive-variance theorem. Figure2 drops intermediate nodes.',
 'Eq13-15 use rescaled x and noise-to-signal coordinate; same limiting ODE does not imply identical coarse Euler steps. Eq16 eta1 posterior variance differs from larger-variance variant.',
 'Table1 and Figure3 read visually: CIFAR eta0 1000-step4.04 vs large-variance DDPM3.17, 10-step13.36 vs367.43; not universal DDIM superiority, not current measured FIDs.',
 'Figures4-6: actual author50k-image/2080Ti time axes, same-initial-latent visual consistency and interpolations. Similar coarse content is empirical, not pixel equality or guaranteed injectivity.',
 'Table2 reconstruction is per-dimension MSE scaled0-1 on CIFAR test; errors nonzero and rounded. Footnotes permit all-noise DDPM interpolation, and note same-dimensional latent is not compression.',
 'Discussion separates future discrete/ODE refinements from completed experiments. Acknowledgements and first reference entries read; cited works are not automatically read papers.',
 'Reference list read, including score matching, originalDDPM, ODE and U-Net sources; no claim of full reading of these referenced works.',
 'Remaining references read, including concurrent SDE and Vincent; distinguish Jiaming Song DDIM author from Yang Song score/SDE author.',
 'AppendixA categorical mixture coefficients must be nonnegative and sum1; empirical discrete experiments explicitly future work. Lemma1 uses backward induction over Gaussian conditional moments.',
 'Lemma moments cancel correctly. Theorem proof Eq30 omits square of coefficient multiplying clean estimate; Eq32-35 also cannot be adopted as printed. Re-derive mean coefficient and noise weight; preserve theorem structure, not printed coefficient.',
 'ODE proof rescales x by sqrt(alpha), noise coordinate sqrt((1-alpha)/alpha), and applies chain rule. Last-line x(t) on RHS appears a variable typo; do not copy it as data definition.',
 'Optimal noise conditional mean yields VE score under rescaling. ContinuousODE relation does not prove finite exact inversion. C1 includes chain/star construction; extended joint expression not copied as a verified normalized density.',
 'Eq56 predictor input printed as next state would be circular; adopted sampler code uses current state. C2 explicitly maps DDIMalpha to DDPMbar_alpha; several variance/log notation slips require own definitions.',
 'Eq66 agrees with DDPM noise-weight formula under fixed covariance and omitted parameter-independent constant. D1 uses original pretrained CIFAR/LSUN and newly trained CelebA; D2 quadratic vs linear selection is dataset-specific.',
 'Figure7 actual panels reviewed. D3 larger-variance variant retains eta1 deterministic terms and changes fresh-noise coefficient only. D5 spherical interpolation is not a Gaussian-law preservation theorem.',
 'Figures8-10 reviewed: CelebA 1000DDPM/1000DDIM/100DDIM, same-latent20/50/100/1000 comparison, Church100-step two methods. These are author-selected illustrative panels, not present experiments.',
 'Figures11-12 grids reviewed: faces and bedrooms vary between endpoint latents; local artifacts remain and visual continuity is not exact invertibility or complete distribution coverage.',
 'Figure13 church interpolation grid reviewed; some samples contain source-like watermark patterns. Illustration does not establish novelty, provenance, or absence of training-data copying.'
]
entries=[]
for page,obs in enumerate(page_notes,1):
    tool='603852' if page<=4 else '91ec99' if page<=8 else 'ec8526' if page<=12 else '556f4b' if page<=16 else 'f6bd3e'
    entries.append({'kind':'paper_page','page':page,'state':'text_and_original_page_image_read','text':ident(BASE/f'paper/page-{page:02}.txt'),'image':ident(BASE/f'paper/page-{page:02}.png'),'text_tool':tool,'image_tool':'cda466' if page>=20 else tool,'observations':obs})
code_notes={
 'README.md':('cda466','119-line README fully read. PyTorch1.6 historical tested claim, not present compatibility. Interpolation label says inpainting but actual function is latent slerp; external links/video not read here.'),
 'LICENSE':('cda466','MIT2020 Jiaming Song,21lines full; source remains snapshot, no implementation vendoring this turn.'),
 'configs/cifar10.yml':('cda466','50lines full: scaled[-1,1], no dequant, flip,dropout.1,EMA.9999,1000linear beta1e-4..02,Adam2e-4,batch128. Declared n_iters/validation_freq do not prove runner enforces them.'),
 'functions/__init__.py':('cda466','15lines full: Adam beta2.999 and configurable beta1/eps; no warmup scheduler here. RMSProp and SGD branches not adopted in chapter design.'),
 'functions/denoising.py':('cda466','67lines full: sentinel-1 cumulative alpha1, current-state model input, generalized no clip vs ddpm clip, hard-codedCUDA, all trajectories copied toCPU, randn called even eta0, larger variance beta_eff.'),
 'functions/losses.py':('cda466','20lines full: sum all CHW then meanB; differs byD from originalDDPM meanflat. Float time passed to model; no learnedvariance or other loss registered.'),
 'models/ema.py':('cda466','49lines full: register clone, poststep shadow=(1-mu)param+mu*shadow; only requires_grad params. ema copies into active module; keep training raw weights separate. State lacks mu metadata.'),
 'runners/diffusion.py':('b7befc','384lines full: paired/time correlated sampling, Adam update thenEMA, checkpoint raw/optimizer/epoch/step/EMA but notRNG or dataloader cursor. n_iters/validation_freq unused, test pass; clip exceptions swallowed. uniform requested333 gives334calls; output batching floors50000/64 to49984; seq stores predictedx0, not xt; sample calls eval().'),
 'main.py':('c97db2','232lines full: seeds torch/numpy/CUDA but benchmarkTrue; parser --ni may delete old result directories; runner exception logged then return0, so process code alone not pass evidence. No execution of this entrypoint.'),
 'datasets/__init__.py':('c97db2','215lines full: CIFAR trainflip/testnoflip, downloadTrue, rescale2X-1. Dequant and logit branches separate; rescale/logit bothtrue would select different inverse order. FFHQ test reuses source transform, but not adopted. Other custom dataset implementations not read.'),
 'functions/ckpt_util.py':('c97db2','72lines full: use_pretrained resolves ema_cifar10 model790000 name, downloads on missing/cachecheck, MD5 afterdownload, default path from author machine. No URLs fetched or model weights read; no availability guarantee.')
}
for name,(tool,obs) in code_notes.items():
    p=BASE/'code'/name;n=len(p.read_text(encoding='utf-8').splitlines())
    entries.append({'kind':'code_or_support_file','file':name,'state':'full_static_read','lines':n,'range_inclusive':[1,n],'source':ident(p),'tool':tool,'observations':obs})
assert len(entries)==33
out=ROOT/'research/reading/multimodal-image-diffusion-ddim-v1-ledger.json';assert not out.exists()
ledger={'date':'2026-10-17','reader':'root','paper':'arXiv2010.02502v4','paper_pages_text_and_image_read':22,'figures_viewed':13,'tables_viewed':3,'equations_numbered':67,'full_code_or_support_files':11,'code_or_support_lines_read':sum(x['lines'] for x in entries if 'lines' in x),'new_unique_Datawhale_full_readings':0,'upstream_executed':False,'acquisition_manifest':ident(ROOT/'research/manifests/multimodal-image-diffusion-ddim-v1.json'),'entries':entries,'not_read_or_acquired_as_full_repositories':['DDIM models/diffusion.py','custom dataset implementations','external linked notebooks, videos, libraries and pretrained weights'],'technical_adoption':'Reading all pages does not certify every printed derivation. Adopted sampling and loss claims have independent algebra notes and finite arithmetic; C1 extended-joint notation not adopted as a proved density.'}
out.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'pages':22,'figures':13,'tables':3,'files':11,'lines':ledger['code_or_support_lines_read'],'entries':33}))
