from pathlib import Path
import hashlib,json,urllib.parse

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m3-primary-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
labels=['initial-acquisition','pinned-acquisition','m31-and-msa-acquisition','media-and-m31-doc-acquisition','animated-and-webp-acquisition']
attempts=[]
for label in labels:
    for row in read(D/(label+'.json')):attempts.append({'record':label+'.json',**row})
for name in ['m31-index-retry.json','gif05-bounded-retry.json']:
    row=read(D/name)
    attempts.append({'record':name,**row})
urls={x['path']:x for x in attempts if x.get('path') and x.get('status')==200 and (R/x['path']).exists() and 'error' not in x}
source_states=[]
duplicate_names=['configuration_minimax_m3_vl.py','processing_minimax.py','image_processor.py','video_processor.py','generation_config.json','preprocessor_config.json','tokenizer_config.json','special_tokens_map.json']
for path,row in urls.items():
    p=R/path;rel=p.relative_to(C).as_posix();note='API metadata/file tree inspected structurally; not a prose/code reading claim';state='metadata_structural_only';basis='source-reading.md'
    if rel=='paper/msa-v2.pdf':
        state='full_text_30_pages_all_14_figures_6_tables_19_formulas';note='21 original rendered pages viewed:1-12,22-30;references listed not individually read';basis='paper-reading.md'
    elif rel=='paper/abstract.html':state='abstract_scope_only';note='Version identification and abstract;not HTML site full reading'
    elif rel.endswith('release.html'):
        state='full_article_body_read';note='107 M3 /34 M31 article lines including evaluation/promotional paragraphs;static and animated media separately credited'
    elif p.suffix.lower() in {'.png','.jpg','.jpeg','.webp'}:
        state='static_technical_image_fully_viewed';note='All text/table regions visually inspected, tall images through full-height overlapping crops';basis='media-reading.md'
    elif p.suffix=='.gif':
        state='selected_frames_only';note='04:0,74,148,222,296 of297;05:0,95,190,285,379 of380;not continuous/full-frame viewing';basis='media-reading.md'
    elif rel.endswith('model.safetensors.index.json'):
        state='json_index_structural_only';note='Index JSON metadata not weights;packed U8 count is not logical parameter count'
    elif '/hf/' in rel:
        model=rel.split('/')[0];name=rel.split('/hf/',1)[1]
        if model in {'m3-mxfp8','m31'} and name in duplicate_names:
            b=C/'m3/hf'/name;assert p.read_bytes()==b.read_bytes();state='byte_identical_mapping_to_read_M3_baseline';note='Exact SHA mapping to '+b.relative_to(R).as_posix()+';no separate reread credit'
        elif model=='m3-mxfp8' and name in {'chat_template.jinja','LICENSE'}:
            b=C/'m3/hf'/name;assert p.read_bytes()==b.read_bytes();state='byte_identical_mapping_to_read_M3_baseline';note='M3 baseline fully read;no separate reread credit'
        elif name=='README_zh.md':state='prose_code_notes_read_repeated_HTML_table_not_independently_read';note='Chinese TokenSpeed integration list differs from English;HTML table cells excluded from reading scope'
        elif (model in {'m31','m3-mxfp8'} and name=='config.json') or (model=='m31' and name=='chat_template.jinja') or (model=='m3-mxfp8' and name=='README.md'):
            state='read_baseline_plus_complete_diff';note='M3 baseline plus full fixed-version diff;M31 all-sparse attention retains first3 dense FFN, mixed MXFP8/NVFP4;template adaptive/effort changes'
        else:state='full_file_text_read';note={'configuration_minimax_m3_vl.py':'AutoConfig only;subconfig coercion and alias;not model implementation',
          'processing_minimax.py':'Image/video expansion,timestamps,metadata;unused pruning helper;no full module execution',
          'image_processor.py':'Dynamic pixel budget,28 alignment,patch reshape andspatial merge;4 pure math functions bounded-executed',
          'video_processor.py':'Temporal padding,grid andreshape;local preprocess does not directly apply total_pixels;no full module execution',
          'tokenizer_config.json':'IDs200000-200060 incl speech not proof of audio support;40.96M metadata not model context guarantee',
          'generation_config.json':'temp1 top_p.95 BOS200019 EOS200020;not runtime proof',
          'preprocessor_config.json':'Patch14 merge2 temporal2,AutoProcessor maps and672size;not a fixed-square mandate',
          'special_tokens_map.json':'BOS/EOS token spellings andnormalization flags',
          'chat_template.jinja':'Root/developer mapping,tool dictionaries/None,media placeholders,thinking prefixes;synthetic render checks',
          'LICENSE':'Model-specific community terms read;not MIT andnot commercial legal clearance',
          'README.md':'Card prose/code/evaluation notes read;M31HTML15rows extracted andread;branding graphics not credited',
          'dspark/config.json':'Five draftlayers,7block,4096window,markov256,target layers3/17/31/45/59;not measured acceptance',
          'docs/README-minimax-m3.1-flash.md':'FlagOS9chipW8A8 guide incl TP8 THead example;linked deployments not read/executed',
          '.eval_results/minimax-m3.yaml':'Benchmark registry mappings explicitly partly guessed;not evidence of same dataset variant',
          '.eval_results/lhtb.yaml':'38.5 meanreward,not3/46 solved rate;linked external leaderboard not read'
          }.get(name,'Configuration structure andstatic file content read;no weights loaded')
    elif rel=='m3/github/README.md':state='read_baseline_plus_complete_diff';note='M3HF baseline plus complete Git diff;badges andframeworklinks differ'
    elif rel.startswith('msa/github/'):
        state='full_file_text_read';note='Read fixed public support/build/licensing/adapter source;SM100 only,not full CUDA kernel review or execution'
    source_states.append({'path':path,'bytes':p.stat().st_size,'sha256':sha(p),'url':row.get('url'),'state':state,'observation':note,'detail_record':'minimax-m3-primary-v1/'+basis})
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
save(D/'cache-file-index.json',cache);save(D/'source-reading.json',source_states)
observations={1:'109B/3T abstract;1M28.4FLOP14.2prefill7.6decode claims are author results',2:'Motivation andGQA-native block selection;long-task latency versuscontext capacity',3:'Causal support,per-GQA sharing andblock partition definitions',4:'One index key shared bygroups,causal maxpool andforcedlocal withinbudget',5:'Teacher averages per-head selected-support probabilities;stopgrad teacher andindex input',6:'Algorithm1 layerout/KL;Eq12 index stillquadratic;exp-free ordering',7:'Table1 H80050medians;Qouter/KVouterIO andhot-block chunk scheduling',8:'Two-phase LSE weightedcombine;atomic backwardcounter;109B training experiment setup',9:'3T PT versus2.6T+400B CPT with40B warmup;relativeTopK score-recall denominator',10:'Figure2 LM/gradnorm;Figure3 warmup KL andrecall,not projecttraining',11:'Table2 mixedquality changes;HumanEval61/64/57.9;140B long-context extension',12:'Table3 128Kqualityversus1Mefficiency;Figure4attentionlatency notfullrequest',13:'Related-work taxonomy:linear/fixed/adaptive;methodsummary notfullcited-paperreading',14:'Outlook residualretrievalgap;references start;Anthropic citationyear requires independentcheck',15:'FlashAttention/FlashDecoding andDeepSeek bibliographicentries;not sourced productfacts',16:'Video/OCR/Gemini/Mamba/RULER references;bibliography notthose papersread',17:'Linearattention/Quest-adjacent sparsework/MoBA/EgoSchema/ChartQA bibliographicmapping',18:'MiniMax01/M1,MiMo/Kimi/OpenAI references;no newreadingcredit forlinkedreports',19:'HLE/Qwen/GPQA/Quest/KimiLinear/MiniCPM references;originalsources notexpanded',20:'MiniCPM/Cambrian/TileLang/MMLUPro/CharXiv/LongVideo/InfLLM/FlashSparse references',21:'Remaining GatedDelta/HELMET/NSA/MMMU/BigBird/H2O/InfLLMV2/GLM/BigCode references',22:'Figure5 group-specific longrangestripes andcommonsink/localpattern;pilotsetupintro',23:'Figure6 two layers8heads;10.53B/1.47B pilot;valueoutput versusKL gradient signal',24:'Figure7 earlyLM/KL combined signal;finalvaluehead removal requireswarmupcontext',25:'Figure8 detachspikes,unequalxaxes;Figure9 relativeabilitygap notmonotonicdecline',26:'Figure10 entropysharpening;Figure11 warmup generallyhelps noteverycheckpoint',27:'Figure12 explicit sink notalways absorbsfirsttoken;final recipeomits learnablesink',28:'Figure13 sinkPPL no stablebenefit;Figure14 dynamicversusfixedwindow crossings',29:'Table4 block32/64/128 tradeoff;onlyincompletecurrentblock forced;valuehead ablation',30:'Table5 RULER32K61.5vs65.8 exception;Table6 mixedwith/no-value scores;finalselectiononly'}
pages=[]
for n in range(1,31):
    p=C/f'paper/v2/page-{n:02d}.txt';im=C/f'paper/v2/view-{n:02d}.png'
    pages.append({'page':n,'text_path':p.relative_to(R).as_posix(),'text_sha256':sha(p),'text_read':True,'image_path':im.relative_to(R).as_posix(),'image_sha256':sha(im),'image_viewed':n<=12 or n>=22,'observation':observations[n],'specific_observations':'minimax-m3-primary-v1/paper-reading.md'})
