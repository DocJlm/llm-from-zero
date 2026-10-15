"""Closed teaching-data auditor. No expected-case files, tokenizer, model or network."""
from collections import defaultdict
import copy
import hashlib
import io
import json
import math
from pathlib import Path
import re

from PIL import Image


class AuditError(ValueError):
    def __init__(self, code, where, **details):
        super().__init__(f'{code}: {where}')
        self.code, self.where, self.details = code, where, details
        self.trace = []


def need(condition, code, where, **details):
    if not condition:
        raise AuditError(code, where, **details)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_json(text, where='json'):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'E_JSON_DUPKEY', where, key=key)
            result[key] = value
        return result

    def constant(value):
        raise AuditError('E_JSON_NONFINITE', where, value=value)

    def finite(value):
        if isinstance(value, float):
            need(math.isfinite(value), 'E_JSON_NONFINITE', where)
        elif isinstance(value, dict):
            for child in value.values():
                finite(child)
        elif isinstance(value, list):
            for child in value:
                finite(child)
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
        finite(value)
        # Reject lone surrogates that cannot be represented in the UTF-8 contract.
        canonical(value)
        return value
    except AuditError:
        raise
    except (ValueError, UnicodeError) as error:
        raise AuditError('E_JSON_SYNTAX', where, error=str(error)) from error


def load_bundle(data_dir):
    root = Path(data_dir)
    result = {}
    for name in ['assets', 'annotations', 'sources', 'relations', 'splits', 'reviews']:
        try:
            result[name] = strict_json((root / f'{name}.json').read_text(encoding='utf-8'), name)
        except UnicodeError as error:
            raise AuditError('E_JSON_SYNTAX', name, error=str(error)) from error
    for name in ['records', 'preferences']:
        try:
            text = (root / f'{name}.jsonl').read_text(encoding='utf-8')
        except UnicodeError as error:
            raise AuditError('E_JSON_SYNTAX', name, error=str(error)) from error
        result[name] = [strict_json(line, f'{name}:{i}') for i, line in enumerate(text.splitlines(), 1)]
    return result


def keys(value, required, where, optional=(), code='E_SCHEMA'):
    need(isinstance(value, dict), code, where, kind='object_required')
    need(set(required) <= value.keys() <= set(required) | set(optional), code, where,
         missing=sorted(set(required)-value.keys()), extra=sorted(value.keys()-set(required)-set(optional)))


def integer(value, where, minimum=0):
    need(type(value) is int and value >= minimum, 'E_SCHEMA', where, kind='integer_required')


def string(value, where, code='E_SCHEMA'):
    need(isinstance(value, str) and bool(value.strip()), code, where, kind='nonempty_string_required')


def index_rows(rows, where):
    need(isinstance(rows, list), 'E_SCHEMA', where, kind='array_required')
    result = {}
    for row in rows:
        need(isinstance(row, dict), 'E_SCHEMA', where)
        string(row.get('id'), where + '.id')
        need(row['id'] not in result, 'E_DUPLICATE_ID', where, id=row['id'])
        result[row['id']] = row
    return result


RESERVED = ('<|image_pad|>', '<|video_pad|>', '<|vision_start|>', '<|vision_end|>',
            '<|im_start|>', '<|im_end|>', '<|endoftext|>', '<|placeholder|>', '<image>')


def text_ok(value, where, code='E_SCHEMA'):
    string(value, where, code)
    need(not any(token in value for token in RESERVED), 'E_RESERVED_TOKEN', where)


class PixelCache:
    """Cache decoding by freshly hashed bytes, never by a manifest's claimed identity."""
    def __init__(self):
        self.decoded = {}

    def open(self, path, raw_hash, raw):
        if raw_hash not in self.decoded:
            try:
                with Image.open(io.BytesIO(raw)) as image:
                    image.load()
                    need(image.mode == 'RGB', 'E_ASSET_SHAPE', str(path), actual_mode=image.mode)
                    self.decoded[raw_hash] = (image.copy(), hashlib.sha256(image.tobytes()).hexdigest())
            except (OSError, ValueError) as error:
                if isinstance(error, AuditError):
                    raise
                raise AuditError('E_ASSET_DECODE', str(path), error=str(error)) from error
        return self.decoded[raw_hash]


