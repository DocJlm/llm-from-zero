from pathlib import Path
import hashlib,json,re

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,obj):(D/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
acquisitions=[]
for n in ['initial-acquisition.json','pinned-acquisition.json','github-head-acquisition.json','media-tree-acquisition.json','github-files-acquisition.json']:
    rows=json.loads((D/n).read_bytes())
    for x in rows:
        assert x['status']==200 and sha(R/x['path'])==x['sha256']
        acquisitions.append({**x,'acquisition_record':n})
assert len({x['path'] for x in acquisitions})==len(acquisitions)

notes={
'm21/release-image-03.PNG':('partial_visual','Read bars; transparent background obscures black labels in viewer. Label/full-chart credit withheld; separate HF chart inspected.'),
'm21/release-image-10.png':('visual_read','SWE74/69.4,Multi49.4/36.2,Multilingual72.5/56.5,Terminal47.9/30. Other models outperform M2.1 on some tasks.'),
'm21/release-image-11.png':('visual_read','Droid71.3 and mini-swe67; SWT69.3,SWE-Perf3.1,SWE-Review8.9,OctoCodingbench26.1. Do not substitute OctoBench ISR18.2/CSR83.9 from January blog.'),
'm21/release-image-12.PNG':('partial_visual','Six VIBE-domain bar sets visible; transparent black labels obscured. Separate adjacent table read; this raster not credited fully legible.'),
'm21/release-image-13.png':('visual_read','VIBE average88.6 vs67.5; Opus4.5 average90.7 and backend98 exceeds M2.1. Domain gains do not mean across-model leadership.'),
'm21/release-image-14.png':('visual_read','Release M2.1 AIME81,GPQA81,HLE22,LCB78,SciCode39 vs fixedHF83,83,22.2,81,41. Preserve incompatible snapshots; IF70<old72 and Telecom87 tied.'),
'm21/hf/figures/bench.jpg':('visual_read','Ten panels selectively compare models; M2.1 core values match its main claims. VIBE DeepSeek76.4 appears here; release tables have different comparison roster. No common-setting inference.'),
'm25/hf/figures/bench_1.png':('visual_read','Coding:80.2,55.4,51.7,51.3,74.1,54.2. M2.1 Multi47.2/Multilingual71.9 differ from earlier49.4/72.5; experimental cause unknown.'),
'm25/hf/figures/bench_2.png':('visual_read','Dark coding variant visually agrees with bench_1 core six scores; this is a separately viewed asset, not byte-identical.'),
'm25/hf/figures/bench_3.png':('visual_read','VIBE-Pro four subsets36.9/81.4/50.6/47.9; different subset successes, cannot compare to old VIBE88.6 as one scale.'),
'm25/hf/figures/bench_4.png':('visual_read','Dark four-subset chart visually agrees with bench_3; no additional benchmark run credit.'),
'm25/hf/figures/bench_5.png':('visual_read','Light search figure Browse75.1,BFCL76.8,Telecom97.8; first differs from release/general overview76.3.'),
'm25/hf/figures/bench_6.png':('visual_read','Dark search figure Browse72,BFCL78.1,Telecom97.2 and M2.1 Telecom85; differs from light75.1/76.8/97.8 and87. Not merely palette conversion.'),
'm25/hf/figures/bench_7.png':('visual_read','GDPval-MM59,MEWC74.4,Finance21.6, different tasks and judge/score denominators, not financial advice or general accuracy.'),
'm25/hf/figures/bench_8.png':('visual_read','Dark office figure core values match bench_7; visual correspondence only.'),
'm25/hf/figures/bench_10.png':('visual_read','Historical SWE trend M1 56,M2 69.4,M2.1 74,M2.5 80.2; footnote explicitly says official announcements and scaffolds may vary.'),
'm25/hf/figures/bench_11.png':('visual_read','Dark overview Browse76.3/BFCL76.8; conflicts with dark detailed bench_6. Selective eight-panel summary not all general benchmarks.'),
'm25/hf/figures/bench_12.png':('visual_read','Light overview Browse76.3,MEWC74.4,GDPval59; agrees dark overview, differs detailed lightBrowse75.1.'),
'm25/hf/figures/rl_1.png':('visual_read','Black/white-box agent via gateway,data pool completion/reward,rollout/training engines and weight sync. Architecture diagram contains no timing evidence.'),
'm25/hf/figures/rl_2.png':('visual_read','CISPO clipped ratio under stop-gradient; summed output-length normalization; speed+performance reward-to-go minus baseline, no gamma shown. Not automatically identical to later report equation.'),
'm25/release-image-02.png':('visual_read','Release overview Browse76.3/BFCL76.8/office59; agrees HFoverview, not detailed HFsearch variants.'),
'm25/release-image-03.png':('visual_read','Six coding scores agree inspected HFbench_1; cross-release M2.1 comparator changes retained.'),
'm25/release-image-04.png':('visual_read','Four VIBE-Pro subsets agree inspected HFbench_3; olderVIBE not same benchmark.'),
'm25/release-image-05.png':('visual_read','Release searchBrowse76.3 vs HFdetail light75.1/dark72; BFCL76.8,Telecom97.8. Retain conflict without guessing update order.'),
'm25/release-image-06.png':('visual_read','Office59/74.4/21.6 agrees HFoffice; GDPval-MM pairwise trajectory judge, not all-task pass probability.'),
'm25/release-image-07.png':('visual_read','Historical cross-family SWE lines repeat varying-scaffold footnote; not same controlled benchmark across dates.'),
'm25/release-image-08.png':('visual_read','Forge gateway/data pool/black-white-box architecture; no own speed claim.'),
'm25/release-image-09.png':('visual_read','Three CISPO expressions legible; ratio clipped0 to1+epsilon,stop-gradient,total-output normalization,undiscounted illustrated advantage. Later discounted equation is separate source.'),
'm25/release-image-10.png':('visual_read','Six general benchmarks: HLE19.4<22.2 and IF70=70; AIME86.3,GPQA85.2,Sci44.4,AALCR69.5. Not monotonic universal gain.'),
'm27/hf/figures/agent_harness.png':('visual_read','Human configuration/review/decisions remain; skills,memory,guardrails,evaluation modules; experimental loop includes human+AI steps. Labels commands not executed.'),
'm27/hf/figures/benchmark_overview.png':('visual_read','GDPval-AA bar50 is not textElo1495; no automatic percent interpretation. MLE66.6 vs M2.5 51.5,MMClaw62.7 vs57.6; not97%skill compliance.'),
'm27/hf/figures/mle_bench.png':('visual_read','Any-medal blue differs CV-selected red; medal categories can change as solutions improve. Timeaxis maximum cumulative effective runtime extends beyond24h; relation to24htrial budget unresolved.'),
'm27/release-image-02.jpg':('visual_read','Eight panels match HFoverview visually, including GDPval-AA50 notElo1495; separate raster not byte-identical.'),
'm27/release-image-03.png':('visual_read','Human-steered experiment workflow matches HFharness; oneengineer/fourdays/0humancode is author annotation, not audited labor measure.'),
'm27/release-image-04.png':('visual_read','Same visualMLE pattern asHF: blue any-medal above redCV-selected; x reaches beyond24. No invented exact trace digitization.'),
}
media=[]
for x in acquisitions:
    if x.get('mime','').startswith('image/'):
        rel=Path(x['path']).relative_to(C.relative_to(R)).as_posix()
        state,note=notes.get(rel,('not_viewed','Release hero/promo asset downloaded, no technical reading credit.'))
        media.append({'path':x['path'],'url':x['url'],'sha256':x['sha256'],'state':state,'observation':note})
assert len(media)==38 and len(notes)==35
assert sum(x['state']=='partial_visual' for x in media)==2
write('media-reading.json',{'downloaded_static':38,'actually_opened':35,'fully_legible_technical':33,'partial_visual':2,'not_viewed':3,'excluded_demo_video_GIF':'Not watched; video placeholders/custom players mean tag extraction is not a complete video inventory. No demo evidence adopted.','files':media})

release_notes={
'm21':'141 extracted article lines read, including appendices/testimonials/demo descriptions. Multi-language/nativeapps/constraints; textweb observations do not establish vision; Terminal timeout removed; Browse retention differsM25; promotional demos not watched.',
'm25':'58 article lines read including eval appendix. DistinctVIBE-Pro; internal4runSWE andDroid/OpenCode; Terminal7200sec andemptyanswerretry; Browse30%discardhistory;31.3→22.8 rate/time denominators; prices historical; no benchmark replication.',
'm27':'52 article lines read; truncatedtail recovered separately. Human-guided research/harness/memory improvement;100+internaliterations not proof parameterupdates; MLEbest vsmean;97%skills vs62.7%endtasks; Elo notbar50; demos unviewed.'}
reading=[]
rec=json.loads((D/'source-reconciliation.json').read_bytes())
for x in acquisitions:
    p=R/x['path'];rel=p.relative_to(C).as_posix();name=rel.split('/')[0]
    if x.get('mime','').startswith('image/'):continue
    state='metadata_only';note='Transport/version/tree metadata inspected to pin sources; not prose/code full-reading credit.'
    if rel.endswith('/release.html'):
        state='article_body_read';note=release_notes[name]+' Site chrome/linked applications not audited.'
    elif rel.endswith('/README.md'):
        if '/hf/' in rel:state='body_read_brand_svg_omitted';note={'m21':'Fixed card179 non-SVG lines; LCB/IFdeclines;Octo26.1;GAIA103 paragraph underBrowse does not establish Browse denominator.','m25':'Fixed card257 non-SVG lines; appendixHLEdecline andIFtie; oldLICENSElink differs fixedGit tree; 75.80 evalfile separate80.2internal.','m27':'Fixed card137 non-SVG lines; harness/model changes separated; benchmarks sourcebound; dynamictool/AgentTeams claims not causal ablations.'}[name]
        else:state='mapped_with_full_diff_read';note='HF body baseline read; complete HF-Git diff read. '+{'m21':'KTransformers section/link position differs.','m25':'GitHub badge erroneously linksM2.1; theme picture markup; differentvLLMrecipe link; noModelScope section.','m27':'CLIvsMCP,licensepath,NIMlink differ. Product links not executed.'}[name]
    elif p.name=='modeling_minimax_m2.py':state='exact_peer_mapping_and_delta_read';note='All3new files byte-identical;19line diff vs previouslyread707lineM2 only movesUnpack import totyping. No newbody reread/forward; barecheck_model_inputs remains. Python3.11importconstraint checked inofficialsection only.'
    elif p.name=='configuration_minimax_m2.py':state='exact_prior_mapping_plus_constructor_reread';note='Byte-identical prior200lineconfig;constructor125–end reread;defaultbos1/eos2 activated bynewmissingkeys.4config objects actuallyconstructed.'
    elif p.name=='config.json':state='structured_delta_read_and_constructed';note='Allkeys compared withpresence awareness; omittednull notsameaspresentnull. M21/M25same;M27max204800 plusdtypebfloat16 withFP8config; metadata4.46.1 nottestedrequirement.'
    elif p.name in ['generation_config.json','tokenizer_config.json']:state='exact_prior_byte_mapping';note='Matches previouslyreadM2 file andallpeers; generationBOS200019/EOS200020 vs tokenizerBOS200034 remain distinct. No newBPE/tokenizer/model execution.'
    elif p.name=='chat_template.jinja':state='delta_read_and_bounded_render';note={'m21':'11lineoldM2diff identity/cutoff;body165lines mapped;12syntheticcases.','m25':'33lineoldM2/24normalizedM21diff read;45–159directreread;removesNoneemptybranch andnestedlasttoolnamefallback.12cases showNoneandambiguousname rejection; normalwrapped accepted.','m27':'Normalized-ID mapping identicalM25,12cases;notindependentnewalgorithm. IDs swapped stillsameoutput.'}[name]
    elif p.name.startswith('LICENSE'):state='license_text_read_or_exact_mapping';note={'m21':'GitLICENSE1302bytes fullread;modifiedMIT commercialUI namecondition retained.','m25':'HFmodellicense7515B fullread;Gitmodel exactmapped;GitLICENSE-CODE1302B fullread includesUIattribution. Two scopes;cardbadge insufficient.','m27':'HF noncommerciallicense fullread,Gitbyte-identical;commercialpriorwrittenauthorization;notfamilyblanketMIT.'}[name]
    elif '/docs/' in rel:
        if p.stem.endswith('_cn'):state='unread_prose_code_mapping_only';note='Chinese prose not credited read. Fenced-code correspondence recorded separately; no install/backend execution.'
        else:
            state='prior_baseline_mapped_complete_delta_read';note={'m21':'Complete diff vs previouslyreadM2 Englishguide read: modelIDs, aggregateKV clarified,Transformers installpin4.57.1,SGLangsource/vLLMnightly/MLXupgrade whereapplicable.','m25':'Normalized complete deltas vsM21read: titles/modelroster;SGLangnormalpip andvLLMtorch-backend=auto replace source/nightly. Toolguide ID-onlymapping.','m27':'Normalized complete deltas vsM25read: title/modelroster;toolguide ID-onlymapping. No servingbackend installed/tested.'}[name]
            if 'tool_calling' in rel:note+=' Same parser body;ASTblock2 line80 missingcomma inall3. AST doesnotprove runtime.'
    elif '/.eval_results/' in rel:state='yaml_fields_read';note='M25 external eval provenance: SWE75.80 vsinternal80.2;GPQA85.2/HLE19.4 dated2026-02-13 wheregiven. Noownbenchmarkrun.'
    elif rel=='python311-typing.html':state='one_section_read';note='Onlytyping.Unpack section andtwoexamples read;introduced3.11,olderbackport typing_extensions. NotfullPythonmanual.'
    reading.append({'path':x['path'],'url':x['url'],'sha256':x['sha256'],'state':state,'observation':note})
write('source-reading.json',{'date':'2026-10-23','files':reading,'media':'media-reading.json','previous_baseline':'research/reading/minimax-m2-code-v1.md','duplicate_policy':'Byte/identifier mappings are not independent full reads; immutable acquisition pending labels retain historical meaning.'})
cn=[]
for p in C.glob('*/hf/docs/*_cn.md'):
    english=p.with_name(p.name.replace('_cn.md','.md'))
    a=re.findall(r'```([^\n]*)\n([\s\S]*?)```',english.read_text(encoding='utf8'));b=re.findall(r'```([^\n]*)\n([\s\S]*?)```',p.read_text(encoding='utf8'))
    cn.append({'path':p.relative_to(R).as_posix(),'english':english.relative_to(R).as_posix(),'English_blocks':len(a),'Chinese_blocks':len(b),'exact_block_sequence_equal':a==b,'prose_read':False,'scope':'Mechanical fenced-block mapping only; differences not automatically read or validated.'})
write('cn-code-mapping.json',cn)
write('cache-file-index.json',[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()])
write('acquired-source-index.json',acquisitions)
print(json.dumps({'acquired':len(acquisitions),'cache_files':len(list(C.rglob('*'))),'source_records':len(reading),'media':{'opened':35,'fully_legible':33,'partial':2,'unviewed':3},'cn_mapping':cn},ensure_ascii=False))
