# 混元2.5依赖采用范围阅读与原创实验协议v1

本批三篇均为部分阅读。2.5旧全文记录沿用，0重复全文信用；无新Datawhale信用。下载、提取、渲染均不自动计已读。

| 来源 | 文本实际阅读页 | 原页图像实际看过 | 未读范围 |
|---|---|---|---|
| romantex-v1 / 2503.19011v1 | [3, 4, 5, 6, 7, 8, 11] | [4, 5, 6, 7, 11] | [1, 2, 9, 10] |
| materialmvp-v2 / 2503.10289v2 | [3, 4, 5, 6, 7, 8] | [3, 4, 5, 6, 7, 8] | [1, 2, 9, 10, 11, 12] |
| flashvdm-v2 / 2503.16302v2 | [3, 4, 5, 6, 7, 8, 9, 10, 11, 12] | [3, 4, 5, 6, 8, 10, 11, 12] | [1, 2, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22] |

23文本页、19图页。FlashVDM7/9页已渲染但未看图；摘录中提及的后续图18–26也没有阅读信用。
glTF复用前批固定HTML，新读3.4坐标/单位段及B.3示例/限制；不计标准全文。MaterialMVP v2晚于2.5，v1未读；不倒填版本细节。

## 逐页观察

### romantex-v1

- 第3页：Method starts from image-conditioned multiview diffusion; frozen reference network supplies K/V; normal/CCM geometry and separate reference/multiview attention. Related-work coverage on this page is read, not the cited papers.
- 第4页：Figure2 original viewed: t0 reference, t generation, parallel reference/self/multiview attention, RoPE on geometry-linked multiview branch. Eq3 rotation distinct from generic additive positional-bias Eq2.
- 第5页：CCM is downsampled and quantized at UNet resolutions without VAE for correspondence path. Parallel SA frozen/MVA+RefA trained; dropout MVA via lambda_mv=0. Original Eq4 and8c additive notation conflicts with rotation prose; Eq6 has no relation sign and does not establish monotonic spatial decay. RoPE depends on content and oscillatory relative angles; do not repeat guaranteed identical-region maximum.
- 第6页：Original Eq9 has unit coefficients, algebraically telescopes to fully conditioned estimate; Eq10 projection expression lacks a complete normalized projection specification. Do not silently repair and attribute to authors. Geometry/reference/MVA independently dropped with probability.1;6train/6-12inference views,SD2ZeroSNR,AdamW5e-5,2000warmup,author228GPUdays; no local cost claim.
- 第7页：Original tables: CLIP-T .308 belowText2tex .318;CLIP-I .891 belowPaint3D-IPA .998. Text claims of best image fidelity need column-specific reading. User study50handcrafted+100generated geometries; four preference dimensions, not task accuracy. Rendered comparison shows multipleviews but not full mesh validation.
- 第8页：3technicalartists25nonexperts each30randomsets. Fig5 component ablations described in text only, not separately visually inspected this page. Conclusion explicitly retains baked-in-lighting problem and future PBR work; do not call RomanTex a complete PBR solver.
- 第11页：Original table4 duplicates w/o3D-awareRoPE labels for.123/.119, so cannot assign lastrow towithRoPE without correction source. Eq11 maskedUV error uses totalviewcount normalization; missing observations require explicit per-pixel valid count in original lab. Eq12 inspected: axis-wise sin/cos rotation construction; no proof of monotonic similarity decay. Supplemental references/metrics on page read, other reference pages not read.

### materialmvp-v2

- 第3页：Figure2original: geometrynormal/position encoded thenconcatnoise; reference t0; MCAA albedo reference result routes toboth channels, other self/cross modules separate. Dualprompt consistency training compares two outputs against commonmaterial. Only selectedrelatedwork text read.
- 第4页：312 reference candidates stated, but enumerated 3 fixed elevations*24 azimuths*3 HDR +24 random-elevation poses*1 pointlight yields240. No extra lights invented; unresolved count recorded. Reference1 pointlight probability.4;reference2 sameor±15degazimuth,otherpose/light variations allowed. Loss oneprediction PBR pluspairL2,lambda.1,not2.1code.15/twoaverages.
- 第5页：Eq3albedoquery/refK/refV givesreferenceattention;Eq4adds SAME resultingtensor toMR residual, not2.5separateV+MLP. Twoindependent16x1024materialembeddings. Originaltable1 correctlymapped,176evalobjects/70kassets stated;SD2.1ZeroSNR5e-5,180GPUdays author-only. Comparisons use mixedtext/imageconditions.
- 第6页：OriginalFig4textconditions hamburger/nightingale/walllamp;Fig5image armoredfigure/cup/Ganesha withfrontback pairs. Selectedvisuals showpatternalignment but do not establishmaterialgroundtruth or all-view success.
- 第7页：OriginalFig6samebunny/teapot withdifferentmaterials;Fig7helmetandspaceshipfiveenvironmentlights. Distinguish fixedassetundernewlights from retrainedorregeneratedmaterial. Qualitativephysicalaccuracy language not opticalmeasurement. Ablationsection starts here, continuesp8.
- 第8页：OriginalFig8one-stagevsSuperMat,consistencylossλ0, MCAA vsstandardsharing. Text admitsblankMRcanalsoavoidartifacts; hence absenceofblur alonecannotvalidatePBR. One-stagecomparison qualitative doesnot proveuniversalsuperiority. Conclusion read; bibliography not read.