class AssetStore:
    def __init__(self, rows, annotations, data_dir, cache):
        self.rows, self.annotations = rows, annotations
        self.images, self.checked = {}, []
        root = Path(data_dir).resolve()
        allowed = root / 'assets'
        need(isinstance(annotations, dict) and annotations.keys() == rows.keys(), 'E_ANNOTATION_SCHEMA', 'annotations')
        for key, row in rows.items():
            keys(row, ['id','path','group','source_id','allowed_in_model','operation','parent','identity'], key)
            string(row['path'], key + '.path', 'E_ASSET_PATH')
            relative = Path(row['path'])
            need(not relative.anchor and not relative.drive, 'E_ASSET_PATH', key, path=row['path'])
            path = (root / relative).resolve()
            need(path.is_relative_to(allowed), 'E_ASSET_PATH', key, path=row['path'])
            need(path.exists(), 'E_ASSET_FILE', key, path=row['path'])
            need(path.is_file(), 'E_ASSET_FILE_TYPE', key, path=row['path'])
            need(type(row['allowed_in_model']) is bool, 'E_SCHEMA', key + '.allowed_in_model')
            need(row['parent'] is None or isinstance(row['parent'],str), 'E_SCHEMA', key+'.parent')
            need(row['operation'] in ['original','counterfactual_witness','crop_detail_only','highlight','byte_copy','png_reencode'],
                 'E_SCHEMA', key+'.operation')
            expected = row['identity']
            keys(expected, ['bytes','sha256','pixel_sha256','mode','width','height'], key + '.identity')
            for field in ['bytes','width','height']:
                integer(expected[field], key + '.' + field, 1)
            for field in ['sha256','pixel_sha256']:
                need(isinstance(expected[field], str) and re.fullmatch('[0-9a-f]{64}', expected[field]), 'E_SCHEMA', key+'.'+field)
            raw = path.read_bytes()
            raw_hash = hashlib.sha256(raw).hexdigest()
            need(len(raw) == expected['bytes'] and raw_hash == expected['sha256'], 'E_ASSET_HASH', key,
                 actual_bytes=len(raw), actual_sha256=raw_hash)
            image, pixel_hash = cache.open(path, raw_hash, raw)
            need(expected['mode'] == image.mode and (expected['width'],expected['height']) == image.size,
                 'E_ASSET_SHAPE', key, actual_size=list(image.size), actual_mode=image.mode)
            need(expected['pixel_sha256'] == pixel_hash, 'E_PIXEL_HASH', key, actual_pixel_sha256=pixel_hash)
            self.images[key] = image
            self.checked.append(dict(id=key, path=row['path'], identity=copy.deepcopy(expected), source_id=row['source_id']))
            self._annotation(key)
        for key, row in rows.items():
            seen, current = set(), key
            while current is not None:
                need(current in rows, 'E_ASSET_REF', key, parent=current)
                need(current not in seen, 'E_PROVENANCE_CYCLE', key)
                seen.add(current)
                current = rows[current]['parent']

    def _annotation(self, key):
        ann = self.annotations[key]
        keys(ann, ['fields','review_status'], key+'.annotation', ['page','page_visible','missing_fields','highlighted_field'])
        need(ann['review_status'] == 'author_visual_reviewed', 'E_ANNOTATION_REVIEW', key)
        if 'page' in ann:
            integer(ann['page'], key+'.page', 1)
        need(isinstance(ann['fields'], list), 'E_ANNOTATION_SCHEMA', key)
        seen = set()
        for field in ann['fields']:
            keys(field, ['row','column','value','text_box','cell_box'], key+'.field')
            integer(field['row'], key+'.row', 1)
            integer(field['value'], key+'.value')
            need(field['column'] in ['VALUE','DETAIL'], 'E_ANNOTATION_SCHEMA', key)
            identity = (field['row'],field['column'])
            need(identity not in seen, 'E_ANNOTATION_SCHEMA', key, duplicate_field=list(identity))
            seen.add(identity)
            for box_name in ['text_box','cell_box']:
                box = field[box_name]
                need(isinstance(box,list) and len(box)==4 and all(type(v) is int for v in box), 'E_ANNOTATION_SCHEMA', key)
                x1,y1,x2,y2 = box
                need(0<=x1<x2<=self.images[key].width and 0<=y1<y2<=self.images[key].height, 'E_ANNOTATION_SCHEMA', key, box=box)
            t,c = field['text_box'],field['cell_box']
            need(c[0]<=t[0]<t[2]<=c[2] and c[1]<=t[1]<t[3]<=c[3], 'E_ANNOTATION_SCHEMA', key)

    def pixel_identity(self, key):
        need(key in self.rows, 'E_ASSET_REF', str(key))
        return {k:self.rows[key]['identity'][k] for k in ['mode','width','height','pixel_sha256']}

    def field(self, key, row, column, code='E_EVIDENCE_MISMATCH'):
        need(key in self.annotations, 'E_ASSET_REF', str(key))
        found = [f for f in self.annotations[key]['fields'] if f['row']==row and f['column']==column]
        need(len(found)==1, code, key, row=row, column=column)
        return found[0]

    def crop_box(self, original, crop):
        """Infer a translation from reviewed corresponding regions, then check every pixel."""
        offsets = set()
        for field in self.annotations[crop]['fields']:
            source = self.field(original,field['row'],field['column'],'E_UNKNOWN_WITNESS')
            need(source['value']==field['value'], 'E_UNKNOWN_WITNESS', crop)
            offset = (source['text_box'][0]-field['text_box'][0], source['text_box'][1]-field['text_box'][1])
            offsets.add(offset)
            for name in ['text_box','cell_box']:
                translated = [source[name][i]-offset[i%2] for i in range(4)]
                need(translated==field[name], 'E_UNKNOWN_WITNESS', crop, kind='region_translation')
        need(len(offsets)==1, 'E_UNKNOWN_WITNESS', crop, kind='unambiguous_translation')
        x,y = next(iter(offsets));im=self.images[crop];parent=self.images[original]
        box = [x,y,x+im.width,y+im.height]
        need(0<=x and 0<=y and box[2]<=parent.width and box[3]<=parent.height, 'E_UNKNOWN_WITNESS', crop)
        need(parent.crop(tuple(box)).tobytes()==im.tobytes(), 'E_UNKNOWN_WITNESS', crop, original=original)
        return box


