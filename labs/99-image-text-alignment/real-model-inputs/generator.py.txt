"""Original deterministic geometry/captions for encoder input controls, not scores."""
from pathlib import Path
import hashlib
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'labs/99-image-text-alignment/real-model-inputs'


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind+data) & 0xffffffff)


def png(width, height, rgb):
    rows = b''.join(b'\0'+rgb[y*width*3:(y+1)*width*3] for y in range(height))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


def save_json(name, obj):
    with (OUT/name).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(obj, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write('\n')


def identity(path):
    return dict(path=path.relative_to(OUT).as_posix(), bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    OUT.mkdir(exist_ok=False)
    (OUT/'images').mkdir()
    (OUT/'generator.py.txt').write_bytes(Path(__file__).read_bytes())
    colors = [('red', '红色', (220, 45, 45)), ('green', '绿色', (35, 150, 65)), ('blue', '蓝色', (40, 90, 215))]
    shapes = [('circle', '圆形'), ('square', '正方形')]
    views = [('center', 256, 256, 128, 128), ('left_landscape', 384, 256, 72, 128)]
    images, captions, rgb_frames = [], [], []
    for color, zh_color, fill in colors:
        for shape, zh_shape in shapes:
            concept = color+'_'+shape
            captions.append(dict(caption_id='text_'+concept, concept_id=concept,
                                 text=f'a {color} {shape}', translation=zh_color+zh_shape,
                                 templates=[f'a {color} {shape}', f'an image of a {color} {shape}',
                                            f'a drawing of a {color} {shape} on a white background']))
            for view, width, height, cx, cy in views:
                pixels = bytearray([255])*(width*height*3)
                painted = 0
                for y in range(height):
                    for x in range(width):
                        inside = ((x-cx)**2+(y-cy)**2 <= 48**2) if shape=='circle' else (cx-48 <= x < cx+48 and cy-48 <= y < cy+48)
                        if inside:
                            pos = (y*width+x)*3
                            pixels[pos:pos+3] = bytes(fill)
                            painted += 1
                image_id = concept+'_'+view
                path = OUT/'images'/(image_id+'.png')
                path.write_bytes(png(width, height, pixels))
                images.append(dict(image_id=image_id, concept_id=concept, source_group_id=concept,
                                   view=view, file=path.relative_to(OUT).as_posix(), width=width, height=height,
                                   mode='RGB', center=[cx,cy], radius_or_half_side=48,
                                   raster_rule='integer pixel centers; circle <= r^2, square half-open',
                                   foreground_rgb=list(fill), background_rgb=[255,255,255],
                                   foreground_pixels=painted, decoded_rgb_sha256=hashlib.sha256(pixels).hexdigest()))
                rgb_frames.append((width,height,bytes(pixels)))
    # Two columns (original views), six rows, white margins. No predictions or labels baked into pixels.
    sheet_width, sheet_height = 656, 6*272
    sheet = bytearray([235])*(sheet_width*sheet_height*3)
    for index, (width,height,pixels) in enumerate(rgb_frames):
        x0 = 0 if index % 2 == 0 else 272
        y0 = (index//2)*272
        for y in range(height):
            pos = ((y0+y)*sheet_width+x0)*3
            sheet[pos:pos+width*3] = pixels[y*width*3:(y+1)*width*3]
    (OUT/'contact-sheet.png').write_bytes(png(sheet_width,sheet_height,sheet))
    pairs = [dict(image_id=i['image_id'],caption_id=t['caption_id']) for i in images for t in captions if i['concept_id']==t['concept_id']]
    save_json('dataset.json', dict(version=1, purpose='authored input/geometry and multi-positive controls; not a generalization benchmark',
                                  images=images, captions=captions, positive_pairs=pairs,
                                  candidate_controls=dict(reverse_order=True,duplicate_caption_id=captions[0]['caption_id'],
                                                          duplicate_new_id='text_red_circle_duplicate'),
                                  metric_tie_rule='score descending then stable ID ascending',
                                  train_validation_split=None, model_outputs_present=False))
    save_json('manifest.json',dict(scope='original images and captions; no upstream assets; no predictions',
                                  file_count_excluding_manifest=15,
                                  files=[identity(p) for p in sorted(OUT.rglob('*')) if p.is_file()]))
    print(json.dumps(dict(images=len(images),captions=len(captions),positives=len(pairs),manifest=identity(OUT/'manifest.json')),ensure_ascii=False))


if __name__=='__main__':
    main()
