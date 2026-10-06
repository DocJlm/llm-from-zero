"""Original CPU image-input pipeline. Never reads expectations or branches on case IDs."""
from __future__ import annotations
import base64
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import warnings

import numpy as np
from PIL import Image, ImageFile, ImageOps

FREEZE_SHA = '545122372ed109d5995b15fb2cd0694c2871cdd77b9de37b96f6f86e326e7dec'
RUNTIME_JSON = {'config.json', 'source-specs.json', 'source-files.json', 'cases.json'}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def sha(raw): return hashlib.sha256(raw).hexdigest()


class FixtureError(ValueError): pass


class Rejected(ValueError):
    def __init__(self, code, detail=''):
        super().__init__(detail or code); self.code = code


def require(condition, code, detail=''):
    if not condition: raise Rejected(code, detail)


class Inputs:
    """Hash-check only runtime JSON and selected source files, not expected answers."""
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        raw = (self.directory/'input-freeze.json').read_bytes()
        if sha(raw) != FREEZE_SHA: raise FixtureError('freeze_changed')
        self.freeze = json.loads(raw)
        self.files = {r['path']:r for r in self.freeze['files']}
        self.config = self.json('config.json')
        self.cases = self.json('cases.json')
        self.specs = {s['id']:s for s in self.json('source-specs.json')['images']}
        self.sources = {s['id']:s['file'] for s in self.json('source-files.json')['files']}
        if set(self.specs) != set(self.sources): raise FixtureError('source_sets_differ')
        for name, info in self.sources.items():
            if info != self.files.get(info['path']) or not info['path'].startswith('fixtures/'):
                raise FixtureError('source_not_in_freeze:'+name)

    def bytes(self, name):
        info = self.files.get(name)
        path = (self.directory/name).resolve()
        if info is None or not path.is_relative_to(self.directory) or path.stat().st_size != info['bytes']:
            raise FixtureError('file_identity:'+name)
        raw = path.read_bytes()
        if sha(raw) != info['sha256']: raise FixtureError('file_hash:'+name)
        return raw

    def json(self, name):
        if name not in RUNTIME_JSON: raise FixtureError('runtime_json_not_allowed:'+name)
        return json.loads(self.bytes(name))

    def image(self, source_id):
        if source_id not in self.sources: raise FixtureError('unknown_source')
        return self.bytes(self.sources[source_id]['path'])


def exact_keys(value, keys, code):
    require(type(value) is dict and set(value) == set(keys), code, 'object_fields')


def rgb_triplet(value, code):
    require(type(value) is list and len(value) == 3 and all(type(x) is int and 0 <= x <= 255 for x in value), code, 'rgb_triplet')


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate(case, config):
    exact_keys(case, ['case_id','source_id','description','orientation','alpha','background','crop','geometry','tensor'], 'invalid_case')
    require(all(type(case[k]) is str for k in ['case_id','source_id','description']), 'invalid_case', 'labels')
    require(case['orientation'] in ['apply','ignore'], 'invalid_orientation', 'strategy')
    require(case['alpha'] in ['composite','discard'], 'invalid_alpha', 'strategy')
    rgb_triplet(case['background'], 'invalid_alpha')
    crop = case['crop']
    require(crop is None or (type(crop) is list and len(crop) == 4 and all(type(v) is int for v in crop)), 'invalid_crop', 'integer_box')
    g = case['geometry']
    exact_keys(g, ['kind','size','method','centering','pad_color'], 'invalid_geometry')
    require(g['kind'] in ['none','stretch','contain','cover','fit','pad'] and g['method'] in ['nearest','bilinear'], 'invalid_geometry', 'strategy')
    if g['kind'] == 'none': require(g['size'] is None, 'invalid_geometry', 'unexpected_size')
    else:
        require(type(g['size']) is list and len(g['size']) == 2 and
                all(type(v) is int and 1 <= v <= config['output_max_dimension'] for v in g['size']), 'invalid_geometry', 'target_dimensions')
        require(math.prod(g['size']) <= config['output_max_pixels'], 'invalid_geometry', 'target_pixels')
    require(type(g['centering']) is list and len(g['centering']) == 2 and
            all(finite_number(v) and 0 <= v <= 1 for v in g['centering']), 'invalid_geometry', 'centering')
    rgb_triplet(g['pad_color'], 'invalid_geometry')
    t = case['tensor']; exact_keys(t, ['channel_order','mean','std'], 'invalid_tensor')
    require(t['channel_order'] in ['RGB','BGR'], 'invalid_tensor', 'channel_order')
    for key, limits in [('mean',config['allowed_mean']),('std',config['allowed_std'])]:
        require(type(t[key]) is list and len(t[key]) == 3 and
                all(finite_number(v) and limits[0] <= v <= limits[1] for v in t[key]), 'invalid_tensor', key)


def matrix(a=1,b=0,c=0,d=0,e=1,f=0):
    return [[Fraction(a),Fraction(b),Fraction(c)],[Fraction(d),Fraction(e),Fraction(f)],[Fraction(0),Fraction(0),Fraction(1)]]