def message_occurrences(messages, store, where, prefix=False):
    need(isinstance(messages,list) and len(messages)>=2, 'E_ROLE_SEQUENCE', where)
    for i,m in enumerate(messages):
        keys(m,['role','content'],f'{where}.messages.{i}')
    need(messages[0]['role']=='system', 'E_ROLE_SEQUENCE', where)
    need(messages[-1]['role']==('user' if prefix else 'assistant'),
         'E_PREF_CONDITION' if prefix else 'E_FINAL_ASSISTANT', where)
    occurrences, visible_before_assistant = [], {}
    for i,m in enumerate(messages):
        wanted='system' if i==0 else ('user' if i%2 else 'assistant')
        need(m['role']==wanted, 'E_ROLE_SEQUENCE', where, message=i)
        if wanted in ['system','assistant']:
            text_ok(m['content'],f'{where}.messages.{i}', 'E_ASSISTANT_CONTENT' if wanted=='assistant' else 'E_SCHEMA')
            if wanted=='assistant':visible_before_assistant[i]=len(occurrences)
            continue
        content=m['content']
        need(isinstance(content,list) and content, 'E_SCHEMA', where, message=i)
        text_count=0
        for j,item in enumerate(content):
            need(isinstance(item,dict), 'E_SCHEMA', where)
            if item.get('type')=='image':
                keys(item,['type','asset_id'],where)
                key=item['asset_id']
                need(isinstance(key,str) and key in store.rows, 'E_ASSET_REF', where, asset_id=key)
                need(store.rows[key]['allowed_in_model'], 'E_AUDIT_ONLY_ASSET', where, asset_id=key)
                occurrences.append(dict(index=len(occurrences),message=i,content=j,asset_id=key,
                                        identity=store.pixel_identity(key)))
            else:
                keys(item,['type','text'],where)
                need(item['type']=='text', 'E_SCHEMA', where)
                text_ok(item['text'],where);text_count+=1
        need(text_count>0, 'E_SCHEMA', where, kind='user_text_required')
    return occurrences,visible_before_assistant


def normalized_messages(messages, store):
    normalized=copy.deepcopy(messages)
    for message in normalized:
        if message['role']=='user':
            for item in message['content']:
                if item['type']=='image':item['image_identity']=store.pixel_identity(item.pop('asset_id'))
    return normalized


