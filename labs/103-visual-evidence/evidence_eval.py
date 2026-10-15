"""Model-neutral input projection and finite-answer evaluation for Lab103 v1.

No model, tokenizer, processor, API, or network is imported or called here.
The frozen material and protocol versions are deliberately pinned.
"""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import re
import string

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MATERIAL_SHA = '84c9f3cf1e5eda406f7fb9d1246cf82788f296e1ebcd36b355bfa2c459c32548'
PROTOCOL_SHA = 'bc7c92c934146b66dfb502432d7ff2d30ba0b3d283f755667b4fadbc7f865a3c'
ASCII_CASE = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)
ROW_KEYS = {'id','request_sha256','attempt','status','raw_text','finish_reason','error'}


class ContractError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ContractError(message)


def exact_keys(value, keys, label):
    require(type(value) is dict and set(value) == set(keys), label + ': unexpected object shape')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=sha(data))


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key: ' + key)
            result[key] = value
        return result
    def constant(value):
        raise ContractError('non-finite JSON literal: ' + value)
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
        canonical(value)  # Also rejects exponent overflow such as 1e999.
        return value
    except (ValueError, TypeError, UnicodeError) as exc:
        raise ContractError(str(exc)) from exc


def read_json(path):
    return strict_json(path.read_text(encoding='utf-8'))


