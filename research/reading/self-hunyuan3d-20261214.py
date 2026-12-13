"""Recheck the Hunyuan3D-2 illustrations, links, code excerpts and independent loopback experiment."""
import ast
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess

from PIL import Image
from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, blob, digest, read, rows, verified

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl',
                       'self-hunyuan-a13b-20261214.jsonl']
CACHE = ROOT/'.references'/STEM
REV = 'f8db63096c8282cb27354314d896feba5ba6ff8a'


def references(c):
    js = D/(STEM+'-links.mjs')
    targets = [(r['path'], i) for i, r in c.media.items() if r['repository'] == SELF]
    sources, inputs = [], []
    for (repo, path), row in sorted(c.documents.items()):
        if repo != SELF or not path.endswith(('.md', '.ipynb')):
            continue
        b = verified(row)
        inputs.append((path, digest(b)))
        if path.endswith('.md'):
            sources.append(dict(path=path, cell=None, text=b.decode('utf-8-sig')))
        else:
            for k, cell in enumerate(json.loads(b)['cells']):
                if cell['cell_type'] == 'markdown':
                    sources.append(dict(path=path, cell=k, text=''.join(cell['source'])))
    payload = json.dumps(dict(targets=targets, sources=sources), ensure_ascii=False).encode()
    found = json.loads(subprocess.check_output(['node', str(js)], input=payload))
    refs = found['refs']
    old = {(i, r['path']) for _, i in targets for r in c.media[i].get('source_references', [])}
    new = {(r['row'], r['path']) for r in refs}
    missing = [r for r in refs if (r['row'], r['path']) not in old]
    return dict(parser=digest(js.read_bytes()), markdown_it=found['version'], files=len(inputs),
                source_sha256=digest(json.dumps(inputs, ensure_ascii=False).encode()),
                notebook_sections=sum(r['cell'] is not None for r in sources),
                targets=len(targets), pair_count=len(new), already_recorded=len(new & old),
                not_recovered=sorted(old-new), newly_found=missing,
                focus=[r for r in refs if 407 <= r['row'] <= 422])


def motion(c, link_map):
    notes = rows(D/(STEM+'-gif.jsonl'))
    assert [n['row'] for n in notes] == list(range(408, 414))
    clips = []
    for item in notes:
        i = item['row']
        source = c.media[i]
        b = verified(source)
        hashes, periods = [], []
        with Image.open(BytesIO(b)) as gif:
            assert gif.format == 'GIF' and gif.size == (500, 500) and gif.info['loop'] == 0
            for f in range(gif.n_frames):
                gif.seek(f)
                # Decode the composited frame. Retain no pixels in the report.
                hashes.append(digest(gif.convert('RGBA').tobytes()))
                periods.append(gif.info.get('duration'))
        n = len(hashes)
        assert periods == [40]*n
        assert n == (225 if i in (409, 410) else 151)
        assert (hashes[0] == hashes[-1]) == (n == 151)
        assert len(set(hashes)) == (225 if n == 225 else 150)
        viewed = [[0, 99], [100, 199], [200, 224]] if n == 225 else [[0, 99], [100, 150]]
        assert [k for lo, hi in viewed for k in range(lo, hi+1)] == list(range(n))
        clips.append(dict(row=i, blob=source['blob_sha'], sha256=digest(b), size=[500, 500], frames=n,
                          duration_ms=sum(periods), step_ms=40, distinct_rgba=len(set(hashes)),
                          same_first_last=hashes[0]==hashes[-1], frame_sequence=digest(''.join(hashes).encode()),
                          seen_as_thumbnails_px=118, viewed_inclusive=viewed, line=link_map[i]))
    assert sum(c['frames'] for c in clips) == 1054
    return clips


def verify_links(c):
    record = references(c)
    assert record['files'] == 360 and record['notebook_sections'] == 402 and record['targets'] == 884
    assert record['pair_count'] == 903 and record['already_recorded'] == 898
    assert [(r['row'], r['line']) for r in record['newly_found']] == [
        (294, 129), (410, 226), (412, 230), (522, 464), (522, 223)]
    (i, path), = record['not_recovered']
    assert i == 686 and '<!-- ![开启终端](images/01-3.png) -->' in verified(c.documents[SELF, path]).decode().splitlines()[11]
    image_lines = {r['row']: r['line'] for r in record['focus'] if r['kind'] == 'image'}
    assert len(record['focus']) == 16 and [image_lines[i] for i in range(407, 423)] == [
        111, 62, 117, 226, 166, 230, 220, 56, 37, 94, 58, 60, 62, 39, 66, 23]
    return record, image_lines


