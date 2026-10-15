"""Check saved materials against prior author references; never render or score a model.

The checks do not replace the human review recorded in author-review-v1.md.
Output is created exclusively; a subsequent check must use a fresh output path.
"""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import platform

import PIL
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=digest(data))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if not output.is_relative_to(HERE) or output.exists() or not output.parent.is_dir():
        parser.error('Use a new report file under this lab, with an existing parent directory.')
    src = HERE / 'inputs-v1'
    spec = read(HERE / 'author-spec-v1.json')
    ref = read(HERE / 'author-reference-v1.json')
    assert identity(HERE / 'author-spec-v1.json')['sha256'] == 'e2e86c9d1e4285fea3066261ac1c74e77363ded3adddc0d1598791b8da35cd5b'
    assert identity(HERE / 'author-reference-v1.json')['sha256'] == '1d9481903af1d28defd0c8062b604360b1bd85c3731d79ac34189725d96bed6e'
    assets = read(src / 'assets.json')
    rows = [json.loads(line) for line in (src / 'records.jsonl').read_text(encoding='utf-8').splitlines()]
    groups = read(src / 'groups.json')
    edges = read(src / 'edges.json')
    witnesses = read(src / 'witnesses.json')
    build = read(src / 'build-report.json')
    checks = []

    def passed(name, **evidence):
        checks.append(dict(name=name, status='pass', **evidence))

    for entry in build['outputs']:
        assert identity(ROOT / entry['path']) == entry
    assert identity(HERE / 'build_inputs.py') == build['builder']
    assert identity(HERE / 'author-spec-v1.json') == build['author_spec']
    passed('builder_and_all_recorded_output_bytes', recorded_outputs=len(build['outputs']))

    by_asset = {a['id']: a for a in assets}
    assert len(by_asset) == len(assets) == ref['planned_assets']
    assert len({a['path'] for a in assets}) == len(assets)
    assert {p.resolve() for p in (src / 'assets').glob('*')} == {(src / a['path']).resolve() for a in assets}
    ims = {}
    for a in assets:
        path = (src / a['path']).resolve()
        assert path.is_relative_to(src / 'assets')
        assert identity(path) == a['identity']
        with Image.open(path) as im:
            im.load()
            assert im.format == 'PNG' and im.size == (640, 480) and im.mode == 'RGB'
            assert a['size'] == [640, 480] and a['mode'] == 'RGB'
            assert digest(im.tobytes()) == a['decoded_rgb_sha256']
            ims[a['id']] = im.copy()
        parent = a['derivation'].get('parent')
        if parent:
            assert parent in by_asset and by_asset[parent]['family'] == a['family']
        assert type(a['allowed_input']) is bool
    allowed = {a['id'] for a in assets if a['allowed_input']}
    assert len(allowed) == ref['model_allowed_assets']
    assert len(assets) - len(allowed) == ref['author_only_assets']
    passed('asset_identities_dimensions_permissions_and_parent_links', assets=len(assets), allowed=len(allowed), author_only=len(assets)-len(allowed))

    assert len(witnesses) == 5
    witness_evidence = []
    for w in witnesses:
        original, alternative = (ims[k] for k in w['originals'])
        masked, alternative_masked = (ims[k] for k in w['masked'])
        assert original.tobytes() != alternative.tobytes()
        assert masked.tobytes() == alternative_masked.tobytes()
        x0, y0, x1, y1 = w['rectangle']
        box = ImageChops.difference(original, alternative).getbbox()
        assert box and x0 <= box[0] < box[2] <= x1 and y0 <= box[1] < box[3] <= y1
        for parent, masked_image in [(original, masked), (alternative, alternative_masked)]:
            for crop in [(0,0,640,y0), (0,y1,640,480), (0,y0,x0,y1), (x1,y0,640,y1)]:
                assert parent.crop(crop).tobytes() == masked_image.crop(crop).tobytes()
            assert set(masked_image.crop((x0,y0,x1,y1)).getdata()) == {(180,180,180)}
        witness_evidence.append(dict(family=w['family'], original_difference_bbox=list(box), mask=w['rectangle'], masked_rgb_sha256=digest(masked.tobytes())))
    passed('five_hidden_alternatives_differ_only_under_opaque_mask', witnesses=witness_evidence)
    assert ims['S01-base'].tobytes() == ims['S01-bytes'].tobytes()
    assert by_asset['S01-base']['identity']['sha256'] != by_asset['S01-bytes']['identity']['sha256']
    passed('different_file_bytes_identical_decoded_pixels')

    def color_bbox(key, rgb):
        points = [(x,y) for y in range(480) for x in range(640) if ims[key].getpixel((x,y)) == rgb]
        return [min(x for x,y in points), min(y for x,y in points), max(x for x,y in points)+1, max(y for x,y in points)+1], len(points)

    # Independent literal reference, rather than reading these coordinates from the renderer.
    bbox, pixels = color_bbox('S03-base', (50,90,210))
    assert bbox == [288,332,352,396] and pixels == 4096
    positions = {}
    for key in ['S02-base','S02-change']:
        red, _ = color_bbox(key, (200,40,40))
        blue, _ = color_bbox(key, (50,90,210))
        positions[key] = dict(red=red, blue=blue)
    assert positions['S02-base'] == dict(red=[120,180,240,300],blue=[360,180,480,300])
    assert positions['S02-change'] == dict(red=[360,180,480,300],blue=[120,180,240,300])
    bar_runs = {}
    for key, expected in [('S05-base',[120,200]),('S05-change',[200,120]),('S05-side',[120,200]),('S05-mask',[120,200])]:
        rgb = (220,135,35) if key.endswith('side') else (50,90,210)
        runs = [sum(ims[key].getpixel((x,y)) == rgb for y in range(480)) for x in (270,430)]
        assert runs == expected
        bar_runs[key] = runs
    passed('independent_pixel_measurements', s03_blue_bbox=bbox, s03_blue_pixels=pixels, s02_positions=positions, s05_bar_height_pixels=bar_runs)

    by_row = {r['id']: r for r in rows}
    assert len(rows) == len(by_row) == ref['records']
    assert len(groups) == ref['question_groups'] and len({g['id'] for g in groups}) == len(groups)
    assert len(edges) == ref['base_to_each_other_condition_edges']
    assert Counter(m for g in groups for m in g['required_members']) == Counter(by_row.keys())
    expected_ids = set()
    for family in spec['families']:
        fid = family['id']
        for qi, q in enumerate(family['questions']):
            members = {fid+'-'+q['id']+'-'+condition for condition in family['gold']}
            group = next(g for g in groups if g['id'] == fid+'-'+q['id'])
            assert set(group['required_members']) == members and len(group['required_members']) == len(members)
            assert group['family'] == fid
            expected_ids.update(members)
            for condition, golds in family['gold'].items():
                r = by_row[fid+'-'+q['id']+'-'+condition]
                assert r['gold'] == golds[qi] and type(r['gold']) is type(golds[qi])
                assert r['question'] == spec['prompt_rules']+'\n'+q['text']
                assert r['family'] == fid and r['question_id'] == q['id'] and r['condition'] == condition
                assert r['answer_kind'] == q['kind'] and r['evidence_items'] == q['evidence']
                assert r['provenance'] == 'authored_diagnostic_not_model_output'
                assert r['gold'] in ('yes','no','unknown') if r['answer_kind'] == 'boolean' else (r['gold'] == 'unknown' or type(r['gold']) is int and r['gold'] >= 0)
                images = [fid+'-'+x for x in family['conditions'][condition]] if fid == 'S06' else [] if condition == 'no_image' else [fid+'-'+condition]
                assert r['image_order'] == images
    assert set(by_row) == expected_ids
    assert {a for r in rows for a in r['image_order']} == allowed
    assert sum(not r['image_order'] for r in rows) == ref['text_only_records']
    assert sum(bool(r['image_order']) for r in rows) == ref['visual_records']
    assert sum(len(r['image_order']) for r in rows) == ref['image_occurrences']
    assert len({r['family'] for r in rows}) == ref['families']
    assert dict(Counter(r['answer_kind'] for r in rows)) == ref['answer_kinds']
    gold_counts = Counter('integer' if type(r['gold']) is int else r['gold'] for r in rows)
    assert dict(gold_counts) == ref['gold']
    for fid, expected in ref['by_family'].items():
        subset = [r for r in rows if r['family'] == fid]
        actual = Counter('integer' if type(r['gold']) is int else r['gold'] for r in subset)
        assert len(subset) == expected['records']
        assert all(actual[key] == expected[key] for key in ('yes','no','integer','unknown'))
    passed('all_registered_questions_types_gold_and_order_match_prior_spec', records=len(rows), groups=len(groups), image_occurrences=ref['image_occurrences'], gold=dict(gold_counts))
    assert len({(e['base'],e['changed']) for e in edges}) == len(edges)
    expected_edges = {(g['id']+'-base',m) for g in groups for m in g['required_members'] if not m.endswith('-base')}
    assert {(e['base'],e['changed']) for e in edges} == expected_edges
    for e in edges:
        base, changed = by_row[e['base']], by_row[e['changed']]
        relation = 'insufficient_evidence' if changed['gold'] == 'unknown' else 'invariant' if changed['gold'] == base['gold'] else 'answer_change'
        assert e['expected_relation'] == relation
    passed('every_registered_base_edge_and_expected_relation', edges=len(edges), relations=dict(Counter(e['expected_relation'] for e in edges)))
    assert len(list((src/'review-sheets').glob('*.png'))) == 6
    report = dict(status='material_checks_passed_not_model_evaluation', python=platform.python_version(), pillow=PIL.__version__, checker=identity(Path(__file__)), author_references=[identity(HERE/name) for name in ['author-spec-v1.json','author-reference-v1.json']], checks=checks, inputs=[identity(p) for p in sorted(src.rglob('*')) if p.is_file()], limits=['Semantic review is separate; these assertions do not establish natural-image truth.', 'No scorer, processor, model, or generation was run.'])
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(status=report['status'], check_groups=len(checks), report=identity(output)), ensure_ascii=False))


if __name__ == '__main__':
    main()
