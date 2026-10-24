"""Role-bound readers of the already split immutable data; no renderer import."""
from pathlib import Path
import io, json, random
import numpy as np
from PIL import Image
import torch
from protocol import ROOT, SPEC, canonical, digest, encode, safe_path, validate_public
from read_audit import Audit

def require(ok, message):
    if not ok:
        raise ValueError(message)

def integer(value, low, high):
    return type(value) is int and low <= value <= high

class Data:
    def __init__(self, root, role):
        require(role in ['train', 'val', 'generate', 'score'], 'data role')
        self.root = Path(root).resolve()
        self.role = role
        self.split = role if role in ['train', 'val'] else 'test'
        self.audit = Audit(self.root)
        self.allowed = {'manifest.json', 'public/' + self.split + '.jsonl'}
        if role != 'generate':
            self.allowed.add('private/targets-' + self.split + '.jsonl')
        with self.audit.scope(role, [self.root / 'manifest.json']):
            raw = (self.root / 'manifest.json').read_bytes()
        self.manifest = json.loads(raw)
        require(self.manifest['complete'] and self.manifest['version'] == SPEC['version'], 'data schema')
        self.identity = digest(raw)
        self.index = {r['path']: r for r in self.manifest['files']}
        require(len(self.index) == len(self.manifest['files']), 'duplicate manifest path')
        self._public = None
        self._truth = None
        self._images = {}

    def read_bytes(self, name, ids=()):
        require(name in self.allowed and name in self.index, 'file not allowed for role ' + self.role)
        path = safe_path(self.root, name)
        with self.audit.scope(self.role, [path], ids):
            raw = path.read_bytes()
        record = self.index[name]
        require(len(raw) == record['bytes'] and digest(raw) == record['sha256'], 'data file digest: ' + name)
        return raw

    def public(self):
        if self._public is None:
            rows = [json.loads(s) for s in self.read_bytes('public/' + self.split + '.jsonl').splitlines()]
            for row in rows:
                validate_public(row)
                self.allowed.update([row['source'], row['mirror']])
            ids = [r['id'] for r in rows]
            require(len(ids) == SPEC['expected_splits'][self.split] and ids == sorted(set(ids)), 'public coverage/order')
            self._public = {r['id']: r for r in rows}
        return list(self._public.values())

    def selected(self, selection):
        require(selection in ['full', 'diagnostic'], 'request selection')
        rows = self.public()
        if selection == 'full':
            return rows
        require(self.split in ['val', 'test'], 'diagnostic selection split')
        plan = json.loads((ROOT / 'diagnostic-requests-v1.json').read_bytes())
        ids = plan[self.split]
        require(len(ids) == len(set(ids)) == 8 and set(ids) <= set(self._public), 'frozen diagnostic IDs')
        return [self._public[i] for i in ids]

    def truths(self):
        require(self.role != 'generate', 'generation cannot read targets')
        if self._truth is None:
            self.public()
            rows = [json.loads(s) for s in self.read_bytes('private/targets-' + self.split + '.jsonl').splitlines()]
            require([r['id'] for r in rows] == list(self._public), 'target coverage/order')
            for row in rows:
                require(len(row['target_frames']) == len(row['target_sha256']) == 13, 'target frame count')
                require(all(p == 'frames/' + h + '.png' for p, h in zip(row['target_frames'], row['target_sha256'])), 'target identity paths')
                require(row['target_frames'][0] == self._public[row['id']]['source'], 'target first source')
                self.allowed.update(row['target_frames'])
                self.allowed.add(row['background_frame'])
            self._truth = {r['id']: r for r in rows}
        return self._truth

    def valid_row(self, row):
        self.public()
        require(type(row) is dict and row.get('id') in self._public and row == self._public[row['id']], 'unaltered public request')

    def image(self, name, sha, rid):
        require(name in self.allowed, 'image role boundary')
        key = (name, sha)
        if key not in self._images:
            raw = self.read_bytes(name, [rid])
            require(digest(raw) == sha, 'image record digest')
            with Image.open(io.BytesIO(raw)) as im:
                require(im.format == 'PNG' and im.mode == 'RGB' and im.size == (32, 32), 'RGB32 PNG')
                im.load()
                array = np.array(im, dtype=np.uint8)
            array.setflags(write=False)
            self._images[key] = array
        return self._images[key]

    def source(self, row, condition='correct'):
        self.valid_row(row)
        require(condition in ['correct', 'mirror'], 'condition mode')
        key = 'source' if condition == 'correct' else 'mirror'
        return self.image(row[key], row[key + '_sha256'], row['id'])

    def target(self, row):
        self.valid_row(row)
        truth = self.truths()[row['id']]
        return np.stack([self.image(p, h, row['id']) for p, h in zip(truth['target_frames'], truth['target_sha256'])])

    def background(self, row):
        self.valid_row(row)
        truth = self.truths()[row['id']]
        return self.image(truth['background_frame'], truth['background_sha256'], row['id'])

    def inputs(self, rows, condition='correct'):
        require(bool(rows), 'nonempty inputs')
        source = torch.stack([normalized(self.source(r, condition)) for r in rows])
        tokens = torch.tensor([encode(r['text']) for r in rows], dtype=torch.long)
        return source, tokens

    def batch(self, rows):
        require(self.role in ['train', 'val'], 'supervised role')
        source, tokens = self.inputs(rows)
        arrays = [self.target(r) for r in rows]
        target = torch.stack([torch.from_numpy(a.copy()).permute(3, 0, 1, 2).float() / 127.5 - 1 for a in arrays])
        masks = []
        for row, array in zip(rows, arrays):
            color = np.array(SPEC['colors'][self.truths()[row['id']]['color']], dtype=np.uint8)
            mask = (array == color).all(-1)
            require(np.all(mask.sum((1, 2)) == 19), 'training boat mask')
            masks.append(torch.from_numpy(mask.copy()))
        return {'source': source, 'tokens': tokens, 'target': target,
                'mask': torch.stack(masks), 'ids': [r['id'] for r in rows]}

def normalized(array):
    return torch.from_numpy(array.copy()).permute(2, 0, 1).float() / 127.5 - 1

class Sampler:
    def __init__(self, ids, seed):
        self.ids = list(ids)
        self.seed = seed
        self.rng = random.Random(seed)
        self.order = list(range(len(ids)))
        self.rng.shuffle(self.order)
        self.position = self.epoch = self.drawn = 0

    def next(self, count):
        require(integer(count, 0, 1000000), 'sample count')
        result = []
        for _ in range(count):
            if self.position == len(self.ids):
                self.epoch += 1
                self.rng.shuffle(self.order)
                self.position = 0
            result.append(self.ids[self.order[self.position]])
            self.position += 1
            self.drawn += 1
        return result

    def state(self):
        return {'order': list(self.order), 'position': self.position, 'epoch': self.epoch,
                'drawn': self.drawn, 'rng': self.rng.getstate()}

    def restore(self, state, expected_drawn):
        require(type(state) is dict and set(state) == {'order', 'position', 'epoch', 'drawn', 'rng'}, 'sampler fields')
        require(integer(state['drawn'], 0, 1000000) and state['drawn'] == expected_drawn, 'sampler draw count')
        expected = Sampler(self.ids, self.seed)
        expected.next(expected_drawn)
        require(state == expected.state(), 'sampler order/cursor/RNG differs from deterministic replay')
        self.order = list(state['order'])
        self.position, self.epoch, self.drawn = state['position'], state['epoch'], state['drawn']
        self.rng.setstate(state['rng'])
