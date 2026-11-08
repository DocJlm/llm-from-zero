"""Replay published image geometry and inspect the fixed evaluation split on CPU."""
from __future__ import annotations
import ast
import __future__
from collections import Counter
from dataclasses import dataclass
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import correlation

import cv2
import numpy as np
from PIL import Image
import pyarrow.parquet as pq
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = json.loads((ROOT / 'research/manifests/pixtral-12b-primary-v1.json').read_bytes())
DATA = ROOT / MANIFEST['snapshot']


def verify_files():
    for name, identity in MANIFEST['source_files'].items():
        path = DATA / name
        assert path.stat().st_size == identity['bytes']
        with path.open('rb') as source:
            assert file_digest(source, 'sha256').hexdigest() == identity['sha256'], name


def definitions(filename, names, namespace):
    """Run only named, digest-checked definitions. Never load URL handling or a judge."""
    tree = ast.parse((DATA / filename).read_bytes())
    nodes = [n for n in tree.body if getattr(n, 'name', '') in names or
             (isinstance(n, ast.Assign) and any(getattr(t, 'id', '') in names for t in n.targets))]
    assert len(nodes) == len(names)
    tree.body = nodes
    exec(compile(tree, filename, 'exec', flags=__future__.annotations.compiler_flag, dont_inherit=True), namespace)
    return namespace


def encoder_checks(config):
    # Input is an in-memory PIL image. All geometry, channel normalization, resizing
    # and token creation use the upstream definitions with the local OpenCV backend.
    ns = definitions('image-tokenizer.py', {
        'DATASET_MEAN', 'DATASET_STD', 'ImageEncoding', 'SpecialImageIDs', 'ImageConfig',
        '_convert_to_rgb', 'normalize', 'transform_image', 'ImageEncoder'
    }, dict(dataclass=dataclass, np=np, Image=Image, cv2=cv2,
            image_from_chunk=lambda image: image, assert_opencv_installed=lambda: None))
    vision = config['vision_encoder']
    encoder = ns['ImageEncoder'](ns['ImageConfig'](vision['patch_size'], vision['image_size']),
                                 ns['SpecialImageIDs'](vision['image_token_id'],
                                                      vision['image_break_token_id'],
                                                      vision['image_end_token_id']))
    cases = []
    for w, h, cols, rows in [(16, 16, 1, 1), (17, 15, 2, 1), (15, 17, 1, 2),
                             (32, 64, 2, 4), (64, 32, 4, 2), (1024, 1024, 64, 64),
                             (1920, 1080, 64, 36), (1080, 1920, 36, 64),
                             (8192, 1, 64, 1), (1, 8192, 1, 64)]:
        image = Image.new('RGBA', (w, h), (20, 40, 60, 0))
        result = encoder(image)
        assert result.image.shape == (3, rows * 16, cols * 16)
        expected = []
        for row in range(rows):
            expected.extend([10] * cols)
            expected.append(13 if row == rows - 1 else 12)
        assert result.tokens == expected
        white = (1 - np.array(ns['DATASET_MEAN'])) / np.array(ns['DATASET_STD'])
        assert np.allclose(result.image[:, 0, 0], white, atol=1e-5)
        cases.append(dict(width=w, height=h, columns=cols, rows=rows, patches=cols*rows,
                          breaks=result.tokens.count(12), end=result.tokens.count(13),
                          decoder_slots=len(expected), pixel_shape=list(result.image.shape)))
    seat_inputs = ROOT / 'labs/167-seat-map-packing/inputs'
    seats = {}
    for name, columns, rows in [('A',4,2), ('B',2,4)]:
        path = seat_inputs / (name+'.png')
        with Image.open(path) as image:
            result = encoder(image)
            expected_rgb = np.asarray(image)[0,0] / 255
        normalized = (expected_rgb-np.array(ns['DATASET_MEAN'])) / np.array(ns['DATASET_STD'])
        assert np.allclose(result.image[:,0,0], normalized, atol=1e-5)
        ids = ([10]*columns+[12])*rows
        ids[-1] = 13
        assert result.tokens == ids
        seats[name] = dict(png_sha256=sha256(path.read_bytes()).hexdigest(), marker_ids=ids,
                           pixel_shape=list(result.image.shape))
    return cases, seats