def unknown_witness(store, observed, originals, row, column, crops=None):
    need(isinstance(originals,list) and len(originals)==2 and len(set(originals))==2,
         'E_UNKNOWN_WITNESS', observed, kind='two_distinct_originals')
    need(all(key in store.rows for key in originals), 'E_UNKNOWN_WITNESS', observed)
    need(not any(f['row']==row and f['column']==column for f in store.annotations[observed]['fields']),
         'E_UNKNOWN_WITNESS', observed, kind='queried_field_visible')
    values=[store.field(key,row,column,'E_UNKNOWN_WITNESS')['value'] for key in originals]
    need(values[0]!=values[1], 'E_UNKNOWN_WITNESS', observed, hidden_values=values)
    boxes=[store.crop_box(key,observed) for key in originals]
    if crops is not None:
        need(isinstance(crops,list) and len(crops)==2 and all(key in store.rows for key in crops), 'E_UNKNOWN_WITNESS', observed)
        for original,crop in zip(originals,crops):
            need(store.pixel_identity(crop)==store.pixel_identity(observed), 'E_UNKNOWN_WITNESS', observed, crop=crop)
            store.crop_box(original,crop)
    return dict(observed=observed,originals=originals,hidden_values=values,source_boxes=boxes,same_visible_pixels=True)


def audit_graph(bundle, store, source_map, occurrences):
    relation=bundle['relations'];keys(relation,['nodes','edges'],'relations')
    nodes=index_rows(relation['nodes'],'relation_nodes')
    need(isinstance(relation['edges'],list), 'E_SCHEMA', 'relations.edges')
    text_nodes={'text:'+s['group'] for s in source_map.values() if s['kind']=='authored_text'}
    need(set(nodes)==set(store.rows)|text_nodes, 'E_GRAPH_NODES', 'relations')
    splits=bundle['splits'];need(isinstance(splits,dict), 'E_SCHEMA', 'splits')
    parent={key:key for key in nodes};edges=[]
    def find(key):
        while parent[key]!=key:
            parent[key]=parent[parent[key]];key=parent[key]
        return key
    def join(a,b,kind,origin):
        need(a in nodes and b in nodes, 'E_ASSET_REF', origin, nodes=[a,b])
        parent[find(a)]=find(b)
        edges.append(dict(a=a,b=b,kind=kind,origin=origin))
    for key,n in nodes.items():
        keys(n,['id','group','kind'],key)
        need(n['group'] in splits and splits[n['group']] in ['train','dev','test'], 'E_SPLIT_COMPONENT', key)
        if key in store.rows:
            need(n['group']==store.rows[key]['group'] and n['kind']=='image', 'E_GRAPH_NODES', key)
        else:need(n['kind']=='text_source', 'E_GRAPH_NODES', key)
    for edge in relation['edges']:
        keys(edge,['a','b','kind'],'relations.edge')
        join(edge['a'],edge['b'],edge['kind'],'declared_relation')
    for key,row in store.rows.items():
        if row['parent'] is not None:join(key,row['parent'],'parent',key)
    associated={}
    for kind,rows in [('sft',bundle['records']),('preference',bundle['preferences'])]:
        for row in rows:
            refs=[x['asset_id'] for x in occurrences[(kind,row['id'])][0]]
            if kind=='sft':
                for evidence in row['evidence']:
                    if evidence.get('kind')=='unknown':refs+=evidence.get('witness_assets',[])+evidence.get('witness_crops',[])
            else:refs+=row.get('witness_specification',{}).get('originals',[])
            if not refs:refs=['text:'+row['group']]
            for key in refs:need(key in nodes,'E_ASSET_REF',row['id'],asset_id=key)
            for key in refs[1:]:join(refs[0],key,'sample_association',row['id'])
            associated[(kind,row['id'])]=refs
    components=defaultdict(list)
    for key in nodes:components[find(key)].append(key)
    component_by_node={};reports=[]
    for members in components.values():
        members=sorted(members);groups={nodes[key]['group'] for key in members}
        member_splits={splits[g] for g in groups}
        need(len(member_splits)==1, 'E_SPLIT_COMPONENT', 'graph', groups=sorted(groups),splits=sorted(member_splits),nodes=members)
        need(len(groups)==1, 'E_GROUP_COMPONENT', 'graph', groups=sorted(groups),nodes=members)
        label=members[0]
        for key in members:component_by_node[key]=label
        reports.append(dict(id=label,group=next(iter(groups)),split=next(iter(member_splits)),nodes=members))
    for kind,rows in [('sft',bundle['records']),('preference',bundle['preferences'])]:
        for row in rows:
            refs=associated[(kind,row['id'])]
            need(all(nodes[k]['group']==row['group'] for k in refs), 'E_GROUP_COMPONENT', row['id'])
    return reports,edges,component_by_node,associated


