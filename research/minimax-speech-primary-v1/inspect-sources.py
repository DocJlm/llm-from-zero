from pathlib import Path
from collections import Counter
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-speech-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads((C/'dataset/meta.json').read_bytes());files=[x['rfilename'] for x in meta['siblings']];audio=[p for p in files if p.endswith(('.mp3','.wav'))];speaker_map={p.split('/')[2]:p for p in audio};rows=[];issues=[]
for p in sorted((C/'dataset/text').glob('*.txt')):
    raw=p.read_bytes();lines=raw.decode('utf-8-sig').splitlines();records=[]
    for n,line in enumerate(lines,1):
        parts=line.split('|',1)
        if len(parts)!=2 or not all(x.strip() for x in parts):issues.append({'file':p.name,'line':n,'issue':'empty_or_missing_separator'});continue
        key,text=parts;records.append({'line':n,'speaker':key,'text':text})
    counts=dict(Counter(r['speaker'] for r in records));unknown=sorted(set(counts)-set(speaker_map));duplicates=[{'first':i+1,'second':j+1} for i in range(len(records)) for j in range(i+1,len(records)) if records[i]['text']==records[j]['text']]
    rows.append({'language':p.stem,'path':p.relative_to(R).as_posix(),'sha256':sha(p),'records':len(records),'speaker_counts':counts,'unknown_speakers':unknown,'distinct_texts':len(set(r['text'] for r in records)),'duplicate_text_line_pairs':duplicates,'contains_additional_pipe':sum('|' in r['text'] for r in records),'semantic_manual_read':False})
prompt=C/'dataset/speaker/prompt_text.txt';prompts=[line.split('|',1) for line in prompt.read_text(encoding='utf-8-sig').splitlines()];prompt_names=[x[0] for x in prompts]
dataset={'revision':meta['sha'],'source_license_field':meta['cardData']['license'],'languages':len(rows),'total_records':sum(x['records'] for x in rows),'audio_paths_in_metadata':len(audio),'audio_downloaded':0,'prompt_transcriptions':len(prompts),'prompt_names_unique':len(set(prompt_names)),'prompt_names_match_audio_basenames':set(prompt_names)=={Path(p).name for p in audio},'issues':issues,'rows':rows,'scope':'Full UTF8/schema/count parsing of24test files andprompt table;manual sample only first4 lines Chinese,English andprompt table;not all-language semantic reading or audio validation'}
ex=json.loads((D/'extraction.json').read_bytes());media=[]
for x in ex['html']:
    source=C/x['name']/('index.html' if x['name']=='demo' else 'speech-intro.html' if x['name']=='docs' else 'release.html')
    urls=sorted(set(m['src'] for m in x['media'] if m.get('src') and m['tag'] in ['audio','source','video']))
    embedded=sorted(set(re.findall(r'https?://[^\s<>"\\]+?\.(?:mp3|wav|WAV|m4a|mp4)',source.read_text(encoding='utf8'))))
    media.append({'name':x['name'],'native_media_urls':urls,'embedded_media_urls':embedded,'actually_listened':False,'audio_downloaded':0,'scope':'URL inventory only;HTML andembedded references not audio decoding'})
tree=json.loads((C/'metadata/github-pages-tree.json').read_bytes());selected=[x for x in tree['tree'] if x['path'].startswith('tts_tech_report/')];report={'dataset':dataset,'demo_fixed_revision':json.loads((C/'metadata/github-pages-head.json').read_bytes())['sha'],'demo_fixed_matches_live':(C/'demo/index.html').read_bytes()==(C/'demo/index-fixed.html').read_bytes(),'demo_subtree_files':len([x for x in selected if x['type']=='blob']),'demo_subtree_python_files':[x['path'] for x in selected if x['path'].endswith('.py')],'tree_truncated':tree['truncated'],'media':media,'speech28_body_matches_previous':(C/'speech28/body.txt').read_bytes()==(R/'.references/minimax-h3-primary-v1/speech28/release-body.txt').read_bytes(),'narrow_HF_author_Speech_search':json.loads((C/'metadata/hf-model-search.json').read_bytes()),'availability_limit':'This author/query anddemo subtree provide no implementation checkpoint;not a universal proof of no open Speech model'}
(D/'source-inspection.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'languages':dataset['languages'],'records':dataset['total_records'],'audio_paths':len(audio),'prompt_rows':len(prompts),'rows':[(x['language'],x['records'],x['distinct_texts'],x['speaker_counts'],x['unknown_speakers']) for x in rows],'issues':issues,'media':[(x['name'],len(x['native_media_urls']),len(x['embedded_media_urls'])) for x in media],'old_release_matches':report['speech28_body_matches_previous'],'demo_fixed_matches':report['demo_fixed_matches_live']}))
