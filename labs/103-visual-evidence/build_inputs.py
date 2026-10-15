"""Render the prior authored specification once; this is not a model or scorer.

Creates inputs-v1 only when absent. Author review and freeze are separate steps.
Requires the observed Pillow 12.0.0 rasterizer; no external fonts or downloads.
"""
from pathlib import Path
from collections import Counter
import copy
import hashlib
import json
import platform

import PIL
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    assert PIL.__version__ == '12.0.0', 'Rasterizer changed; use a new reviewed material version.'
    source = HERE / 'author-spec-v1.json'
    assert identity(source)['sha256'] == 'e2e86c9d1e4285fea3066261ac1c74e77363ded3adddc0d1598791b8da35cd5b'
    spec = json.loads(source.read_text(encoding='utf-8'))
    out = HERE / 'inputs-v1'
    out.mkdir(exist_ok=False)
    (out / 'assets').mkdir()
    (out / 'review-sheets').mkdir()
    colors = {k: tuple(v) for k, v in spec['canvas']['colors'].items()}
    assets = []
    images = {}

    def ends(bounds):
        x0, y0, x1, y1 = bounds
        return x0, y0, x1 - 1, y1 - 1

    def glyph_text(draw, value, x, y, scale, color):
        for char in value:
            glyph = spec['glyphs'][char]
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == '1':
                        draw.rectangle(ends([x + col * scale, y + row * scale, x + (col + 1) * scale, y + (row + 1) * scale]), fill=color)
            x += spec['glyph_advance'] * scale

    def render(objects, edits, mask=None):
        objects = copy.deepcopy(objects)
        outer_color = 'border'
        for edit in edits:
            op = edit['op']
            if op == 'border_color':
                outer_color = edit['color']
            elif op in ('recolor', 'remove', 'translate', 'replace_text'):
                obj = next(x for x in objects if x['id'] == edit['id'])
                if op == 'recolor': obj['color'] = edit['color']
                elif op == 'remove': objects.remove(obj)
                elif op == 'replace_text': obj['text'] = edit['text']
                else:
                    dx, dy = edit['delta']
                    obj['bounds'] = [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(obj['bounds'])]
            elif op in ('bar_top', 'bar_color', 'tick_step'):
                chart = next(x for x in objects if x['type'] == 'bar_chart')
                if op == 'tick_step': chart['tick_step'] = edit['value']
                else:
                    bar = next(x for x in chart['bars'] if x['id'] == edit['id'])
                    if op == 'bar_top': bar['bounds'][1] = edit['y']
                    else: bar['color'] = edit['color']
            else:
                raise ValueError(op)
        im = Image.new('RGB', tuple(spec['canvas']['size']), tuple(spec['canvas']['background']))
        draw = ImageDraw.Draw(im)
        draw.rectangle(ends(spec['canvas']['outer_frame']), outline=colors[outer_color], width=spec['canvas']['outer_width'])
        draw.rectangle(ends(spec['canvas']['inner_frame']), outline=colors['border'], width=spec['canvas']['inner_width'])
        for obj in objects:
            kind = obj['type']
            if kind in ('ellipse', 'rectangle'):
                getattr(draw, kind)(ends(obj['bounds']), fill=colors[obj['color']])
            elif kind == 'polygon':
                draw.polygon([tuple(p) for p in obj['points']], fill=colors[obj['color']])
            elif kind == 'bitmap_text':
                glyph_text(draw, obj['text'], *obj['position'], obj['scale'], colors[obj['color']])
            elif kind == 'bar_chart':
                for bar in obj['bars']: draw.rectangle(ends(bar['bounds']), fill=colors[bar['color']])
                x, y = obj['axis_x'], obj['baseline_y']
                draw.line([(x, obj['top_y']), (x, y), (520, y)], fill=colors['ink'], width=2)
                for tick in range(obj['tick_count']):
                    ty = y - (y - obj['top_y']) * tick // (obj['tick_count'] - 1)
                    draw.line([(x - 8, ty), (x, ty)], fill=colors['ink'], width=2)
                    value = str(tick * obj['tick_step'])
                    width = (len(value) * spec['glyph_advance'] - 1) * obj['tick_scale']
                    glyph_text(draw, value, obj['tick_label_right'] - width, ty - 14, obj['tick_scale'], colors['ink'])
                for label in obj['labels']: glyph_text(draw, label['text'], *label['position'], label['scale'], colors[label['color']])
            else:
                raise ValueError(kind)
        if mask: draw.rectangle(ends(mask), fill=colors['mask'])
        return im

    def save_asset(key, family, im, allowed, derivation, *, ancillary=False):
        path = out / 'assets' / (key + '.png')
        metadata = PngImagePlugin.PngInfo()
        if ancillary: metadata.add_text('author_copy', 'pixel-identical alternative encoding')
        im.save(path, format='PNG', compress_level=6, pnginfo=metadata)
        images[key] = im
        assets.append(dict(id=key, family=family, path='assets/' + path.name, allowed_input=allowed, identity=identity(path), size=list(im.size), mode=im.mode, decoded_rgb_sha256=hashlib.sha256(im.tobytes()).hexdigest(), derivation=derivation))

    witnesses = []
    conditions = {}
    for family in spec['families']:
        fid = family['id']
        if fid == 'S06':
            for name, objects in family['cards'].items(): save_asset(fid + '-' + name, fid, render(objects, []), True, dict(author_card=name))
            conditions[fid] = {k: [fid + '-' + name for name in names] for k, names in family['conditions'].items()}
            continue
        for name in ['base', 'change', 'side']:
            edits = [] if name == 'base' else family[name]
            save_asset(fid + '-' + name, fid, render(family['objects'], edits), True, dict(author_variant=name, edits=edits))
        witness_edits = family.get('witness', family.get(family.get('witness_ref')))
        witness_key = fid + '-' + family['witness_ref'] if 'witness_ref' in family else fid + '-witness'
        if 'witness_ref' not in family: save_asset(witness_key, fid, render(family['objects'], witness_edits), False, dict(author_variant='hidden_witness', edits=witness_edits))
        for suffix, parent, edits, allowed in [('mask', fid + '-base', [], True), ('mask-witness', witness_key, witness_edits, False)]:
            save_asset(fid + '-' + suffix, fid, render(family['objects'], edits, family['mask']), allowed, dict(parent=parent, opaque_half_open=family['mask']))
        witnesses.append(dict(family=fid, originals=[fid + '-base', witness_key], masked=[fid + '-mask', fid + '-mask-witness'], rectangle=family['mask']))
        conditions[fid] = {k: [fid + '-' + k] for k in ['base', 'change', 'side', 'mask']}
        conditions[fid]['no_image'] = []
        if 'bytes' in family['gold']:
            save_asset(fid + '-bytes', fid, images[fid + '-base'], True, dict(parent=fid + '-base', operation='ancillary_text_only'), ancillary=True)
            conditions[fid]['bytes'] = [fid + '-bytes']

    records = []
    groups = []
    edges = []
    for family in spec['families']:
        fid = family['id']
        for qi, question in enumerate(family['questions']):
            members = []
            for condition, ordered_assets in conditions[fid].items():
                key = fid + '-' + question['id'] + '-' + condition
                gold = family['gold'][condition][qi]
                records.append(dict(id=key, family=fid, question_id=question['id'], condition=condition, answer_kind=question['kind'], question=spec['prompt_rules'] + '\n' + question['text'], image_order=ordered_assets, gold=gold, evidence_items=question['evidence'], provenance='authored_diagnostic_not_model_output'))
                members.append(key)
                if condition != 'base':
                    base_gold = family['gold']['base'][qi]
                    relation = 'insufficient_evidence' if gold == 'unknown' else 'invariant' if gold == base_gold else 'answer_change'
                    edges.append(dict(base=fid + '-' + question['id'] + '-base', changed=key, expected_relation=relation))
            groups.append(dict(id=fid + '-' + question['id'], family=fid, required_members=members))
    write(out / 'assets.json', assets)
    write(out / 'witnesses.json', witnesses)
    write(out / 'groups.json', groups)
    write(out / 'edges.json', edges)
    (out / 'records.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False, allow_nan=False) + '\n' for r in records), encoding='utf-8')

    for family in spec['families']:
        keys = [a['id'] for a in assets if a['family'] == family['id']]
        sheet = Image.new('RGB', (1920, ((len(keys) + 2) // 3) * 516), 'white')
        draw = ImageDraw.Draw(sheet)
        for i, key in enumerate(keys):
            x, y = i % 3 * 640, i // 3 * 516
            draw.text((x + 8, y + 4), key, fill='black', font=ImageFont.load_default(size=20))
            sheet.paste(images[key], (x, y + 36))
        sheet.save(out / 'review-sheets' / (family['id'] + '.png'))
    report = dict(status='built_awaiting_author_visual_review_not_frozen', python=platform.python_version(), pillow=PIL.__version__, author_spec=identity(source), builder=identity(Path(__file__)), counts=dict(assets=len(assets), records=len(records), groups=len(groups), edges=len(edges), image_occurrences=sum(len(r['image_order']) for r in records), text_only_records=sum(not r['image_order'] for r in records)), gold=dict(Counter('integer' if isinstance(r['gold'], int) else r['gold'] for r in records)), outputs=[identity(p) for p in sorted(out.rglob('*')) if p.is_file()])
    write(out / 'build-report.json', report)
    print(json.dumps(dict(status=report['status'], counts=report['counts'], gold=report['gold']), ensure_ascii=False))


if __name__ == '__main__':
    main()
