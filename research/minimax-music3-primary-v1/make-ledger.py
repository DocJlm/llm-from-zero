from pathlib import Path
import json,hashlib
from collections import Counter
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-music3-primary-v1';O=R/'.references/minimax-h3-primary-v1/music3'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sources=[]
for name in ['metadata-acquisition','implementation-acquisition','model-code-acquisition']:
    sources+=read(D/(name+'.json'))
header=read(D/'wave-header-acquisition.json');sources.append({**header,'bytes':header['bytes_read'],'state_when_acquired':'partial_binary_header_not_listened'})
assert len(sources)==32 and all(x['status'] in [200,206] for x in sources)
for x in sources:assert sha(R/x['path'])==x['sha256']
source_by_path={x['path']:x for x in sources}
old_ledger=read(R/'research/minimax-h3-primary-v1/source-reading.json');source_by_path.update({x['source_path']:{'url':x.get('url')} for x in old_ledger})
specs={
 'hf-meta-current.json':('metadata_parsed_only',[],'Current SHA/private/gated and file inventory parsed;unchanged fixedHF revision;not weight content'),
 'github-head-current.json':('metadata_parsed_only',[],'Current Git commit matches prior94565506;not repository body reading'),
 'github-tree.json':('metadata_parsed_only',[],'Untruncated path/size inventory;caption-rewriter library not adopted or invoked'),
 'diffusers-directory.json':('metadata_parsed_only',[],'Seven fixed module filenames and download URLs resolved'),
 'diffusers/PR14456.json':('metadata_parsed_only',[],'Merged true,2026-08-13T23:47:58Z,merge2da7040b;old model card waiting-for-merge instruction is stale'),
 'demo.html':('media_inventory_only',[],'HTML media attributes inventoried;not complete page/lyrics reading and no listening'),
 'diffusers/__init__.py':('full_text_read',None,'47line lazy import anddependency gate;not evidence installed runtime works'),
 'diffusers/modular_pipeline.py':('full_text_read',None,'Native sampling44100,AR25Hz andlatent hop512 come from separate config fields'),
 'diffusers/before_denoise.py':('full_text_read',None,'200frame windows/100hop;at200one,201two,300two,301three'),
 'diffusers/encoders.py':('full_text_read',None,'Own special-token assembly;leading tag drops same-line lyrics;5000token stubboundary;CFG rows;first AR iteration discarded;semantic mask/topk/depthfeedback andEOS'),
 'diffusers/denoise.py':('full_text_read',None,'172carry is[L-344,L-172),not last172;condition splice,noise blend,restore,30steps andseparateCFG1.7 branch predictions'),
 'diffusers/decoders.py':('full_text_read',None,'Left86/right258 latent units cropped independently;stitch andclamp;np/pt format is not PCM16 encoding'),
 'diffusers/modular_blocks_minimax_music3.py':('full_text_read',None,'Semantic,chunk flow anddecode sequential composition;non-streaming final output;documentation declares native44.1kHz'),
 'diffusers/pipeline-doc.md':('full_text_read',None,'Reference server additionally resamples32kHz;vocoder native44.1;memory numbers belong to author setup;lyrics tag restriction'),
 'source/src/diffusers/models/condition_embedders/condition_embedder_minimax_music3.py':('full_text_read',None,'8learned softmax weights andscale;Conv1d4096to2048;floor(F*441/128) nearest interpolation;probe substitutes Conv1d explicitly'),
 'source/src/diffusers/models/transformers/minimax_music3_rvq_depth_decoder.py':('full_text_read',None,'4layers4096wide causal short depth sequence;seven distinct heads/embeddingoffsets;no within-frame KVcache inforward'),
 'source/src/diffusers/models/transformers/transformer_minimax_music3.py':('full_text_read',None,'Latent/zeros/condition concat;prepended time token;partial32dimRoPE;noncausal attention;time0noise1data'),
 'source/src/diffusers/models/autoencoders/minimax_music3_vocoder.py':('full_text_read',None,'Stereo folds128channels into two64streams;Snake andweight-normalized convolutions;8x8x4x2exact512 upsample geometry'),
 'source/src/diffusers/guiders/classifier_free_guidance.py':('full_text_read',None,'Scale1.7 default formulationuncond+s*(cond-uncond);prepare_inputs returns two states whileenabled;scale1uses one'),
 'source/src/diffusers/schedulers/scheduling_flow_match_euler_discrete.py':('partial_text_read',[[92,176],[283,522]],'Read initialization/properties andset/index/step path;invert_sigmas true yieldsprogress0..1;unselectedKarras/beta/time-shift variants not read or executed'),
 'source/src/diffusers/guiders/tangential_classifier_free_guidance.py':('acquired_not_read',[],'Suffix metadata selection acquired an unused neighboring guider;not adopted,read or executed'),
 'hf/scheduler/scheduler_config.json':('full_text_read',None,'num_train_timesteps1,invert_sigmas true,shift1,stochastic false;do not copyH3schedule interpretation'),
 'hf/language_model/generation_config.json':('full_text_read',None,'Cache enabled;this generic generation config does not replace custom AR loop'),
 'hf/tokenizer/tokenizer_config.json':('full_text_read',None,'Qwen2Tokenizer metadata;actual pipeline uses own assembly rather than chat_template;no real BPE executed'),
 'hf/qwen_7B/qwen_7B/config.json':('full_text_read',None,'LegacyAbab auto_map/model_type mixtral fields coexist withsingle local expert;do not infer modern MoE from onefield ormixwithnew modularQwen3 path'),
 'hf/language_model/model.safetensors.index.json':('metadata_parsed_only',[],'Index declares8584475648parameters/17168951296bytes and399map entries;weights not fetched'),
 'hf/transformer/diffusion_pytorch_model.safetensors.index.json':('metadata_parsed_only',[],'Index declares9727623680bytes/441map entries;F32-based count is an estimate,not per-tensor dtype inspection'),
 'hf/scripts/end_to_end/minimax_ttm_test.py':('structure_indexed_only',[],'AST node/line boundaries parsed173lines;request bodies andlyrics not read;fixture not executed'),
 'hf/tokenizer/chat_template.jinja':('acquired_not_read',[],'Not used by the adopted pipeline explicit prompt assembly;no template execution or full reading credit'),
 'figures/music3.0-Architecture-Diagram.png':('image_fully_viewed',[],'Actually opened at1766x1408 resized view;read twoaxes/global-local states,fusion,stop token andsynthesis. No claim of audio listening'),
 'figures/Music3.png':('image_not_viewed',[],'Brand/banner asset acquired butnotopened;not teaching orquality evidence'),
 'reference-wave-header.bin':('partial_binary_header_parsed',[],'HTTP206 first4096bytes only;RIFF PCM1,stereo32000Hz16bit;data chunk declares36460900bytes;not complete decode/listening'),
}
old_specs={
 'hf/README.md':('full_text_read',None,'235lines incl limitations andexamples;five-minute claim vs9000frame budget;model card still mentions premerge PR;unheard media separate'),
 'github/README.md':('deduplicated_full_text_read',[[1,157]],'All equal blocks mapped tofullyreadHFREADME;allnon-equal Git blocks readexplicitly;twoCUDA topology andold model name differ;mapping saved'),
 'hf/LICENSE':('full_text_read',None,'127line community license read;retainattribution/commercial/AUP conditions andseparatecode licenses;not Apache license for all weights'),
 'hf/config.json':('full_text_read',None,'Root model_type identifies multimodal generation wrapper,not genericimage pipeline'),
 'hf/modular_model_index.json':('full_text_read',None,'Seven component paths with revision null;effective per-component revision must be locked'),
 'hf/language_model/config.json':('full_text_read',None,'Qwen3ForCausalLM36layers4096/32Q8KV128head,vocab200000;configparameter formula matches index8584475648'),
 'hf/rvq_depth_decoder/config.json':('full_text_read',None,'Eight codebooks,seven residual heads of1024,4layers4096 and16heads;formula646025216parameters'),
 'hf/transformer/config.json':('full_text_read',None,'36layers32x64,width2048,latent128,condition2048,partialrotary32'),
 'hf/vocoder/config.json':('full_text_read',None,'Native44100 and8/8/4/2strides;different from published server32kHz'),
 'hf/condition_encoder/config.json':('full_text_read',None,'24000/960ARrate versus44100/512latent rate;8x4096states project2048'),
 'release-body.txt':('partial_text_read',[[1,30],[340,399],[590,732]],'233lines thisturn;Qwen3.5wording differscardQwen3;technicalprose pluslistedexampletails read,noaudiojudgment;prior66ranges separatelyretained'),
 'release.html':('media_inventory_only',[],'Existing extracted body readonlylistedranges;HTML media attributes inventoried;not fullHTML/page/script reading'),
}
ledger=[]
for base,items in [(C,specs),(O,old_specs)]:
    for rel,(state,ranges,note) in items.items():
        p=base/rel;path=p.relative_to(R).as_posix();raw=p.read_bytes();lines=None
        if state not in ['image_fully_viewed','image_not_viewed','partial_binary_header_parsed']:lines=len(raw.decode('utf8').splitlines())
        if ranges is None:ranges=[[1,lines]]
        if ranges:assert all(1<=a<=b<=lines for a,b in ranges)
        ledger.append({'source_path':path,'bytes':len(raw),'sha256':sha(p),'url':source_by_path.get(path,{}).get('url'),'state':state,'line_ranges':ranges,'total_text_lines':lines,'observation':note,'new_acquisition':base==C,'new_Datawhale_credit':False})
assert len(ledger)==44
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
assert len(cache)==32
(D/'source-reading.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'cache-file-index.json').write_text(json.dumps(cache,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'source-manifest.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(R/'research/reading/minimax-music3-files-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in ledger),encoding='utf8')
print(json.dumps({'sources':len(sources),'cache':len(cache),'ledger':len(ledger),'states':dict(Counter(x['state'] for x in ledger))}))