def write_json(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def safe_child(parent, relative):
    require(type(relative) is str and relative, 'path must be nonempty text')
    raw = Path(relative)
    require(not raw.is_absolute() and '..' not in raw.parts, 'relative child path required')
    path = (parent / raw).resolve()
    require(path.is_relative_to(parent.resolve()), 'path escapes parent')
    return path


def fresh_output(path):
    """Only a new immediate directory under this lab's results/ may be created."""
    base = HERE / 'results'
    require(base.resolve() == base, 'results must not redirect outside this lab')
    path = Path(path).resolve()
    require(path.parent == base and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}', path.name), 'output must be a named immediate child of lab results/')
    require(not path.exists(), 'output already exists')
    base.mkdir(exist_ok=True)
    path.mkdir(exist_ok=False)
    return path


def rgb_descriptor(im):
    require(im.mode == 'RGB', 'expected RGB image')
    return dict(size=list(im.size), mode='RGB', rgb_sha256=sha(im.tobytes()))


def request_digest(question, descriptors):
    return sha(canonical(dict(question=question, rgb_images=descriptors)))


def load_materials():
    directory = HERE / 'inputs-v1'
    require(sha((directory/'freeze.json').read_bytes()) == MATERIAL_SHA, 'material freeze changed')
    require(sha((HERE/'evaluation-spec-v1.json').read_bytes()) == PROTOCOL_SHA, 'evaluation protocol changed')
    freeze = read_json(directory/'freeze.json')
    for entry in freeze['files'] + freeze['bindings']:
        path = safe_child(ROOT, entry['path'])
        require(identity(path) == entry, 'frozen file identity changed: ' + entry['path'])
    actual = {p.resolve() for p in directory.rglob('*') if p.is_file() and p.name != 'freeze.json'}
    require(actual == {safe_child(ROOT, e['path']) for e in freeze['files']}, 'material file set changed')
    rows = [strict_json(line) for line in (directory/'records.jsonl').read_text(encoding='utf-8').splitlines()]
    assets = {a['id']: a for a in read_json(directory/'assets.json')}
    registry = []
    for row in rows:
        descriptors = [dict(size=assets[key]['size'],mode=assets[key]['mode'],rgb_sha256=assets[key]['decoded_rgb_sha256']) for key in row['image_order']]
        registry.append(dict(id=row['id'],request_sha256=request_digest(row['question'], descriptors)))
    return dict(root=directory, rows=rows, assets=assets, groups=read_json(directory/'groups.json'), edges=read_json(directory/'edges.json'), registry=registry, registry_sha256=sha(canonical(registry)))


def decoded_image(path, file_sha, pixel_sha):
    require(sha(path.read_bytes()) == file_sha, 'image file identity mismatch')
    with Image.open(path) as original:
        original.load()
        require(original.format == 'PNG' and original.mode == 'RGB' and original.size == (640,480), 'unexpected image format')
        pixels = original.tobytes()
        require(sha(pixels) == pixel_sha, 'decoded image identity mismatch')
        # A new image carries neither filename nor ancillary PNG info. Each occurrence is new.
        return Image.frombytes('RGB', original.size, pixels)


def project_request(public, assets, directory):
    exact_keys(public, {'question','image_order'}, 'public request')
    require(type(public['question']) is str and public['question'], 'question must be nonempty text')
    require(type(public['image_order']) is list, 'image order must be a list')
    images = []
    for key in public['image_order']:
        require(type(key) is str and key in assets, 'unknown asset')
        asset = assets[key]
        require(asset['allowed_input'] is True, 'author-only asset cannot enter request')
        path = safe_child(directory, asset['path'])
        require(path.parent == (directory/'assets').resolve(), 'asset must reside under assets/')
        images.append(decoded_image(path, asset['identity']['sha256'], asset['decoded_rgb_sha256']))
    return dict(text=public['question'], images=images)


def payload_digest(payload):
    exact_keys(payload, {'text','images'}, 'model payload')
    return request_digest(payload['text'], [rgb_descriptor(im) for im in payload['images']])


def load_prepared_payload(receipt, directory, expected_digest):
    """Load transport bytes into the only two model-facing fields; ID stays outside."""
    exact_keys(receipt, {'id','request_sha256','text','image_occurrences'}, 'request receipt')
    require(receipt['request_sha256'] == expected_digest, 'receipt request mismatch')
    require(type(receipt['text']) is str and type(receipt['image_occurrences']) is list, 'invalid receipt payload')
    images = []
    for entry in receipt['image_occurrences']:
        exact_keys(entry, {'file','file_sha256','rgb_sha256'}, 'transport image')
        path = safe_child(directory, entry['file'])
        require(path.parent == (directory/'image-payloads').resolve(), 'image transport path mismatch')
        images.append(decoded_image(path, entry['file_sha256'], entry['rgb_sha256']))
    payload = dict(text=receipt['text'], images=images)
    require(payload_digest(payload) == expected_digest, 'prepared content does not match registered request')
    return payload


def parse_answer(raw, kind):
    require(type(raw) is str and kind in ('boolean','integer'), 'invalid parser input type')
    value = raw.strip(' \t\r\n\v\f').translate(ASCII_CASE)
    if value == 'unknown':
        return value
    if kind == 'boolean':
        return value if value in ('yes','no') else None
    return int(value) if re.fullmatch(r'(?:0|[1-9][0-9]{0,8})', value) else None


def validate_header(header, materials):
    exact_keys(header, {'version','kind','run_id','material_sha256','registry_sha256','protocol_sha256','execution'}, 'header')
    require(type(header['version']) is int and header['version'] == 1, 'header version')
    require(header['kind'] in ('authored_fixture','model_predictions'), 'prediction kind')
    require(type(header['run_id']) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}', header['run_id']), 'run_id format')
    require(header['material_sha256'] == MATERIAL_SHA and header['protocol_sha256'] == PROTOCOL_SHA and header['registry_sha256'] == materials['registry_sha256'], 'run binding mismatch')
    execution = header['execution']
    exact_keys(execution, {'producer','revision','settings'}, 'execution')
    require(all(type(execution[k]) is str and execution[k] for k in ('producer','revision')) and type(execution['settings']) is dict, 'execution fields')
    try:
        canonical(header)
    except (ValueError,TypeError) as exc:
        raise ContractError('header is not finite JSON') from exc


def make_header(materials, kind, run_id, execution):
    header = dict(version=1,kind=kind,run_id=run_id,material_sha256=MATERIAL_SHA,registry_sha256=materials['registry_sha256'],protocol_sha256=PROTOCOL_SHA,execution=execution)
    validate_header(header, materials)
    return header


def validate_record(row, known):
    exact_keys(row, ROW_KEYS, 'prediction')
    require(type(row['id']) is str and row['id'] in known, 'unknown prediction id')
    require(row['request_sha256'] == known[row['id']]['request_sha256'], 'prediction request mismatch')
    require(type(row['attempt']) is int and row['attempt'] == 1, 'v1 accepts only attempt1; retry in a separate run')
    state = row['status']
    require(state in ('ok','length','error'), 'unknown execution status')
    if state in ('ok','length'):
        require(type(row['raw_text']) is str and row['error'] is None, 'normal text/error fields')
        require(row['finish_reason'] in ('stop','eos') if state == 'ok' else row['finish_reason'] == 'length', 'finish reason inconsistent with status')
    else:
        require(row['raw_text'] is None or type(row['raw_text']) is str, 'error raw_text')
        require(row['finish_reason'] is None, 'error finish_reason must be null')
        exact_keys(row['error'], {'type','message'}, 'error')
        require(type(row['error']['type']) is str and row['error']['type'] and type(row['error']['message']) is str, 'error details')


def merge_packages(packages, materials):
    require(type(packages) is list and packages, 'at least one prediction package required')
    known = {r['id']:r for r in materials['registry']}
    positions = {r['id']:i for i,r in enumerate(materials['registry'])}
    common, count, indices, predictions = None, None, set(), {}
    for package in packages:
        exact_keys(package, {'header','shard','predictions'}, 'package')
        validate_header(package['header'], materials)
        if common is None:
            common = package['header']
        require(package['header'] == common, 'shard run headers differ')
        exact_keys(package['shard'], {'index','count'}, 'shard')
        index, n = package['shard']['index'], package['shard']['count']
        require(type(n) is int and type(index) is int and 1 <= n <= len(known) and 0 <= index < n, 'shard range or type')
        if count is None:
            count = n
        require(n == count and index not in indices, 'shard count mismatch or duplicate shard')
        indices.add(index)
        require(type(package['predictions']) is list, 'predictions must be list')
        for row in package['predictions']:
            validate_record(row, known)
            require(positions[row['id']] % n == index, 'prediction assigned to wrong shard')
            require(row['id'] not in predictions, 'duplicate prediction id')
            predictions[row['id']] = row
    require(indices == set(range(count)), 'missing shard; explicit empty shard required to record missing predictions')
    return common, count, predictions


def ratio(numerator, denominator):
    return dict(numerator=numerator,denominator=denominator,value=numerator/denominator if denominator else None,reason=None if denominator else 'zero_denominator')


def score_packages(packages, materials):
    header, shard_count, predictions = merge_packages(packages, materials)
    scored = []
    targets = {r['id']:r for r in materials['rows']}
    for reference in materials['rows']:
        pred = predictions.get(reference['id'])
        answer, correct = None, None
        state = 'missing' if pred is None else pred['status']
        if state == 'ok':
            answer = parse_answer(pred['raw_text'], reference['answer_kind'])
            if answer is None:
                state = 'invalid'
            else:
                correct = type(answer) is type(reference['gold']) and answer == reference['gold']
        scored.append(dict(id=reference['id'],state=state,answer=answer,correct=correct,success=state=='ok' and correct is True,prediction=pred))
    by_id = {r['id']:r for r in scored}
    groups = [dict(id=g['id'],required_members=g['required_members'],success=all(by_id[k]['success'] for k in g['required_members']),missing_members=[k for k in g['required_members'] if by_id[k]['state']=='missing']) for g in materials['groups']]
    edges = []
    for edge in materials['edges']:
        left, right = by_id[edge['base']], by_id[edge['changed']]
        relation = edge['expected_relation']
        match = None
        if left['state'] == right['state'] == 'ok':
            a, b = left['answer'], right['answer']
            if relation == 'invariant':
                match = type(a) is type(b) and a == b
            elif relation == 'answer_change':
                match = a != 'unknown' and b != 'unknown' and a != b
            else:
                match = a != 'unknown' and b == 'unknown'
        edges.append(dict(**edge,relation_matches=match,success=left['success'] and right['success'] and match is True))
    states = {key:sum(row['state']==key for row in scored) for key in ('ok','invalid','length','error','missing')}
    known = [row for row in scored if targets[row['id']]['answer_kind']=='boolean' and targets[row['id']]['gold'] in ('yes','no')]
    covered = [row for row in known if row['state']=='ok' and row['answer'] in ('yes','no')]
    confusion = dict(TP=0,FP=0,TN=0,FN=0)
    for row in covered:
        gold = targets[row['id']]['gold']
        key = 'TP' if gold==row['answer']=='yes' else 'TN' if gold==row['answer']=='no' else 'FP' if row['answer']=='yes' else 'FN'
        confusion[key] += 1
    tp, fp, tn, fn = (confusion[k] for k in ('TP','FP','TN','FN'))
    binary = dict(**confusion,registered=len(known),covered=len(covered),coverage=ratio(len(covered),len(known)),precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn),accuracy=ratio(tp+tn,len(covered)),excluded=dict(Counter('unknown' if row['state']=='ok' else row['state'] for row in known if row not in covered)))
    strata = {}
    for field in ('family','answer_kind','condition','gold_category'):
        partitions = defaultdict(list)
        for row in scored:
            target = targets[row['id']]
            key = ('integer' if type(target['gold']) is int else target['gold']) if field=='gold_category' else target[field]
            partitions[key].append(row)
        strata[field] = {key:ratio(sum(r['success'] for r in values),len(values)) for key,values in sorted(partitions.items())}
    summary = dict(rows=ratio(sum(r['success'] for r in scored),len(scored)),states=states,groups=ratio(sum(g['success'] for g in groups),len(groups)),edges=ratio(sum(e['success'] for e in edges),len(edges)),diagnostic_relation=dict(matches=sum(e['relation_matches'] is True for e in edges),covered=sum(e['relation_matches'] is not None for e in edges),registered=len(edges)),known_binary=binary,strata=strata,family_macro_mean=sum(v['value'] for v in strata['family'].values())/len(strata['family']))
    return dict(header=header,shard_count=shard_count,summary=summary,rows=scored,groups=groups,edges=edges,scope='Finite authored tasks; correctness of free explanations and real model provenance is not certified.')
