"""Recheck the book's grid with imgaug, independent of any third-party notebook."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from io import BytesIO
import json
import warnings
import sys
import platform
import importlib.metadata as md
from unittest.mock import patch
from collections import Counter
import imgaug

import numpy as np
from PIL import Image
import imgaug.augmenters as iaa


def digest(b):
    return sha256(b).hexdigest()


def fixture(root):
    folder = 'labs/97-image-inputs/'
    file = 'fixtures/grid.png'
    z = root/'docs/public/labs/vision-alignment/vision-alignment.zip'
    assert digest(z.read_bytes()) == '1c20cec1264776f8ce3579aea95924634ea952dfd0f18b4869dbd81dc2cf5fb4'
    with ZipFile(z) as archive:
        base = 'vision-alignment/' + folder
        grid = archive.read(base + file)
        assert grid == archive.read(base + 'results/reference-v1/input-copy/' + file)
    assert digest(grid) == '9510bb0214b92e6b6e219a0ad1979b6cd7066dd4c004ca57f56efc51cf55d315'
    assert grid == (root/folder/file).read_bytes()
    with Image.open(BytesIO(grid)) as img:
        assert img.mode == 'RGB' and img.size == (4, 3)
        out = np.asarray(img)
    assert out.dtype == np.uint8 and out.shape == (3, 4, 3)
    assert out.tolist() == [[[10*i, 5*i, 255-10*i] for i in range(4*y+1, 4*y+5)] for y in range(3)]
    return out


def sample(op, a, call):
    """Observe how many images actually reach the JPEG encoder without changing it."""
    writes = []
    original = Image.Image.save

    def observe(img, fp, *args, **kwargs):
        writes.append([img.mode, *img.size, kwargs.get('quality')])
        return original(img, fp, *args, **kwargs)

    inputs = {'one': {'image': a}, 'raw': {'images': a},
              'batch': {'images': a[None, ...]}, 'list': {'images': [a]}}
    with patch.object(Image.Image, 'save', observe), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result = np.asarray(op(**inputs[call]))
    kinds = Counter(w.category.__name__ for w in caught)
    suspicious = kinds['SuspiciousMultiImageShapeWarning']
    assert suspicious == int(call == 'raw' and a.shape[-1] == 3)
    assert set(kinds) <= {'SuspiciousMultiImageShapeWarning', 'DeprecationWarning'}
    if call in ('list', 'batch'):
        assert result.shape == (1, *a.shape)
        result = result[0]
    assert result.shape == a.shape and result.dtype == a.dtype
    return result, dict(warnings=dict(kinds), jpegSaves=writes, sha256=digest(result.tobytes()),
                        corner=result[0, 0].tolist())


def trial(a, jpeg=False):
    op = iaa.JpegCompression(compression=70) if jpeg else iaa.Fliplr(1.0)
    snap = a.copy()
    arrays, report = {}, {}
    for call in ('one', 'raw', 'batch', 'list'):
        b, obs = sample(op, a.copy(), call)
        arrays[call], report[call] = b, obs
        if jpeg:
            h, w, c = a.shape
            assert c == 3
            expected = [['L', c, w, 31]] * h if call == 'raw' else [['RGB', w, h, 31]]
            assert obs['jpegSaves'] == expected
        else:
            expected = snap[:, :, ::-1] if call == 'raw' else snap[:, ::-1, :]
            assert np.array_equal(b, expected)
            assert not obs['jpegSaves']
            obs['samples'] = b.tolist()
    assert np.array_equal(arrays['one'], arrays['batch'])
    assert np.array_equal(arrays['one'], arrays['list'])
    diff = arrays['one'] != arrays['raw']
    assert diff.any() and np.array_equal(a, snap)
    return dict(shape=list(a.shape), original=digest(snap.tobytes()), results=report,
                differentNumbers=int(diff.sum()), differentGroups=int(diff.any(axis=-1).sum()))


def main():
    root = Path(__file__).resolve().parents[2]
    a = fixture(root)
    doc = json.loads((root/'docs/.vitepress/theme/data/image-input-examples.json').read_bytes())
    first, = [x for x in doc['examples'] if x['id'] == 'I01']
    assert first['stages'][0]['samples'] == a.tolist()
    rgba = np.concatenate((a, np.full((*a.shape[:2], 1), 255, dtype=np.uint8)), axis=-1)
    tiled = np.tile(a, (11, 8, 1))[:32]
    assert tiled.shape == (32, 32, 3)
    rows = {'rgb': trial(a), 'rgba': trial(rgba), 'jpeg': trial(a, True),
            'jpeg32': trial(tiled, True)}
    # Reproduce the same inputs in a different order to check the fixed parameters.
    assert trial(tiled, True) == rows['jpeg32'] and trial(a, True) == rows['jpeg']
    assert trial(rgba) == rows['rgba'] and trial(a) == rows['rgb']
    packages = 'imgaug numpy opencv-python pillow scikit-image imageio tifffile shapely lazy-loader scipy six matplotlib networkx packaging'
    code = Path(imgaug.__file__).parent
    files = ['augmenters/base.py', 'augmenters/meta.py', 'augmentables/normalization.py',
             'augmenters/flip.py', 'augmenters/arithmetic.py']
    obj = dict(program=digest(Path(__file__).read_bytes()), python=platform.python_version(),
               platform=sys.platform, versions={k:md.version(k) for k in packages.split()},
               library={n:digest((code/n).read_bytes()) for n in files}, trials=rows)
    assert obj['versions']['imgaug'] == '0.4.0'
    out = Path(__file__).with_suffix('.json')
    if out.exists():
        assert json.loads(out.read_bytes()) == obj, 'Inspect the environment and results separately'
    else:
        with out.open('x', encoding='utf8', newline='\n') as f:
            json.dump(obj, f, indent=2)
            f.write('\n')
    for k, r in rows.items():
        print(k, r['differentNumbers'], r['differentGroups'],
              r['results']['one']['corner'], r['results']['raw']['corner'])


if __name__ == '__main__':
    main()
