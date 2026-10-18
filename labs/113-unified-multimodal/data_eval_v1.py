"""Original synthetic scenes and task-specific evaluation; no model execution."""
from pathlib import Path
import argparse
from collections import Counter, defaultdict
import hashlib
import itertools
import json
import math

HERE = Path(__file__).resolve().parent
PALETTE = {'red': (200, 40, 40), 'green': (40, 200, 40), 'blue': (40, 40, 200)}
POSITIONS = {'top_left': (2, 2), 'top_right': (10, 2), 'bottom_left': (2, 10), 'bottom_right': (10, 10)}
BRIGHTNESS = {'dim': .5, 'bright': 1.}
PATTERNS = ['solid', 'checker']
SEEDS = [11, 29, 47, 83]


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    return {'file': path.name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def dump(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def dump_lines(path, values):
    Path(path).write_text(''.join(json.dumps(v, ensure_ascii=False, allow_nan=False)+'\n' for v in values), encoding='utf-8')


def read_lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def split_for(family):
    return 'train' if family < 8 else 'validation' if family < 10 else 'test'


def scene_id(s):
    return f"f{s['family']:02}-{s['color']}-{s['brightness']}-{s['position']}-{s['pattern']}"


def render(s):
    gray = 8+2*s['family']
    image = [[[gray]*3 for _ in range(16)] for _ in range(16)]
    x, y = POSITIONS[s['position']]
    for v in range(4):
        for u in range(4):
            shade = .75 if s['pattern'] == 'checker' and (u+v) % 2 else 1.
            image[y+v][x+u] = [int(c*BRIGHTNESS[s['brightness']]*shade) for c in PALETTE[s['color']]]
    return image


def flatten(image):
    return [v for row in image for pixel in row for v in pixel]


def pixel_hash(image):
    return hashlib.sha256(bytes(flatten(image))).hexdigest()


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    scenes, requests = [], []
    for family, color, brightness, position, pattern in itertools.product(range(12), PALETTE, BRIGHTNESS, POSITIONS, PATTERNS):
        s = dict(family=family, color=color, brightness=brightness, position=position, pattern=pattern, split=split_for(family))
        s['scene_id'] = scene_id(s)
        s['pixel_sha256'] = pixel_hash(render(s))
        scenes.append(s)
        shared = {'split': s['split'], 'group_id': f'family-{family:02}'}
        for attribute in ['color', 'brightness', 'position', 'pattern']:
            requests.append({**shared, 'request_id': s['scene_id']+'/q-'+attribute, 'task': 'Q', 'attribute': attribute,
                             'input': {'image_scene_id': s['scene_id'], 'text': 'Return only the square '+attribute+'.'},
                             'target': {'answer': s[attribute]}})
        requests.append({**shared, 'request_id': s['scene_id']+'/r', 'task': 'R',
                         'input': {'image_scene_id': s['scene_id'], 'text': 'Reconstruct this image.'},
                         'target': {'scene_id': s['scene_id']}})
        edited = {**s, 'brightness': 'dim' if brightness == 'bright' else 'bright'}
        requests.append({**shared, 'request_id': s['scene_id']+'/e', 'task': 'E',
                         'input': {'image_scene_id': s['scene_id'], 'text': 'Toggle the square brightness; preserve everything else.'},
                         'target': {'scene_id': scene_id(edited)}})
        if s['split'] == 'train':
            condition = dict(color=color, position=position, pattern=pattern)
            requests.append({**shared, 'request_id': s['scene_id']+'/g-train', 'task': 'G',
                             'input': {'condition': condition, 'text': generation_text(condition)},
                             'target': {'scene_id': s['scene_id']}})
    for split, color, position, pattern in itertools.product(['validation', 'test'], PALETTE, POSITIONS, PATTERNS):
        condition = dict(color=color, position=position, pattern=pattern)
        group = '/'.join([color, position, pattern])
        for seed in SEEDS:
            requests.append({'split': split, 'group_id': group, 'request_id': f'{split}/g/{group}/{seed}', 'task': 'G',
                             'sample_seed': seed, 'rng_stream': split+'/generation/'+group+'/'+str(seed),
                             'input': {'condition': condition, 'text': generation_text(condition)},
                             'target': {'criteria': condition, 'brightness_allowed': list(BRIGHTNESS)}})
    dump_lines(output/'scenes.jsonl', scenes)
    dump_lines(output/'requests.jsonl', requests)
    manifest = {'schema': 'lab113-data-v1', 'scenes': len(scenes), 'requests': len(requests),
                'scene_splits': dict(Counter(s['split'] for s in scenes)),
                'request_splits': dict(Counter(r['split'] for r in requests)),
                'identities': [identity(output/f) for f in ['scenes.jsonl', 'requests.jsonl']],
                'sources': [identity(__file__), identity(HERE/'DATA_AND_EVALUATION_V1.md')],
                'model_runs': 0, 'training_runs': 0, 'generation_runs': 0}
    dump(output/'manifest.json', manifest)
    return manifest


def generation_text(c):
    return 'Draw a '+c['color']+' '+c['pattern']+' square at '+c['position']+'. Brightness and background are unspecified.'


def load_data(directory):
    directory = Path(directory)
    manifest = json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    if manifest['schema'] != 'lab113-data-v1':
        raise ValueError('wrong data schema')
    for entry in manifest['identities']:
        if identity(directory/entry['file']) != entry:
            raise ValueError('data identity mismatch')
    scenes = read_lines(directory/'scenes.jsonl')
    requests = read_lines(directory/'requests.jsonl')
    if len({s['scene_id'] for s in scenes}) != len(scenes) or len({r['request_id'] for r in requests}) != len(requests):
        raise ValueError('duplicate source IDs')
    for s in scenes:
        if pixel_hash(render(s)) != s['pixel_sha256']:
            raise ValueError('pixel identity mismatch')
    return {s['scene_id']: s for s in scenes}, requests


def valid_rgb(image):
    return (isinstance(image, list) and len(image) == 16 and
            all(isinstance(row, list) and len(row) == 16 and
                all(isinstance(p, list) and len(p) == 3 and
                    all(type(v) is int and 0 <= v <= 255 for v in p) for p in row) for row in image))


def parse_square(image):
    points = [(x, y) for y, row in enumerate(image) for x, p in enumerate(row) if max(p)-min(p) >= 40]
    if len(points) != 16:
        return {'valid': False, 'reason': 'foreground_count', 'count': len(points)}
    x0, y0 = min(x for x, y in points), min(y for x, y in points)
    if set(points) != {(x0+x, y0+y) for x in range(4) for y in range(4)}:
        return {'valid': False, 'reason': 'not_a_4x4_square'}
    positions = [name for name, xy in POSITIONS.items() if xy == (x0, y0)]
    if not positions:
        return {'valid': False, 'reason': 'position'}
    position = positions[0]
    matches = []
    for color, brightness, pattern in itertools.product(PALETTE, BRIGHTNESS, PATTERNS):
        s = dict(family=0, color=color, brightness=brightness, position=position, pattern=pattern)
        template = render(s)
        error = max(abs(image[y0+y][x0+x][c]-template[y0+y][x0+x][c])
                    for y in range(4) for x in range(4) for c in range(3))
        matches.append((error, color, brightness, pattern))
    matches.sort()
    if matches[0][0] > 12 or matches[0][0] == matches[1][0]:
        return {'valid': False, 'reason': 'template_mismatch_or_tie', 'error': matches[0][0]}
    error, color, brightness, pattern = matches[0]
    return dict(valid=True, color=color, brightness=brightness, pattern=pattern, position=position, max_error=error)


def mse(a, b):
    return sum((x-y)**2 for x, y in zip(flatten(a), flatten(b)))/768


def evaluate(scenes, requests, predictions, split):
    expected = {r['request_id']: r for r in requests if r['split'] == split}
    supplied = {}
    for pred in predictions:
        key = pred['request_id']
        if key not in expected or key in supplied:
            raise ValueError('unknown, wrong-split or duplicate request_id: '+str(key))
        supplied[key] = pred
    rows = []
    for key, request in expected.items():
        pred = supplied.get(key)
        row = {'request_id': key, 'task': request['task'], 'group_id': request['group_id'],
               'attribute': request.get('attribute'), 'format_valid': False, 'success': False,
               'status': 'missing' if pred is None else pred.get('status', 'invalid_status')}
        if pred is None or pred.get('status') != 'ok':
            row['reason'] = 'missing' if pred is None else pred.get('reason', 'output_error')
            rows.append(row)
            continue
        if request['task'] == 'Q':
            row['format_valid'] = isinstance(pred.get('answer'), str)
            row['answer'] = pred.get('answer') if row['format_valid'] else None
            row['success'] = row['format_valid'] and pred['answer'] == request['target']['answer']
        else:
            image = pred.get('image')
            row['format_valid'] = valid_rgb(image)
            if not row['format_valid']:
                row['reason'] = 'invalid_RGB_format'
                rows.append(row)
                continue
            row['pixel_sha256'] = pixel_hash(image)
            parsed = parse_square(image)
            row['parsed'] = parsed
            if request['task'] == 'G':
                criteria = request['target']['criteria']
                row['success'] = parsed['valid'] and all(parsed[k] == v for k, v in criteria.items())
            else:
                target = scenes[request['target']['scene_id']]
                target_image = render(target)
                row['mse_RGB'] = mse(image, target_image)
                if request['task'] == 'R':
                    row['success'] = image == target_image
                else:
                    original = scenes[request['input']['image_scene_id']]
                    original_image = render(original)
                    x0, y0 = POSITIONS[original['position']]
                    outside = [abs(image[y][x][c]-original_image[y][x][c])
                               for y in range(16) for x in range(16) for c in range(3)
                               if not (x0 <= x < x0+4 and y0 <= y < y0+4)]
                    row['outside_mae_RGB'] = sum(outside)/len(outside)
                    row['outside_max_RGB'] = max(outside)
                    row['success'] = (parsed['valid'] and all(parsed[k] == target[k] for k in ['color', 'brightness', 'pattern', 'position'])
                                      and row['outside_max_RGB'] <= 2)
        rows.append(row)
    buckets = defaultdict(list)
    for row in rows:
        buckets[row['task']].append(row)
        if row['task'] == 'Q':
            buckets['Q/'+row['attribute']].append(row)
    summaries = {}
    for task, group in buckets.items():
        valid = [r for r in group if r['format_valid']]
        measured = [r['mse_RGB'] for r in group if 'mse_RGB' in r]
        n, nv, ok = len(group), len(valid), sum(r['success'] for r in group)
        summaries[task] = {'requests': n, 'format_valid': nv, 'successes': ok,
                           'success_rate_all': ok/n, 'success_rate_given_format': ok/nv if nv else None,
                           'status_counts': dict(Counter(r['status'] for r in group)),
                           'mse_mean_given_format': sum(measured)/len(measured) if measured else None,
                           'mse_count': len(measured)}
    generated = defaultdict(list)
    for row in rows:
        if row['task'] == 'G':
            generated[row['group_id']].append(row)
    diversity = {}
    for group, values in generated.items():
        valid = [v for v in values if v['success']]
        counts = Counter(v['parsed']['brightness'] for v in valid)
        diversity[group] = {'requests': len(values), 'valid': len(valid), 'valid_rate': len(valid)/len(values),
                            'brightness_counts': dict(counts), 'brightness_coverage': len(counts),
                            'bright_frequency_given_valid': counts['bright']/len(valid) if valid else None,
                            'unique_hashes_given_valid': len({v['pixel_sha256'] for v in valid})}
    return {'split': split, 'requests': len(expected), 'predictions_received': len(predictions),
            'tasks': summaries, 'generation_conditions': diversity, 'rows': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    build_cmd = sub.add_parser('build')
    build_cmd.add_argument('--output', required=True)
    eval_cmd = sub.add_parser('evaluate')
    eval_cmd.add_argument('--data', required=True)
    eval_cmd.add_argument('--predictions', required=True)
    eval_cmd.add_argument('--split', choices=['validation', 'test'], required=True)
    eval_cmd.add_argument('--output', required=True)
    args = parser.parse_args()
    if args.command == 'build':
        result = build(args.output)
    else:
        output = Path(args.output)
        output.mkdir(parents=True, exist_ok=False)
        scenes, requests = load_data(args.data)
        try:
            result = evaluate(scenes, requests, read_lines(args.predictions), args.split)
            result['identities'] = [identity(Path(args.data)/'manifest.json'), identity(args.predictions), identity(__file__)]
            dump(output/'report.json', result)
        except Exception as error:
            dump(output/'failure.json', {'error': repr(error)})
            raise
    print(json.dumps({k: v for k, v in result.items() if k not in ['rows', 'generation_conditions']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