def evidence_trace(record, store, occurrence_data):
    occurrences,visible=occurrence_data
    evidence=record['evidence']
    need(isinstance(evidence,list), 'E_EVIDENCE_MISMATCH', record['id'])
    need([e.get('assistant_message') for e in evidence]==list(visible), 'E_EVIDENCE_MISMATCH', record['id'],kind='one_evidence_per_assistant')
    output=[]
    for ev in evidence:
        mi=ev['assistant_message'];answer=record['messages'][mi]['content'];kind=ev.get('kind');fields=[]
        for claim in ev.get('claims',[]):
            keys(claim,['occurrence','row','column','value'],record['id']+'.claim')
            integer(claim['occurrence'],record['id']);integer(claim['row'],record['id'],1);integer(claim['value'],record['id'])
            need(claim['occurrence']<visible[mi], 'E_FUTURE_EVIDENCE', record['id'],assistant_message=mi,occurrence=claim['occurrence'])
            key=occurrences[claim['occurrence']]['asset_id']
            field=store.field(key,claim['row'],claim['column'])
            need(field['value']==claim['value'], 'E_EVIDENCE_MISMATCH', record['id'],asset=key,claim=claim,visible_value=field['value'])
            fields.append(dict(asset_id=key,**field))
        detail={}
        if kind=='field':
            need(len(fields)==1,'E_EVIDENCE_MISMATCH',record['id'])
            supported=f"{fields[0]['column']}是{fields[0]['value']}。"
            need(answer==supported,'E_EVIDENCE_MISMATCH',record['id'],answer=answer,supported_answer=supported)
        elif kind=='comparison':
            need(len(fields)==2,'E_EVIDENCE_MISMATCH',record['id'])
            a,b=[f['value'] for f in fields]
            need(a!=b,'E_EVIDENCE_MISMATCH',record['id'],kind='unequal_comparison_required')
            larger=fields[0 if a>b else 1]['asset_id'];page=store.annotations[larger].get('page')
            supported=f'第{page}页更大，差{abs(a-b)}。'
            need(answer==supported,'E_EVIDENCE_MISMATCH',record['id'],answer=answer,supported_answer=supported)
            detail=dict(larger_page=page,difference=abs(a-b))
        elif kind=='ordered_fields':
            need(len(fields)==2 and [c['occurrence'] for c in ev['claims']]==[0,1],'E_EVIDENCE_MISMATCH',record['id'])
            supported=f"第一张是{fields[0]['value']}，第二张是{fields[1]['value']}。"
            need(answer==supported,'E_EVIDENCE_MISMATCH',record['id'],answer=answer,supported_answer=supported)
        elif kind=='region':
            need(len(fields)==1,'E_EVIDENCE_MISMATCH',record['id'])
            f=fields[0];ann=store.annotations[f['asset_id']]
            need(ev.get('page')==ann.get('page') and ann.get('highlighted_field')==dict(row=f['row'],column=f['column']),
                 'E_EVIDENCE_MISMATCH',record['id'],kind='page_row_column_association')
            supported=dict(page=ann['page'],row=f['row'],column=f['column'],value=f['value'])
            need(strict_json(answer,record['id'])==supported,'E_EVIDENCE_MISMATCH',record['id'],supported_answer=supported)
        elif kind=='unknown':
            index=ev.get('observed_occurrence');integer(index,record['id']);integer(ev.get('row'),record['id'],1)
            need(index<visible[mi],'E_FUTURE_EVIDENCE',record['id'])
            key=occurrences[index]['asset_id'];column=ev.get('missing_column')
            detail=unknown_witness(store,key,ev.get('witness_assets'),ev['row'],column,ev.get('witness_crops'))
            need(answer==f'无法确定，{column}列未显示。','E_EVIDENCE_MISMATCH',record['id'])
        elif kind=='text':
            integer(ev.get('value'),record['id'])
            texts=[i['text'] for i in record['messages'][mi-1]['content'] if i['type']=='text']
            numbers=re.findall(r'数字(-?\d+)',''.join(texts))
            need(numbers==[str(ev['value'])] and ev.get('visible_in_question') is True,'E_EVIDENCE_MISMATCH',record['id'])
            need(strict_json(answer,record['id'])==dict(value=ev['value']),'E_EVIDENCE_MISMATCH',record['id'])
        else:raise AuditError('E_EVIDENCE_MISMATCH',record['id'],kind=kind)
        output.append(dict(assistant_message=mi,kind=kind,answer=answer,visible_occurrences=visible[mi],fields=fields,detail=detail))
    return output