def multiply(left, right):
    return [[sum(left[i][k]*right[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def orientation_inverse(code, width, height):
    return {1:matrix(),2:matrix(-1,0,width,0,1,0),3:matrix(-1,0,width,0,-1,height),
            4:matrix(1,0,0,0,-1,height),5:matrix(0,1,0,1,0,0),6:matrix(0,1,0,-1,0,height),
            7:matrix(0,-1,width,-1,0,height),8:matrix(0,-1,width,1,0,0)}[code]


def pixel_record(image):
    array = np.asarray(image)
    record = dict(mode=image.mode,size=list(image.size),bands=list(image.getbands()),shape=list(array.shape),
                  dtype=array.dtype.str,samples=array.tolist(),sample_bytes_sha256=sha(array.tobytes(order='C')),
                  orientation=image.getexif().get(274))
    if image.mode == 'P': record['palette_rgb'] = image.getpalette('RGB')
    transparency = image.info.get('transparency')
    if isinstance(transparency, bytes): transparency = {'bytes_base64':base64.b64encode(transparency).decode('ascii')}
    record['transparency'] = transparency
    return record


def process(raw, case, config):
    """Transform supplied bytes using declared parameters only; diagnostic arrays are real outputs."""
    trace = dict(contract_version=config['contract_version'],case_id=case.get('case_id'),source_id=case.get('source_id'),
                 input_file=dict(bytes=len(raw),sha256=sha(raw)),route_sha256=sha(canonical(case)),
                 status='running',error_code=None,stages=[],stage='file',tensor=None)
    owned = []
    def own(image): owned.append(image); return image
    def capture(stage, image, **extra):
        trace['stages'].append(dict(stage=stage,**pixel_record(image),**extra))
    try:
        require(type(raw) is bytes and len(raw) <= config['file_byte_limit'], 'file_byte_limit')
        trace['stage'] = 'parameters'; validate(case, config)
        require(not ImageFile.LOAD_TRUNCATED_IMAGES, 'decoder_policy', 'truncated_images_enabled')
        trace['stage'] = 'identify'
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                original = own(Image.open(io.BytesIO(raw), formats=['PNG']))
                width,height = original.size
                trace['identified'] = dict(format=original.format,mode=original.mode,size=[width,height])
                require(0 < width <= config['max_dimension'] and 0 < height <= config['max_dimension'], 'dimension_limit')
                require(width*height <= config['max_pixels'], 'pixel_limit')
                require(original.n_frames == 1, 'multiple_frames')
                trace['stage'] = 'decode'; original.load()
        except (Image.DecompressionBombWarning,Image.DecompressionBombError) as exc:
            raise Rejected('pixel_limit',type(exc).__name__+': '+str(exc)) from exc
        except (OSError,SyntaxError,ValueError) as exc:
            if isinstance(exc, Rejected): raise
            raise Rejected('invalid_image',type(exc).__name__+': '+str(exc)) from exc
        capture('decoded', original)
        require(original.mode in config['supported_modes'], 'unsupported_mode', original.mode)
        require(not original.info.get('icc_profile'), 'unsupported_color_profile')
        orientation = original.getexif().get(274,1)
        require(type(orientation) is int and 1 <= orientation <= 8, 'invalid_orientation', str(orientation))
        trace['stage'] = 'orientation'
        applied = orientation if case['orientation'] == 'apply' else 1
        oriented = own(ImageOps.exif_transpose(original) if case['orientation'] == 'apply' else original.copy())
        if case['orientation'] == 'apply':
            require(oriented.getexif().get(274,1) == 1, 'orientation_metadata', 'normalization_left_direction')
        inverse = orientation_inverse(applied,width,height)
        capture('oriented',oriented,requested=case['orientation'],source_orientation=orientation,applied_code=applied)
        trace['stage'] = 'color'
        rgba = own(oriented.convert('RGBA'))
        if case['alpha'] == 'composite':
            background = own(Image.new('RGBA',rgba.size,tuple(case['background'])+(255,)))
            composited = own(Image.alpha_composite(background,rgba))
            rgb = own(composited.convert('RGB'))
        else: rgb = own(rgba.convert('RGB'))
        capture('rgb',rgb,alpha_strategy=case['alpha'],background=case['background'])
        trace['stage'] = 'crop'
        box = case['crop'] or [0,0,*rgb.size]
        l,t,r,b = box
        require(0 <= l < r <= rgb.width and 0 <= t < b <= rgb.height, 'invalid_crop', 'outside_or_empty')
        cropped = own(rgb.crop(tuple(box)))
        inverse = multiply(inverse,matrix(c=l,f=t))
        capture('cropped',cropped,box=box)
        trace['stage'] = 'geometry'
        g = case['geometry']; method = Image.Resampling.NEAREST if g['method'] == 'nearest' else Image.Resampling.BILINEAR
        w,h = cropped.size; detail = dict(kind=g['kind'],method=g['method'],requested_size=g['size'])
        if g['kind'] == 'none': final = own(cropped.copy()); local = matrix(); valid = [0,0,w,h]
        elif g['kind'] in ['stretch','contain','cover']:
            target = tuple(g['size'])
            if g['kind'] == 'stretch': final = own(cropped.resize(target,resample=method,reducing_gap=None))
            else: final = own(getattr(ImageOps,g['kind'])(cropped,target,method=method))
            local = matrix(Fraction(w,final.width),0,0,0,Fraction(h,final.height),0)
            valid = [0,0,*final.size]
        elif g['kind'] == 'fit':
            tw,th = g['size']; cx,cy = [Fraction(str(x)) for x in g['centering']]
            if Fraction(w,h) >= Fraction(tw,th): cw,ch = Fraction(h*tw,th),Fraction(h)
            else: cw,ch = Fraction(w),Fraction(w*th,tw)
            left,top = (w-cw)*cx,(h-ch)*cy
            final = own(ImageOps.fit(cropped,(tw,th),method=method,bleed=0,centering=tuple(g['centering'])))
            local = matrix(cw/tw,0,left,0,ch/th,top); valid=[0,0,tw,th]
            detail['source_crop_box'] = [str(x) for x in [left,top,left+cw,top+ch]]
        else:  # Explicit pad construction: one actual contain, then a constant canvas and paste.
            tw,th = g['size']; contained = own(ImageOps.contain(cropped,(tw,th),method=method))
            x = round((tw-contained.width)*g['centering'][0])
            y = round((th-contained.height)*g['centering'][1])
            final = own(Image.new('RGB',(tw,th),tuple(g['pad_color']))); final.paste(contained,(x,y))
            sx,sy = Fraction(w,contained.width),Fraction(h,contained.height)
            local = matrix(sx,0,-x*sx,0,sy,-y*sy); valid=[x,y,x+contained.width,y+contained.height]
            detail.update(content_size=list(contained.size),paste_position=[x,y],pad_color=g['pad_color'],
                          implementation='ImageOps.contain + explicit RGB canvas/paste')
        require(max(final.size) <= config['output_max_dimension'] and final.width*final.height <= config['output_max_pixels'], 'invalid_geometry', 'actual_output_limit')
        inverse = multiply(inverse,local)
        capture('geometry',final,**detail)
        output_bytes = final.tobytes()
        trace.update(rgb_size=list(final.size),raw_rgb_bytes_sha256=sha(output_bytes),
                     rgb_identity_sha256=sha((config['rgb_identity_prefix']+f'{final.width},{final.height}\n').encode('utf-8')+output_bytes),
                     output_edge_to_input_edge=[[str(x) for x in row] for row in inverse],valid_output_box=valid,
                     mapping_scope='geometric edge coordinates; padding is not source content; not inverse resampling or contribution weights')
        trace['stage'] = 'tensor'
        hwc = np.asarray(final)
        require(hwc.dtype == np.uint8 and hwc.shape == (final.height,final.width,3), 'tensor_source')
        indices = [0,1,2] if case['tensor']['channel_order'] == 'RGB' else [2,1,0]
        values = hwc[:,:,indices].astype(np.float32,casting='safe')
        values = values / np.float32(255)
        values = (values - np.asarray(case['tensor']['mean'],dtype=np.float32)) / np.asarray(case['tensor']['std'],dtype=np.float32)
        transposed = np.transpose(values,(2,0,1))
        tensor = np.ascontiguousarray(transposed,dtype=np.dtype(config['tensor_dtype']))
        require(bool(np.isfinite(tensor).all()), 'invalid_tensor', 'nonfinite_output')
        tensor_raw = tensor.tobytes(order='C')
        trace['tensor'] = dict(shape=list(tensor.shape),dtype=tensor.dtype.str,channel_order=case['tensor']['channel_order'],
                               values=tensor.tolist(),nbytes=tensor.nbytes,strides=list(tensor.strides),
                               c_contiguous=bool(tensor.flags.c_contiguous),sha256=sha(tensor_raw),
                               before_contiguous_strides=list(transposed.strides),
                               before_contiguous_flag=bool(transposed.flags.c_contiguous))
        # Display PNG is explicitly stripped of orientation/profile metadata;
        # those belong to original bytes and trace stages, not this RGB preview.
        display = own(final.copy());display.info.clear()
        with io.BytesIO() as stream:
            display.save(stream,format='PNG',compress_level=6,optimize=False,exif=b'',icc_profile=None)
            preview = stream.getvalue()
        trace.update(status='completed',stage='complete')
        return trace, {'tensor.f32le':tensor_raw,'final-rgb.png':preview}
    except Rejected as exc:
        trace.update(status='rejected',error_code=exc.code,error_detail=str(exc),tensor=None)
        return trace, {}
    finally:
        for image in reversed(owned): image.close()
