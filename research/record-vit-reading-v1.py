"""Record actual root reading scopes; acquisition alone is never promoted to read."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def main():
    output=ROOT/'research/reading/multimodal-vit-primary-v1-ledger.json'
    if output.exists():raise RuntimeError('reading ledger already exists')
    manifest_path=ROOT/'research/manifests/multimodal-vit-primary-v1.json'
    manifest=json.loads(manifest_path.read_bytes())
    observations=[
        'Supervised image classification is the main training task; the patch analogy does not imply vocabulary token IDs.',
        'Data scale and inductive bias qualify the historical comparison; the related-work bibliography is not a record of reading those other papers.',
        'Figure1 separates the learned class vector from projected patches; actual class-token sequence and position table have N+1 entries.',
        'Equations1-4 use pre-LN residual blocks; changing image resolution requires a spatial position-table adaptation, not only a new sequence length.',
        'Table1 rounded family sizes omit configuration detail; patch size affects sequence length. Linear few-shot and fine-tuning metrics are distinct.',
        'Table2 L/16 VTAB76.28 is below BiT76.29 despite all-tasks wording; compute comparisons explicitly have training-protocol confounders.',
        'Figures3-5 use different protocols; subset analysis uses early stopping and best validation, while the compute plot is estimated pretraining work.',
        'Hybrid suffixes are total backbone downsampling ratios. Attention-distance observations do not by themselves establish causal feature use.',
        'Figure7 left is specifically L/32, not all patch projections; preliminary masked prediction is separate from the main supervised results.',
        'Reference entries include iGPT, DETR, contrastive methods and earlier small-patch work; reading this list is not reading their full papers.',
        'Reference metadata links training optimizers, convolutional baselines and language methods; no new execution or individual-paper completion inferred.',
        'The reference list includes both published and arXiv Axial-DeepLab entries; do not treat the two listings as two newly read studies.',
        'AppendixA defines per-head qkv and output projection; Table3 makes schedule, dropout and data conditions explicit.',
        'Transferred heads are replaced; masked-color experiments have their own corruption/target protocol. 512 colors implies three bits per RGB channel.',
        'Tables5 and6 need visual column reading because text extraction merges rows; H/14 values differ between the tables, so do not silently merge them.',
        'Optimizer comparison reports an average, not a win in every cell. Patch-size changes require separately counting projection and position parameters.',
        'Figure9 CLS/GAP comparison needs different learning rates. Table8 only establishes the tested B/16 positional-encoding ablation.',
        'Position-similarity patterns vary with hyperparameters; Figure11 attention distance averages128 examples, and is not a universal hard receptive field.',
        'Figure12 throughput takes peak over batches on TPUv3; largest batch and latency are separate quantities. Hardware speed is not determined only by FLOPs.',
        'Axial variants add another MLP, so row/column attention is not a cost-only substitution. Figure13 right axis is throughput; D.8 contains rollout.',
        'Figure14 gallery has128 input/map pairs labelled random selection; viewed as a gallery, not individually annotated or rescored for semantic correctness.',
        'Table9 rotated task headers require page-image reading; better mean VTAB score does not mean improvement on every task.'
    ]
    text_evidence=['100359']*4+['f89f94']*4+['bdf429']*4+['95bfb1']*4+['3f9793']*4+['6e96df']*2
    pages=[]
    for i,(text,png) in enumerate(zip(manifest['texts'],manifest['rendered_pages']),1):
        for row in [text['identity'],png['identity']]:
            got=identity(ROOT/row['path']);assert got['bytes']==row['bytes'] and got['sha256']==row['sha256']
        pages.append(dict(page=i,text=text['identity'],image=png['identity'],status='full_page_text_and_render_viewed',
                          text_evidence=text_evidence[i-1],image_evidence=f'functions image view explicitly labelled ViT v2 physical page {i}',observation=observations[i-1]))
    code_base=ROOT/'.references/multimodal-vit/primary-v1/code'
    code=[]
    for name,observation,evidence in [
        ('vit_jax/models.py','NHWC Conv with kernel=stride patch and VALID, learned positions, optional CLS, pre-LN residual encoder; docstring default sinusoid differs from actual initializer.','44d0dc'),
        ('vit_jax/checkpoint.py','Head replacement and CLS-preserving position resize; square-grid sqrt inference is not a general rectangular geometry contract.','452fce'),
        ('vit_jax/configs/models.py','Dimensions, depths, heads and dropout vary by named configuration; testing docstring is not the actual tiny config.','452fce'),
        ('vit_jax/models_test.py','Declares exact counts for224 RGB,1000 classes,no pre_logits; reads initialization tests only, no tests executed.','452fce'),
        ('README.md','Historical setup/results/Colab and Mixer descriptions read; commands, model weights, notebooks and figures not separately executed or acquired from README links.','278353'),
        ('LICENSE','Apache2.0 text read; preserve upstream attribution and mark modifications if code is later adapted.','278353'),
        ('vit_jax/requirements.txt','Exactly pins flax0.3.3; other lower-bound dependencies do not create a fully locked historical runtime.','0010b7')]:
        p=code_base/name;lines=len(p.read_text(encoding='utf-8').splitlines())
        code.append(dict(identity=identity(p),read_ranges=[[1,lines]],status='whole_selected_file_read',observation=observation,evidence=evidence,executed=False))
    adopted=[]
    for name,ranges,observation in [
        ('linear.py',[[1,286]],'Dense/DenseGeneral contraction axes and default bias; Conv uses spatial...,input,output kernel with channels-last inputs.'),
        ('attention.py',[[1,274]],'Per-head projection, sqrt(head_dim), row softmax and optional mask to -1e10; original ViT invocation has no mask/cache.'),
        ('normalization.py',[[140,192]],'LayerNorm last-axis statistics with epsilon1e-6, learned scale/bias, and E[x²]-E[x]² variance; alternative arithmetic not assumed bit-identical.')]:
        adopted.append(dict(identity=identity(ROOT/'.references/multimodal-vit/flax-0.3.3'/name),read_ranges=ranges,status='selected_source_ranges_read',observation=observation,evidence='21a7b1',executed=False))
    report=dict(date='2026-10-06',reader='root',status='paper_full_read_and_bounded_code_read',manifest=identity(manifest_path),
                paper_url='https://arxiv.org/pdf/2010.11929v2',paper=identity(ROOT/'.references/multimodal-vit/primary-v1/vit-v2.pdf'),
                pages=pages,figures=list(range(1,15)),tables=list(range(1,10)),all_references_and_appendices_read=True,
                extraction_limitations=['two rotated-text warnings','page15 merged table rows','rotated table9 task headers absent from extracted text'],
                visual_compensation='all22 page images viewed, including table columns and rotated labels; no claim of per-object semantic validation of gallery',
                code_commit=manifest['code_revision'],code_commit_selection=manifest['code_selection'],code=code,flax_version='0.3.3',flax_adopted_ranges=adopted,
                not_read_or_run=['referenced papers beyond the ViT paper itself','upstream notebooks','training/input-pipeline implementation','MLP-Mixer/ResNet implementation files','SciPy historical interpolation defaults','Flax source outside listed ranges'],
                numerical_arithmetic=identity(ROOT/'research/vit-parameter-arithmetic-v1.json'),
                real_models=0,upstream_code_execution=False,weights_downloaded=False,gpu_runs=0,new_unique_datawhale_full_reads=0)
    with output.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(ledger=identity(output),pages_read=len(pages),whole_code_and_docs=len(code),flax_lines=sum(b-a+1 for x in adopted for a,b in x['read_ranges'])),ensure_ascii=False))


if __name__=='__main__':main()
