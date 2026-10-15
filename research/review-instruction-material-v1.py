"""Author material acceptance after actual visual/text review; not the Lab102 auditor."""
from collections import Counter
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/102-multimodal-instruction'
DATA=LAB/'inputs-v1'
OUT=ROOT/'research/instruction-material-review-v1'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def lines(path):return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    assert not OUT.exists() and not (DATA/'freeze.json').exists()
    assert not (LAB/'audit.py').exists() and not (LAB/'run.py').exists()
    spec,answer,reference=[read(LAB/name) for name in ['author-spec.json','author-answers.json','author-reference.json']]
    records=lines(DATA/'records.jsonl');preferences=lines(DATA/'preferences.jsonl')
    assets=read(DATA/'assets.json');lookup={a['id']:a for a in assets};annotations=read(DATA/'annotations.json')
    sources=read(DATA/'sources.json');splits=read(DATA/'splits.json');relations=read(DATA/'relations.json')
    images={}
    for asset in assets:
        path=(DATA/asset['path']).resolve();assert path.is_relative_to((DATA/'assets').resolve())
        raw=path.read_bytes();wanted=asset['identity']
        assert len(raw)==wanted['bytes'] and hashlib.sha256(raw).hexdigest()==wanted['sha256']
        with Image.open(path) as im:
            im.load();assert im.mode=='RGB' and list(im.size)==[wanted['width'],wanted['height']]
            assert hashlib.sha256(im.tobytes()).hexdigest()==wanted['pixel_sha256']
            images[asset['id']]=im.copy()
    unknowns=[]
    for group in spec['groups']:
        gid=group['id'];a,b=f'{gid}-P1',f'{gid}-P1-B';c,d=f'{gid}-CROP',f'{gid}-CROP-B'
        diff=ImageChops.difference(images[a],images[b]).getbbox()
        assert diff and 300<=diff[0]<diff[2]<=388 and 480<=diff[1]<diff[3]<=536
        assert images[c].size==(240,320) and images[c].tobytes()==images[d].tobytes()
        assert images[a].crop((480,320,720,640)).tobytes()==images[c].tobytes()
        assert images[b].crop((480,320,720,640)).tobytes()==images[d].tobytes()
        assert group['pages'][0][0][0]!=group['alternative_page1_value']
        assert annotations[c]['fields'][0]['text_box']==reference['crop_reference']['visible_row1_detail_text_box']
        unknowns.append(dict(group=gid,hidden_values=[group['pages'][0][0][0],group['alternative_page1_value']],
                             changed_original_box=list(diff),crop_pixel_sha256=lookup[c]['identity']['pixel_sha256'],same_observation=True))
        original,marked=images[f'{gid}-P2'],images[f'{gid}-P2-REGION']
        assert original.crop((540,680,628,736)).tobytes()==marked.crop((540,680,628,736)).tobytes()
    byte_parent=lookup['G01-P1']['identity'];byte_copy=lookup['G01-P1-COPY']['identity'];repack=lookup['G01-P1-REPACK']['identity']
    assert byte_parent==byte_copy
    assert byte_parent['sha256']!=repack['sha256'] and byte_parent['pixel_sha256']==repack['pixel_sha256']
    assert lookup['G03-P1-A']['identity']==lookup['G03-P1']['identity']
    actual_counts=dict(sources=len(sources),image_assets=len(assets),records=len(records),
                       visual_records=sum(bool(r['image_order']) for r in records),text_records=sum(not r['image_order'] for r in records),
                       image_occurrences=sum(len(r['image_order']) for r in records),
                       assistant_turns=sum(m['role']=='assistant' for r in records for m in r['messages']),
                       messages_including_system=sum(len(r['messages']) for r in records),
                       graph_nodes_including_text_sources=len(relations['nodes']),preference_candidates=len(preferences),
                       directional_preferences=sum(p['decision']!='needs_review' for p in preferences),
                       needs_review_preferences=sum(p['decision']=='needs_review' for p in preferences))
    assert dict(Counter(a['group'] for a in assets))==reference['assets_per_group']
    source_map={s['id']:s for s in sources}
    for source in sources:assert source['license']=='CC-BY-NC-SA-4.0' and source['external_content'] is False
    parent={n['id']:n['id'] for n in relations['nodes']}
    def find(n):
        while parent[n]!=n:n=parent[n]
        return n
    def join(a,b):parent[find(a)]=find(b)
    for edge in relations['edges']:join(edge['a'],edge['b'])
    for record in records:
        assert source_map[record['source_id']]['group']==record['group']
        order=[i['asset_id'] for m in record['messages'] if m['role']=='user' for i in m['content'] if i['type']=='image']
        assert order==record['image_order']
        assert all(lookup[k]['allowed_in_model'] for k in order)
        for key in order[1:]:join(order[0],key)
        gid,rid=record['id'].split('-')
        expected_answers=answer['groups'][gid][rid] if gid.startswith('G') else next(t['answer'] for t in spec['text_sources'] if t['id']==gid)
        if isinstance(expected_answers,str):expected_answers=[expected_answers]
        assert [m['content'] for m in record['messages'] if m['role']=='assistant']==expected_answers
        if rid=='R3':
            ref=reference['comparison_references'][gid]
            assert expected_answers[1]==f"第{ref['larger_page']}页更大，差{ref['difference']}。"
            assert abs(ref['values'][0]-ref['values'][1])==ref['difference']
        introduced=[]
        for mi,m in enumerate(record['messages']):
            if m['role']=='user':introduced += [i['asset_id'] for i in m['content'] if i['type']=='image']
            if m['role']!='assistant':continue
            ev=next(e for e in record['evidence'] if e['assistant_message']==mi)
            for claim in ev.get('claims',[]):
                assert claim['occurrence']<len(introduced)
                asset_id=introduced[claim['occurrence']]
                field=next(f for f in annotations[asset_id]['fields'] if f['row']==claim['row'] and f['column']==claim['column'])
                assert field['value']==claim['value']
            if ev['kind']=='region':assert annotations[introduced[0]]['page']==ev['page']
    components={}
    for n in relations['nodes']:components.setdefault(find(n['id']),[]).append(n)
    for nodes in components.values():
        assert len({n['group'] for n in nodes})==1 and len({splits[n['group']] for n in nodes})==1
    actual_counts['connected_components']=len(components)
    assert actual_counts==reference['counts'],(actual_counts,reference['counts'])
    split_counts={}
    for split in ['train','dev','test']:
        selected=[r for r in records if splits[r['group']]==split]
        split_counts[split]=dict(records=len(selected),image_occurrences=sum(len(r['image_order']) for r in selected),
            assistant_turns=sum(m['role']=='assistant' for r in selected for m in r['messages']))
    assert split_counts==reference['split_counts']
    # Current observed facts satisfy each earlier, independently written preference specification.
    for pair in preferences:
        order=[i['asset_id'] for m in pair['condition'] if m['role']=='user' for i in m['content'] if i['type']=='image']
        assert order==pair['image_occurrences'] and all(lookup[k]['group']==pair['group'] for k in order)
        for key,facts in pair['required_visible_facts'].items():
            ann=annotations[key]
            if 'page' in facts:assert ann['page']==facts['page']
            for col in ['VALUE','DETAIL']:
                if col in facts:
                    field=next(f for f in ann['fields'] if f['column']==col and f['row']==facts.get('row',1))
                    assert field['value']==facts[col]
            if facts.get('VALUE_visible') is False:assert not any(f['column']=='VALUE' for f in ann['fields'])
        if pair['decision']=='needs_review':continue
        if pair['feedback_kind']=='segment_correction':
            replay=pair['rejected']
            for edit in reversed(pair['edits']):
                a,b=edit['rejected_span'];c,d=edit['chosen_span']
                assert pair['rejected'][a:b]==edit['before'] and pair['chosen'][c:d]==edit['after']
                replay=replay[:a]+edit['after']+replay[b:]
            assert replay==pair['chosen']
    OUT.mkdir();before=OUT/'generated-before-review';before.mkdir()
    for name in ['annotations.json','records.jsonl','preferences.jsonl']:
        (before/name).write_bytes((DATA/name).read_bytes())
    for ann in annotations.values():ann['review_status']='author_visual_reviewed'
    for record in records:record['review_status']='approved'
    for pair in preferences:
        pair['review_status']='author_asset_reviewed'
        if pair['decision']!='needs_review':pair['decision']='chosen_preferred'
        pair['data_review_allows_training']=pair['decision']=='chosen_preferred' and pair['planned_split']=='train'
        pair['encoding_status']='not_run'
        pair['eligible_for_training_now']=False
    def normalized_messages(messages):
        result=copy.deepcopy(messages)
        for m in result:
            if m['role']=='user':
                for item in m['content']:
                    if item['type']=='image':
                        asset=lookup[item.pop('asset_id')]['identity']
                        item['image_identity']={k:asset[k] for k in ['mode','width','height','pixel_sha256']}
        return result
    reviews=[]
    for record in records:
        payload={k:record[k] for k in ['group','source_id','task','evidence']}
        payload['messages']=normalized_messages(record['messages'])
        reviews.append(dict(kind='sft',id=record['id'],payload_sha256=digest(payload),decision='approved',
                             method='Author reviewed complete messages/evidence and group contact sheets; no model judge.'))
    for pair in preferences:
        payload={k:v for k,v in pair.items() if k not in ['id','condition','review_status','eligible_for_training_now','encoding_status','data_review_allows_training']}
        payload['condition']=normalized_messages(pair['condition'])
        reviews.append(dict(kind='preference',id=pair['id'],payload_sha256=digest(payload),decision=pair['decision'],
                             method='Author compared earlier preference claims with visible assets; conflict retained.'))
    save(DATA/'annotations.json',annotations)
    for name,rows in [('records.jsonl',records),('preferences.jsonl',preferences)]:
        (DATA/name).write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows),encoding='utf-8')
    save(DATA/'reviews.json',dict(hash_format='sha256 UTF8 ensure_ascii=False sort_keys=True separators comma-colon; no Unicode normalization',
         sft_payload='group,source_id,task,evidence,messages with image asset_id replaced by image_identity(mode,width,height,pixel_sha256)',
         preference_payload='all pair fields except id,condition,review_status,eligible_for_training_now,encoding_status,data_review_allows_training; add normalized condition',
         entries=reviews))
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='author_material_review_passed',
                counts=actual_counts,split_counts=split_counts,unknown_witnesses=unknowns,
                components=[dict(group=nodes[0]['group'],split=splits[nodes[0]['group']],nodes=sorted(n['id'] for n in nodes)) for nodes in components.values()],
                visual_evidence=dict(contact_sheet_paths=[identity(DATA/'previews'/f'G0{i}.png') for i in range(1,7)],
                    actual_view_and_full_message_reads=['8fe792','3a2174'],
                    scope='Six1600x1000 contact sheets: four pages at1/2 scale plus two native240x320 crops each. All36 source/derived views legible. Three aliases/repack verified by full pixel/byte identity, not separately viewed.'),
                duplicate_checks=dict(byte_copy=True,reencoded_pixel_equal_byte_different=True,g03_named_alias=True),
                preimplementation_references=[identity(LAB/n) for n in ['author-spec.json','author-answers.json','author-reference.json','audit-cases.json','model-audit-cases.json']],
                script=identity(Path(__file__).resolve()),
                prior_generated_files=[identity(p) for p in sorted(before.iterdir())],
                limits='Author asset/answer checks only.36 data cases and16 model cases are authored NOT executed. General auditor, tokenizer/batch/span mapping, model quality and training protocol remain incomplete.')
    save(OUT/'report.json',report)
    files=[identity(p) for p in sorted(DATA.rglob('*')) if p.is_file()]
    freeze=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='reviewed_input_material_frozen_before_auditor',files=files,
                authoring_files=[identity(LAB/n) for n in ['author-spec.json','author-answers.json','author-reference.json','build_inputs.py','audit-cases.json','model-audit-cases.json']],
                author_review=identity(OUT/'report.json'),auditor_absent=True,model_auditor_absent=True)
    save(DATA/'freeze.json',freeze)
    print(json.dumps(dict(report=identity(OUT/'report.json'),freeze=identity(DATA/'freeze.json'),frozen_files=len(files),counts=actual_counts,split_counts=split_counts)))


if __name__=='__main__':main()