def check_rotations():
    api = definitions('rope.py', {'precompute_freqs_cis_2d', 'apply_rotary_emb'}, {'torch': torch})
    phase = api['precompute_freqs_cis_2d'](64, 10, 10, 10_000)
    q = torch.arange(64, dtype=torch.float32).reshape(1, 1, 64)/64
    k = q.flip([-1])
    count = 0
    maximum = 0.0
    def dot(i, j, r, s):
        a, _ = api['apply_rotary_emb'](q, q, phase[i, j][None, :])
        _, b = api['apply_rotary_emb'](k, k, phase[r, s][None, :])
        return (a * b).sum().item()
    for i in range(4):
        for j in range(4):
            for dr, dc in ((0, 1), (1, 0), (2, 3), (3, 2)):
                before = dot(i, j, i+dr, j+dc)
                after = dot(i+2, j+1, i+dr+2, j+dc+1)
                maximum = max(maximum, abs(before-after))
                count += 1
    assert maximum < 1e-5
    assert abs(dot(0, 0, 0, 0) - (k*k).sum().item()) > 1
    return dict(translations=count, max_abs_error=maximum,
                example_q_dot_k=dot(0, 0, 0, 0), example_k_dot_k=(k*k).sum().item())


def dataset_counts():
    path = DATA / 'dataset-eval-00000-of-00001.parquet'
    categories, turn_lengths, turns_by_category = Counter(), Counter(), Counter()
    rows = []
    for batch in pq.ParquetFile(path).iter_batches(batch_size=8):
        for item in batch.to_pylist():
            messages = json.loads(item['conversation'])
            roles = [m['role'] for m in messages]
            n = len(roles)//2
            assert roles == ['user', 'assistant']*n and n > 0
            assert messages[0]['content'][0]['type'] == 'image'
            chunks = [c['type'] for m in messages for c in m['content']]
            assert chunks.count('image') == 1
            assert all(any(c.get('text') for c in m['content']) for m in messages)
            pixels = item['image']['bytes']
            with Image.open(BytesIO(pixels)) as image:
                image.load()
                dims = list(image.size)
            category = item['category']
            categories[category] += 1
            turns_by_category[category] += n
            turn_lengths[n] += 1
            rows.append(dict(row0=len(rows), category=category, turns=n, dimensions=dims,
                             image_sha256=sha256(pixels).hexdigest()))
    assert turn_lengths == {1:69, 2:18, 3:4, 4:1}
    assert categories == {'charts':21, 'tables':24, 'pdf_pages':19, 'diagrams':20, 'misc':8}
    assert sum(turns_by_category.values()) == 121
    return dict(conversations=len(rows), turns=121, categories=categories, turns_by_category=turns_by_category,
                length_histogram=turn_lengths, image_blobs=len({r['image_sha256'] for r in rows}), rows=rows)


def main():
    verify_files()
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    cases, seats = encoder_checks(json.loads((DATA / 'params.json').read_bytes()))
    # Table 2, only rows with a printed score in BOTH columns, no flexible-parser duplicate rows.
    table = {'Pixtral 12B':[6.05,1076], 'Qwen2-VL 7B':[5.45,1040],
             'Llama-3.2 11B':[4.79,1032], 'Claude-3 Haiku':[5.46,1000],
             'Gemini-1.5 Flash 8B':[5.93,1111], 'LLaVA-OneVision 72B':[4.95,992],
             'Qwen2-VL 72B':[6.59,1104], 'Llama-3.2 90B':[5.50,1071],
             'GPT-4o (0513)':[7.72,1208], 'Claude-3.5 Sonnet':[7.50,1189]}
    output = dict(geometry=cases, seat_fixtures=seats, rope=check_rotations(), dataset=dataset_counts(),
                  table2_published_score_pairs=table, printed_pair_pearson=correlation(*zip(*table.values())),
                  scope='CPU preprocessing, position rotations, image decode and schema counts. No model or judge requests.')
    (HERE / 'checks.json').write_bytes((json.dumps(output, ensure_ascii=False, indent=2)+'\n').encode())
    print(len(cases), output['rope'], output['dataset']['categories'], output['printed_pair_pearson'])


if __name__ == '__main__':
    main()