### flashvdm-v2

- 第3页：Fourstages imageencoding/diffusionsampling/VAEvolumedecoding/surfaceextraction. OriginalFig3separatesrepeatedDiT fromgridquerycrossattention. Authorbaseline75.8%decode23.9%sampling, notportableprofile; FP8/compileengineeringalsoaffectspeed. ApplyingtoHunyuan3D2Turbo not2.5recipe.
- 第4页：OriginalFig4thinfeatures canliebetween same-signcoarsepoints; addnear-surface tSDF anddilation. Three decoder levers:querycount/KVcount/perquerynetwork. Fig5H20singlecase has .968total and .377decode, distinctfromtableaverages1.041/.491. Eq1notation f overloadsvalue/sign/intersectionindicator; treatalgorithmconceptually, notcopyasrunnableproof.
- 第5页：Originalhistograms70800regions250cases:localqueriesoftenattendsmalltokensets, differentregionsdifferentsets. AdaptiveKVselectfromsamplequeries meanorunionTopN;localspatialgroups thenpacktorecoverGPUutilization. EfficientdecoderchangeswidthMLP/norm, requiresfinetuning;KVselectionitselftrainingfree.
- 第6页：OriginalFig8guidancedistillthenstepdistillthenadversarialfinetune;targetEMA,Huber,multiphase,latentdiscriminator. Table1original1024V-IoU93.60->91.90 (1.70percentagepoints) and3072 96.11->95.55(.56pp); blanketless1%prose notallrows. 1024/3072 arelatenttokenlengths, notcubegridresolution. Eq3critic signconvention canassignlowerreal/higherfake; generatorobjective notseparatelyspecifiedhere, do notinventcompleteGANtrainingimplementation.
- 第7页：Reconstructiontimemeasuredvolumegrid380;paragraphcalls1024/3072resolutions butpipelinecontextidentifiestokenlengths. GenerationULIP/Uni3Dassessimageshapealignment, notreconstructionIoU. Fig10renderednotviewed; noimagecredit.
- 第8页：Originaltable2Hunyuan3D2 34.85s->1.041s,ULIP .1303->.1260/Uni .3151->.3095;45x appliesdecoding22.33/.491,notalltasks. Table3hierarchy22.33->2.322,efficient.731,KV.491;smallIoUchanges. Fig12original5stepbasefailsvsdistilled, noGD/noEMA/noADVcontrols. Fig13winvsSPAR3D andcomparablevsH2 aredifferentquestions, cannotmergeranking.
- 第9页：Conclusion restatesbothdecoderanddiffusionacceleration,45xreconstruction32xgeneration. No newexperimentcredit; pageonlytextread/renderednotviewed.
- 第10页：AppendixAencoderfrozen,8SA+1CAdecoderfinetunedSAandCA;300k/800ksteps. Distillbatch256:guidance20k wU[2,8]learningrate1e-6;5phase20k then1phase8k;EMA.999;ADV5k. AppendixBnearabs-tSDFthreshold.95,iso0,3kernel dilation,omitlastFindNear/Expandtwice. Algorithm1i=1to len(R) indexingboundary requiresimplementationdecision. OriginalFig14shows missingfanstruts withoutnear+dilate.
- 第11页：OriginalFig15same-regiondifferentcases activatedtokensdiffer;Fig16acrossallregions almostall3072used, so localitynotgloballydiscardabletokens. Fig17smaller16^3subvolumes allow512tokens withbetterIoU than4^3. Algorithm2containsKhatbeforedefinitionandMean shape mismatch; noverbatimimplementation. Packingmultiplelocalgroups mustpreserveseparateKVsets, notturnglobalattention.
- 第12页：AppendixDdiscussionfivephasesvsonephaseinferencegap;2/3stepsonlyrough/simpleobjects. Limitationsindexing/memoryoverhead,casccadeerrors,multistagecomplexity,shiftedbottleneck. Figs18-26 merelyreferenced andnotread/viewed; no credit for them.

## 采用与保留问题

2.5独立带读见../hunyuan-3d25-adoption-v1/candidates/paper-hunyuan3d25.md；原创实验协议见../hunyuan-3d25-adoption-v1/experiment-design.md。
RomanTex公式/表格疑点不改写成作者已经验证的结论；MaterialMVP候选参考计数312与已读枚举240不强行补齐；FlashVDM“少于1%”不覆盖1024行。
15项原创新算术/反例检查为NumPy FP64，0神经前向/梯度/优化更新。BRDF有限点检查不证明普遍能量守恒或已完成渲染器。
实验协议v1已具体定义，但没有实验代码/数据/训练结果或新Lab编号。正式页数349+7不变；后续按adoption-next.md实现、验证、集成。