def review_matches(reviews, kind, payload, decision):
    sha=digest(payload)
    found=[e['id'] for e in reviews['entries'] if e['kind']==kind and e['payload_sha256']==sha and e['decision']==decision]
    return sha,found


def preference_trace(pair, store, occurrence_data, reviews, splits):
    where=pair['id']
    if pair['decision']=='needs_review':
        need(pair['eligible_for_training_now'] is False and pair['data_review_allows_training'] is False,
             'E_PREF_STATE',where)
        return dict(id=where,status='withheld',code='E_PREF_REVIEW',reason=pair['reason'],data_review_allows_training=False)
    need(pair['decision']=='chosen_preferred','E_PREF_STATE',where)
    for name in ['chosen','rejected']:text_ok(pair.get(name),where+'.'+name,'E_PREF_EVIDENCE')
    need(pair['chosen']!=pair['rejected'],'E_PREF_IDENTICAL',where)
    edits=pair['edits'];need(isinstance(edits,list),'E_EDIT_REPLAY',where)
    if pair['feedback_kind']=='segment_correction':
        need(bool(edits),'E_EDIT_REPLAY',where)
        last_a=last_b=0
        for edit in edits:
            keys(edit,['rejected_span','chosen_span','before','after','dimension','evidence_asset'],where,code='E_EDIT_REPLAY')
            r,w=edit['rejected_span'],edit['chosen_span']
            need(isinstance(r,list) and isinstance(w,list) and len(r)==len(w)==2 and all(type(v) is int for v in r+w),'E_EDIT_REPLAY',where)
            a,b=r;c,d=w
            need(last_a<=a<=b<=len(pair['rejected']) and last_b<=c<=d<=len(pair['chosen']) and (a<b or c<d),'E_EDIT_REPLAY',where)
            need(pair['rejected'][a:b]==edit['before'] and pair['chosen'][c:d]==edit['after'],'E_EDIT_REPLAY',where)
            need(edit['evidence_asset'] in pair['image_occurrences'],'E_EDIT_REPLAY',where)
            last_a,last_b=b,d
        replay=pair['rejected']
        for edit in reversed(edits):
            a,b=edit['rejected_span'];replay=replay[:a]+edit['after']+replay[b:]
        need(replay==pair['chosen'],'E_EDIT_REPLAY',where)
    else:need(pair['feedback_kind']=='response_preference' and not edits,'E_PREF_EVIDENCE',where)
    last_text=''.join(i['text'] for i in pair['condition'][-1]['content'] if i['type']=='text')
    need(last_text==pair['question'],'E_PREF_CONDITION',where)
    facts=pair['required_visible_facts'];need(isinstance(facts,dict),'E_PREF_EVIDENCE',where)
    for asset,required in facts.items():
        need(asset in pair['image_occurrences'] and isinstance(required,dict),'E_PREF_EVIDENCE',where)
        ann=store.annotations[asset]
        if 'page' in required:
            need(type(required['page']) is int and ann.get('page')==required['page'],'E_PREF_EVIDENCE',where)
        if 'row' in required:
            need(type(required['row']) is int and required['row']>0,'E_PREF_EVIDENCE',where)
        for col in ['VALUE','DETAIL']:
            if col in required:
                actual=store.field(asset,required.get('row',1),col,'E_PREF_EVIDENCE')
                need(type(required[col]) is int and actual['value']==required[col],'E_PREF_EVIDENCE',where)
        if required.get('VALUE_visible') is False:
            need(not any(f['column']=='VALUE' for f in ann['fields']),'E_PREF_EVIDENCE',where)
    witness=None
    if 'witness_specification' in pair:
        w=pair['witness_specification'];observed=pair['image_occurrences'][0]
        witness=unknown_witness(store,observed,w['originals'],1,'VALUE')
        need(witness['hidden_values']==w['original_VALUE'] and not set(w['originals'])&set(pair['image_occurrences']), 'E_PREF_EVIDENCE',where)
    need(pair['review_status']=='author_asset_reviewed','E_PREF_EVIDENCE',where)
    excluded={'id','condition','review_status','eligible_for_training_now','encoding_status','data_review_allows_training'}
    payload={k:v for k,v in pair.items() if k not in excluded}
    payload['condition']=normalized_messages(pair['condition'],store)
    sha,matched=review_matches(reviews,'preference',payload,'chosen_preferred')
    need(bool(matched),'E_PREF_EVIDENCE',where,kind='review_identity',payload_sha256=sha)
    need(pair['planned_split']==splits[pair['group']], 'E_PREF_SPLIT',where)
    data_ready=pair['planned_split']=='train'
    need(pair['data_review_allows_training'] is data_ready,'E_PREF_STATE',where)
    need(pair['encoding_status']=='not_run' and pair['eligible_for_training_now'] is False,'E_PREF_STATE',where,
         reason='Data audit alone cannot approve model encoding.')
    return dict(id=where,status='accepted',split=pair['planned_split'],feedback_kind=pair['feedback_kind'],
                occurrences=occurrence_data[0],edit_count=len(edits),witness=witness,
                review_sha256=sha,review_ids=matched,data_review_allows_training=data_ready,
                eligible_for_training_now=False,encoding_status='not_run')


