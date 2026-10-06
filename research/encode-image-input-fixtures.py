"""Encode already-declared original pixels. Does not implement the Lab97 pipeline."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import PIL
from PIL import Image, PngImagePlugin

LAB=Path('labs/97-image-inputs'); OUT=LAB/'fixtures'
assert PIL.__version__=='12.3.0'
assert not OUT.exists() and not (LAB/'source-files.json').exists()
assert not (LAB/'pipeline.py').exists() and not (LAB/'input-freeze.json').exists()
OUT.mkdir()
specs=json.loads((LAB/'source-specs.json').read_bytes())['images']
by_id={s['id']:s for s in specs}; made={}; records=[]

def identity(p):
    raw=p.read_bytes();return dict(path=p.relative_to(LAB).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def image_from(spec):
    if 'copy_pixels_from' in spec: spec=by_id[spec['copy_pixels_from']]
    mode,size=spec['mode'],tuple(spec['size'])
    if 'uniform_rgb' in spec: return Image.new(mode,size,tuple(spec['uniform_rgb']))
    values=[v for row in spec['pixels'] for v in row]
    if mode=='I;16': raw=struct.pack('<'+'H'*len(values),*values)
    elif mode in ('RGB','RGBA'): raw=bytes(c for pixel in values for c in pixel)
    else: raw=bytes(values)
    im=Image.frombytes(mode,size,raw)
    if mode=='P':
        palette=spec['palette_prefix']+[spec['remaining_palette_rgb']]*(256-len(spec['palette_prefix']))
        im.putpalette([c for pixel in palette for c in pixel],rawmode='RGB')
    return im

for spec in specs:
    name=spec['file']; assert Path(name).name==name
    path=OUT/name; row=dict(id=spec['id'],creation='original authored fixture encoding, not preprocessing output')
    if 'exact_file_copy_of' in spec:
        path.write_bytes(made[spec['exact_file_copy_of']].read_bytes())
    elif 'raw_utf8' in spec: path.write_bytes(spec['raw_utf8'].encode('utf-8'))
    elif 'raw_repeated_byte' in spec: path.write_bytes(bytes([spec['raw_repeated_byte']])*spec['byte_count'])
    elif 'truncate_first_IDAT_payload_of' in spec:
        raw=made[spec['truncate_first_IDAT_payload_of']].read_bytes(); assert raw[:8]==b'\x89PNG\r\n\x1a\n'
        offset=8
        while raw[offset+4:offset+8]!=b'IDAT': offset+=12+struct.unpack('>I',raw[offset:offset+4])[0]
        length=struct.unpack('>I',raw[offset:offset+4])[0]
        numerator,denominator=spec['payload_fraction']; kept=length*numerator//denominator
        path.write_bytes(raw[:offset+8+kept])
        row.update(original_IDAT_bytes=length,retained_IDAT_bytes=kept,cut_after=offset+8+kept)
    elif spec['encoding']=='APNG':
        first=image_from(by_id[spec['first_frame_from']]);second=Image.new('RGB',tuple(spec['frame_size']),tuple(spec['second_frame_uniform_rgb']))
        try: first.save(path,format='PNG',save_all=True,append_images=[second],default_image=False,
                        duration=spec['duration_ms'],loop=spec['loop'],disposal=0,blend=0,compress_level=6,optimize=False)
        finally: first.close();second.close()
    else:
        im=image_from(spec);opts=dict(format='PNG',compress_level=6,optimize=False)
        if 'text' in spec:
            info=PngImagePlugin.PngInfo()
            for key,value in spec['text'].items(): info.add_text(key,value)
            opts['pnginfo']=info
        if 'exif_orientation' in spec:
            exif=Image.Exif();exif[274]=spec['exif_orientation'];opts['exif']=exif
        if 'transparency' in spec: opts['transparency']=spec['transparency']
        if 'icc_profile_utf8' in spec: opts['icc_profile']=spec['icc_profile_utf8'].encode('utf-8')
        if spec.get('mode')=='P': opts['bits']=8
        try: im.save(path,**opts)
        finally: im.close()
    made[spec['id']]=path;row['file']=identity(path);records.append(row)

source=(LAB/'source-specs.json').read_bytes()
record={'status':'encoded_original_inputs_before_processor','pillow':PIL.__version__,'python':sys.version,
        'declared_source_sha256':hashlib.sha256(source).hexdigest(),
        'fixture_encoder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'expected_outputs_read':False,'processor_exists':False,'files':records}
(LAB/'source-files.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'encoded_files':len(records),'total_bytes':sum(r['file']['bytes'] for r in records),
                  'largest_bytes':max(r['file']['bytes'] for r in records),'processor_exists':False}))