def inspect_sources(c, paths):
    download, examples, ui, server = [c.document(SELF, p).decode('utf-8-sig') for p in paths]
    assert all(x in download for x in ['56GB', '28GB', '23GB', '106GB'])
    excerpts = re.findall(r'^\x60{3}python\n(.*?)^\x60{3}', examples.replace('\r\n', '\n'), re.M | re.S)
    assert len(excerpts) == 6
    blocks = [ast.parse(s) for s in excerpts if 'from PIL import Image' in s]
    assert len(blocks) == 4
    # Four image loading branches, only inspecting the parsed code.
    guards = []
    for block in blocks:
        for node in ast.walk(block):
            body = getattr(node, 'body', None)
            if not isinstance(body, list):
                continue
            for before, after in zip(body, body[1:]):
                if isinstance(after, ast.If) and ast.unparse(after.test) == "image.mode == 'RGB'":
                    assert ast.unparse(before).endswith(".convert('RGBA')")
                    guards.append(after.lineno)
    assert len(guards) == 4
    statements = [ast.unparse(node) for node in blocks[-1].body]
    calls = [s.value for s in blocks[-1].body if isinstance(s, ast.Assign) and ast.unparse(s.targets[0]) == 'mesh']
    assert len(calls) == 2 and ast.unparse(calls[0]).startswith('pipeline(image=images,')
    assert ast.unparse(calls[1]) == "pipeline_texgen(mesh, image=images['front'])"
    assert any(s.startswith("images = {'front':") and "'left':" in s and "'back':" in s for s in statements)
    scripts = [s for s in ui.splitlines() if s.startswith('python3 gradio_app.py')]
    assert len(scripts) == 6 and scripts[:3] == scripts[3:] and all('-turbo ' in s for s in scripts)
    assert '--port 8080' in server and '-X POST "http://localhost:8080/generate"' in server and '-o test2.glb' in server
    with Image.open(BytesIO(verified(c.media[414]))) as image:
        assert image.mode == 'RGBA' and image.size == (494, 567)
        assert image.getextrema()[3] == (255, 255)
        opaque = image.getchannel('A').histogram()[255]
        assert opaque == 494*567
    primary = [
        ('hy3dgen/shapegen/preprocessors.py', 'code', '8a9cb9ea1591363fb77f4e02351a0f945e3bc1ab'),
        ('hy3dgen/shapegen/pipelines.py', 'code', 'fc8acc6a793264d50f62b5b69573c67dfe216d4b'),
        ('hy3dgen/texgen/pipelines.py', 'paint', '6d6b89f069572305e75e41edf0402f1a7034103a'),
        ('api_server.py', None, 'dd2895bf04d64203a98a2c8e3b7684bd5d34e735')]
    files = {}
    for name, group, oid in primary:
        root = ROOT/f'.references/hunyuan-3d-{group}-v1/Hunyuan3D-2' if group else CACHE
        data = (root/name).read_bytes()
        assert blob(data) == oid
        files[name] = data.decode('utf8')
    prep, shape, paint, api = files.values()
    assert 'mask = image[..., 3]' in prep and 'coords = np.nonzero(mask)' in prep
    assert all(f"'{name}': {i}" in prep for i, name in enumerate(('front', 'left', 'back', 'right')))
    assert 'output = self.image_processor(img)' in shape
    assert 'image = [image]' in paint and 'images_prompt, normal_maps + position_maps, camera_info' in paint
    assert 'self.candidate_camera_azims = [0, 90, 180, 270, 0, 180]' in paint
    assert all(s in api for s in ['@app.post("/generate")', 'return FileResponse(file_path)',
                                  "type = params.get('type', 'glb')", 'image = self.rembg(image)',
                                  'default=8081', 'return JSONResponse(ret, status_code=404)'])
    return dict(revision=REV, files={p:o for p, _, o in primary}, impossible_rgb_guards=len(guards),
                opaque_pixels=opaque, mesh_inputs=['front', 'left', 'back'], paint_inputs=['front'],
                image_416_rounded_g=[56, 23, 28], image_419_plain_s=1.462,
                image_419_textured_stages_s=[0.763, 9.155, 29.063])


def http():
    data = read(CACHE/'http.json')
    assert data['script'] == digest((D/(STEM+'-http.py')).read_bytes())
    assert data['loopback_only'] and not data['upstream_executed']
    assert [(r['status'], r['exit_code'], r['file_bytes'], r['check']) for r in data['cases']] == [
        (404, 0, 22, 'not glTF'), (404, 22, 22, 'not glTF'), (200, 0, 19, 'not glTF'),
        (200, 0, 380, 'header mismatch'), (200, 0, 48, 'no mesh entry'), (200, 0, 384, 'known triangle')]
    return data


def main():
    c = Corpus()
    names = sorted(p for repo, p in c.documents if repo == SELF and p.startswith('models/Hunyuan3D-2/') and p.endswith('.md'))
    facts = inspect_sources(c, names)
    parsed, mapping = verify_links(c)
    clips = motion(c, mapping)
    report = c.review(STEM+'.jsonl', PREVIOUS+[STEM+'-gif.jsonl'])
    assert len(report['sources']) == 4 and len(report['images']) == 10
    for im in report['images']:
        ref, = im['locations'][0]['refs']
        assert mapping[im['representative']] == ref['line']
    assert report['progress']['paths'] == 515 and report['progress']['outside'] == 1591
    report.update(script=digest(Path(__file__).read_bytes()), evidence=facts, links=parsed, clips=clips,
                  http=http(), executed_upstream=False, loaded_weights=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(sum(c['frames'] for c in clips), report['progress']['by_repository'])


if __name__ == '__main__':
    main()
