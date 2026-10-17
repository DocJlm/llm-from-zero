"""Record observed reading scope for evaluation sources, not repository/model execution."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-image-diffusion/evaluation-v1'
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
entries=[]
ttur={5:'Page read including Adam-discussion tail, but adopted only experiment performance-measure introduction. IS omits real-reference statistics; not a full TTUR convergence reading.',6:'Figure3 distortion examples and Gaussian mean/covariance feature distance read. Moment matching is an approximation; finite moments do not characterize all feature distributions. Selected-model stopping protocol also read.',7:'pool3 feature mean/covariance,50000generated images,8image-training repeats and min/max ranges read; these are author protocol, not this book runs. Figure4 toy GAN training seen but not adopted.'}
clean=[
 'Figure1 resizing circle: fixed vs adaptive prefilter bandwidth, artifact differences; claims tied to tested old library versions, not every current PyTorch operation.',
 'Figure2 prefilter width grows with downsampling ratio. Training-image resize and evaluator resize change different objects. JPEG can change statistics despite similar appearance.',
 'Figure3 full pipeline reviewed visually. Lower Gaussian label is estimated mean/covariance; two unmatched UTF16 units in Poppler text are not copied. Training resize, image quantization and metric resize are separate.',
 'FID Gaussian formula and Figure4 down/up reconstruction. Formula is matrix square root, not elementwise sqrt; resizing can upsample or downsample and downsampling is this investigation focus.',
 'Figure5 feature maps change under resizing. Valid adjacent surrogate pairs combined for reading; original page labels visually checked. Lower-level pixel artifacts propagate into learned features.',
 'Figure6 JPEG quality100 remains lossy; PNG lossless storage does not reverse prior float-to8bit loss. Author exampleFFHQ JPEG75FID20.96 refers to image sets, not the single illustrated face.',
 'Tables1-3 compare asymmetric evaluation resize, matching resize on both sides, and changed training distribution. Clean pipeline can yield higher FID; lower score under altered pipeline is not generator improvement.',
 'Figures7-9 compression, LSUN-JPEG87 score4.00->3.48, and model/checkpoint ordering changes. Treat values as historical author observations; do not optimize unreported JPEG quality to win metric.',
 'Recommendations call for consistent antialiasing and full preprocessing specification; source also acknowledges quantization/compression. First bibliography portion read, not referenced works.',
 'Bibliography18-51 read; FID, improved precision/recall and perceptual metric works are references, not newly fully read papers.',
 'Bibliography52-82 read; historical library/tool versions appear, so do not turn old defaults into current universal behavior.',
 'Final bibliography83-85 read; no new method claims or additional reference-work completion.',
 'Appendix filter kernels and Figure10 reviewed. Adaptive normalization uses ratio-dependent taps; ideal sinc has infinite support. Bicubic boundary equalities omitted in printed cases, not copied as production formula.',
 'Figure11 JPEG lossy stages and historical versionsPIL8.0.1/TF2.0/PyTorch1.9 etc. Text says200 downsampled5x to400, inconsistent with Figure12; actual intended40x40 verified next page.',
 'Figure12 original page shows200x200->40x40 and concentric-circle aliasing. Area filtering has weaker suppression than the compared adaptive filters; not a theorem all resizing is identical.'
]
bias=[
 'Bias depends on generator and sample count; identicalN does not cancel model-dependent bias. Read strong author rhetoric but chapter will not infer all finite comparisons meaningless.',
 'DefinitionFID and IS; reference real statistics treated fixed in this analysis. Delta-method expansion requires smoothness/appropriate asymptotic regime; finite sample averages need not remain unbiased after nonlinear mapping.',
 'FID infinity extrapolates in1/N and higher-order residual can remain. QMC discrepancy depends on dimension. Printed IS derivation has normalization/expectation ambiguities; not adopted as a proof of all IS bias claims.',
 'ICDF/Box-Muller and GAN sampling methods read. Entropy is called convex then concave; do not copy that sentence. Exponent monotonicity alone does not preserve expectation-bias sign, so IS extension not adopted.',
 'Figures2-3 actual generator-dependent slopes and ranking crossings seen. Maintext resampling says withreplacement; appendix shuffle-prefix is different, preserve distinction if implementing extrapolation.',
 'Table1 and Figure4:50evaluation repeats, finite100k prediction,5k minimum in author setup. SobolBM BigGANstd.0576 exceedsnormal.0564, so not universal always improvement. FID infinity lacks exact groundtruth here.',
 'Figures5-9: error bars are evaluation standard deviations over50runs, not independent model-training uncertainty. Extrapolation100k evidence does not prove exact infinite-sample unbiasedness.',
 'Figure10 uses12separately trainedDCGANs per sampler and50evaluations each. Authors distinguish moderate training findings/future work; no SobolGAN experiment added to this chapter.',
 'References1-34 read, includingQMC, FID and MMD; listed references do not add full-paper counts.',
 'References35-42 read; no underlying cited-code or dataset inspection implied.',
 'Algorithm1 stores generated activations, shuffles and takes prefixes, regresses on1/N tointercept0. Reference moments remain fixed, and reused-pool estimates are dependent; not allreal+generated population limits.',
 '52-line printed sampler listing read, not executed; missing torchimport in snippet, cache refill discards remaining points if insufficient. ModernBoTorch API compatibility not established or adopted.'
]
def page(source,n,tool,observation):
    entries.append({'kind':'paper_page','source':source,'page':n,'status':'text_and_original_image_read','text':ident(BASE/source/f'paper/page-{n:02}.txt'),'image':ident(BASE/source/f'paper/page-{n:02}.png'),'tool':tool,'observations':observation})
for n,obs in ttur.items():page('ttur',n,'59c2cb',obs)
for n,obs in enumerate(clean,1):page('clean',n,'bd762f' if n<=4 else '8798cb' if n<=8 else 'ed5252' if n<=12 else '598166',obs)
for n,obs in enumerate(bias,1):page('bias',n,'b797ee' if n<=4 else 'bab476' if n<=8 else 'b25a95',obs)
files=[
 ('ttur/code/README.md',None,'e44480','pool3/2048 definition and source links. Rank warning does not prove mathematical PSD square root undefined; minimum10000/underestimate direction not adopted as a universal rule.'),
 ('ttur/code/fid.py',None,'e44480','334lines:matrix sqrt and np.cov; array route drops lastpartialbatch. File route floor+1 makes extra emptybatch when divisible, and reshapes by fixedbatchsize even forshortlastbatch. Static findings, noTFexecution. Imprecise range/TFnamespace compatibility not assumed.'),
 ('ttur/code/LICENSE',[[1,12]],'c3ae13','Apache2 header and opening definitions read;201line license not fully read. No code vendoring.'),
 ('clean/code/LICENSE',None,'03eb50','Full21line MIT2021 GauravParmar license; no upstream implementation copied into booklabs.'),
 ('clean/code/setup.py',None,'03eb50','Version0.1.35, unpinned dependency ranges plus GitCLIP dependency; classifier saysBSD while LICENSE saysMIT, preserveactualLICENSE. No package installation or version-environment claim.'),
 ('clean/code/cleanfid/fid.py',[[1,344],[507,570],[576,602],[645,724],[896,1063]],'6dde87/d1d9a5','683/1063lines:folderDataLoader drop_lastFalse, concatenate features then globalmean/cov, fid_from_feats, reference andcustomstats routes. compute_fid folderroute does not use num_gen as a folder limit. sqrtm imaginaryguard commented out; stripping imaginarypart is not proof ofvalidPSD. KIDkernel removesdiagonal and mayhave negativefiniteestimate. Generator andcompute_kid implementation portions remainunread.'),
 ('clean/code/cleanfid/resize.py',None,'03eb50','125lines:clean uses PILfloatperchannel bicubic299 withoutrequantization, clips0-255; legacyTF noexternalresize, legacyPyTorch F.interpolate bilinear. Names alone insufficient to match operations.'),
 ('clean/code/cleanfid/features.py',None,'03eb50','122lines:cleanTorchScript resize_insideFalse, legacyTF true, legacyPyTorch separateextractor. Statsfilename bindsname/mode/model/split/resolution but no automatic datahashverification. Constructor maydownloadweights, not invoked.'),
 ('clean/code/cleanfid/inception_torchscript.py',None,'03eb50','55lines:2048features, cleanassert299square, normalization(x-128)/128, optionalinsideResize. Not torchvisionImageNetdefaultpreprocess; underlyingTorchScriptweights notdownloadedorread.'),
 ('clean/code/cleanfid/downloads_helper.py',None,'c3ae13','75lines:downloads onmissingweight/statscache; localexistence checkisnotSHAvalidation. GoogleDrivehelper also readbut notinvoked/adopted.'),
 ('clean/code/cleanfid/utils.py',None,'c3ae13','62lines:folderimageconvertRGB, npy pathdifferent; ToTensor rescalesuint8 back255 whilefloat32retainsrange. Customtransformbeforeresize. dtype/shape/nonfiniteguards must be explicit in labdesign.'),
 ('clean/code/cleanfid/wrappers.py',None,'c3ae13','98lines:collects allbatchfeatures thenoneglobalFID, resetneededacrossruns. Tensorroute convertsCPU arrays, not streamingmoments; no claimautomaticinputvalidation or exactruntime. CLIPbranchsource notfollowed.')
]
for rel,ranges,tool,obs in files:
    p=BASE/rel;n=len(p.read_text(encoding='utf-8').splitlines());ranges=ranges or [[1,n]]
    entries.append({'kind':'code_or_support_file','source':ident(p),'total_lines':n,'ranges_inclusive':ranges,'lines_read':sum(b-a+1 for a,b in ranges),'status':'full_static_read' if ranges==[[1,n]] else 'partial_static_read','tool':tool,'observations':obs})
full=[r for r in entries if r['kind']=='code_or_support_file' and r['status']=='full_static_read'];partial=[r for r in entries if r['kind']=='code_or_support_file' and r['status']=='partial_static_read']
out=ROOT/'research/reading/multimodal-image-diffusion-evaluation-v1-ledger.json';assert not out.exists()
data={'date':'2026-10-17','reader':'root','scope':'Evaluation definitions/protocols only; reading is not blanket technical endorsement or model/metric execution','paper_scope':{'ttur':{'read_pages':[5,6,7],'total_pages':12,'status':'partial','supplement':'not_acquired_or_read'},'clean':{'read_pages':list(range(1,16)),'total_pages':15,'status':'full_text_and_images','figures':12,'tables':3},'bias':{'read_pages':list(range(1,13)),'total_pages':12,'status':'full_text_and_images','figures':10,'tables':1,'appendix_algorithm':1,'printed_listing_lines':52}},'new_full_paper_works':2,'new_partial_paper_works':1,'full_code_or_support_files':len(full),'partial_code_or_support_files':len(partial),'full_file_lines':sum(r['lines_read'] for r in full),'partial_file_lines':sum(r['lines_read'] for r in partial),'new_Datawhale_full_readings':0,'upstream_imports_or_execution':False,'acquisition_manifest':ident(ROOT/'research/manifests/multimodal-image-diffusion-evaluation-v1.json'),'entries':entries,'not_read':['TTURpaper1-4/8-12 andsupplement','remainingCleanFIDfid.py ranges','CleanFIDinception_pytorch.py/clip_features.py andunderlyingTorchScriptgraph','linkedworkfulltexts nototherwiseidentified']}
out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:data[k] for k in ['new_full_paper_works','new_partial_paper_works','full_code_or_support_files','partial_code_or_support_files','full_file_lines','partial_file_lines']}))