(R/'research/reading/minimax-m3-pages-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in pages),encoding='utf8')
(R/'research/reading/minimax-m3-files-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in source_states),encoding='utf8')
# Do not print or publish any credential-like query parameters unnoticed.
query_alerts=[]
for a in attempts:
    for key in ['url','final_url']:
        q=urllib.parse.parse_qs(urllib.parse.urlparse(a.get(key,'')).query)
        if any(any(word in k.lower() for word in ['signature','credential','token','secret']) for k in q):query_alerts.append({'record':a['record'],'field':key})
save(D/'acquisition-summary.json',{'attempts':len(attempts),'unique_successful_sources':len(source_states),'cache_files':len(cache),'failed_initial_attempts':[{'record':x['record'],'path':x.get('path'),'status':x.get('status'),'error':x.get('error')} for x in attempts if 'error' in x], 'credential_query_alerts':query_alerts})
save(R/'research/manifests/minimax-m3-primary-v1.json',{'date':'2026-10-23','parent_commit':read(D/'start.json')['parent_commit'],'pins':read(D/'pins-with-m31.json'),'acquisition_records':labels+['m31-index-retry','gif05-bounded-retry'],'source_states':'../minimax-m3-primary-v1/source-reading.json','cache_index':'../minimax-m3-primary-v1/cache-file-index.json','sources':source_states,'cache_files':len(cache),'upstream_snapshots_committed':False})
print(json.dumps({'sources':len(source_states),'cache':len(cache),'query_alerts':len(query_alerts),'paper_text':30,'paper_visual':sum(x['image_viewed'] for x in pages)}))