def audit_dataset(bundle, data_dir, cache=None):
    trace=[]
    try:
        return _audit_dataset(bundle,data_dir,cache or PixelCache(),trace)
    except AuditError as error:
        error.trace=trace
        raise


def _audit_dataset(bundle, data_dir, cache, trace):
    keys(bundle,['assets','annotations','sources','relations','splits','reviews','records','preferences'],'bundle')
    assets=index_rows(bundle['assets'],'assets');sources=index_rows(bundle['sources'],'sources')
    records=index_rows(bundle['records'],'records');preferences=index_rows(bundle['preferences'],'preferences')
    for source in sources.values():
        # A missing authorization field is diagnosed as a license failure, not generic shape.
        string(source.get('license'),source['id'],'E_SOURCE_LICENSE')
        need(source['license']=='CC-BY-NC-SA-4.0' and source.get('external_content') is False,'E_SOURCE_LICENSE',source['id'])
        keys(source,['id','group','kind','license','author','basis','external_content'],source['id'])
        need(source['kind'] in ['authored_notebook','authored_text'],'E_SCHEMA',source['id'])
        for name in ['group','author','basis']:string(source[name],source['id']+'.'+name)
    for label,rows in [('assets',assets),('records',records),('preferences',preferences)]:
        for row in rows.values():
            need(row.get('source_id') in sources,'E_SOURCE_REF',row['id'])
            need(row.get('group')==sources[row['source_id']]['group'],'E_SOURCE_REF',row['id'])
    for row in records.values():
        keys(row,['id','group','source_id','task','messages','image_order','evidence','review_status'],row['id'])
        need(isinstance(row['evidence'],list) and all(isinstance(e,dict) for e in row['evidence']),'E_SCHEMA',row['id'])
    for row in preferences.values():
        keys(row,['id','group','source_id','planned_split','feedback_kind','decision','eligible_for_training_now',
                  'image_occurrences','required_visible_facts','question','edits','reason','condition','review_status',
                  'data_review_allows_training','encoding_status'],row['id'],
             ['chosen','rejected','responses','witness_specification'])
    reviews=bundle['reviews'];keys(reviews,['hash_format','sft_payload','preference_payload','entries'],'reviews')
    need(isinstance(reviews['entries'],list),'E_SCHEMA','reviews.entries')
    for entry in reviews['entries']:
        keys(entry,['kind','id','payload_sha256','decision','method'],'review_entry')
    trace.append(dict(stage='schema_sources_unique_ids',status='passed',sources=len(sources)))
    store=AssetStore(assets,bundle['annotations'],data_dir,cache)
    trace.append(dict(stage='asset_bytes_pixels_annotations',status='passed',assets=len(assets)))
    occurrence_data={}
    for kind,rows in [('sft',records),('preference',preferences)]:
        for key,row in rows.items():
            data=message_occurrences(row['messages' if kind=='sft' else 'condition'],store,key,prefix=kind=='preference')
            declared=row['image_order' if kind=='sft' else 'image_occurrences']
            need(isinstance(declared,list) and declared==[x['asset_id'] for x in data[0]],'E_OCCURRENCE_ORDER',key,
                 actual=[x['asset_id'] for x in data[0]],declared=declared)
            occurrence_data[(kind,key)]=data
    trace.append(dict(stage='roles_text_ordered_occurrences',status='passed'))
    components,edges,component_by_node,associated=audit_graph(bundle,store,sources,occurrence_data)
    trace.append(dict(stage='relation_components_splits',status='passed',components=len(components)))
    conditions={};canonical_ids={};merged=defaultdict(list)
    for key,row in records.items():
        condition=dict(component=component_by_node[associated[('sft',key)][0]],
                       messages=normalized_messages(row['messages'][:-1],store))
        signature=digest(condition);answer=row['messages'][-1]['content']
        if signature in conditions:
            kept=conditions[signature]
            need(answer==records[kept]['messages'][-1]['content'],'E_ANSWER_CONFLICT',key,other_record=kept)
        else:conditions[signature]=key
        kept=conditions[signature];canonical_ids[key]=kept;merged[kept].append(key)
    trace.append(dict(stage='task_duplicates_conflicts',status='passed',canonical_records=len(conditions)))
    record_results=[]
    for key,row in records.items():
        evidence=evidence_trace(row,store,occurrence_data[('sft',key)])
        payload={k:row[k] for k in ['group','source_id','task','evidence']}
        payload['messages']=normalized_messages(row['messages'],store)
        sha,matched=review_matches(reviews,'sft',payload,'approved')
        need(row['review_status']=='approved' and bool(matched),'E_REVIEW_IDENTITY',key,payload_sha256=sha)
        record_results.append(dict(id=key,status='accepted' if canonical_ids[key]==key else 'merged',
            canonical_id=canonical_ids[key],source_id=row['source_id'],split=bundle['splits'][row['group']],
            group=row['group'],task=row['task'],occurrences=occurrence_data[('sft',key)][0],
            evidence=evidence,review_sha256=sha,review_ids=matched))
    trace.append(dict(stage='sft_evidence_review_identity',status='passed',records=len(record_results)))
    pref_results=[preference_trace(row,store,occurrence_data[('preference',key)],reviews,bundle['splits']) for key,row in preferences.items()]
    trace.append(dict(stage='preference_decision_edits_evidence_review',status='passed',checked=len(pref_results)))
    kept=[r for r in record_results if r['status']=='accepted']
    split_counts={}
    for split in ['train','dev','test']:
        selected=[r for r in kept if r['split']==split]
        split_counts[split]=dict(records=len(selected),image_occurrences=sum(len(r['occurrences']) for r in selected),
                                 assistant_turns=sum(len(r['evidence']) for r in selected))
    duplicates={}
    for name,identity_fields in [('byte',['sha256']),('pixel',['mode','width','height','pixel_sha256'])]:
        groups=defaultdict(list)
        for key,row in assets.items():groups[tuple(row['identity'][k] for k in identity_fields)].append(key)
        duplicates[name]=[dict(assets=ids,same_component=len({component_by_node[k] for k in ids})==1)
                          for ids in groups.values() if len(ids)>1]
    merged_groups=[ids for ids in merged.values() if len(ids)>1]
    summary=dict(records=len(kept),input_records=len(records),sources=len(sources),assets=len(assets),
        image_occurrences=sum(len(r['occurrences']) for r in kept),assistant_turns=sum(len(r['evidence']) for r in kept),
        messages_including_system=sum(len(records[r['id']]['messages']) for r in kept),
        connected_components=len(components),graph_nodes=len(bundle['relations']['nodes']),
        preferences_accepted=sum(p['status']=='accepted' for p in pref_results),
        preferences_withheld=sum(p['status']=='withheld' for p in pref_results),
        preferences_data_training_eligible=sum(p['data_review_allows_training'] for p in pref_results),
        preferences_encoding_approved=0,distinct_questions_kept=sum(bool(r['occurrences']) for r in kept),
        pure_text_kept=sum(not r['occurrences'] for r in kept),split_counts=split_counts)
    return dict(status='accepted_merged' if merged_groups else 'accepted',summary=summary,
                trace=trace,assets=store.checked,asset_duplicate_groups=duplicates,
                components=components,edges=edges,records=record_results,preferences=pref_results,
                merged_record_groups=merged_groups,
                merged_ids=[key for group in merged_groups for key in group],
                limits='Closed authored-data and provenance audit only; no OCR, tokenizer, model, training or independent review.')
