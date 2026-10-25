"""Independent byte reader. Does not import quantizer, calibration, training or truth."""
from pathlib import Path
import hashlib,json,math,zipfile
import numpy as np
import torch
from reservation_io import Vocabulary
from reservation_model import Translator,state_digest
from reservation_fusion import FusionTranslator

def matrix_read(codes,scale_bytes,shape,bits,group_size,code_count):
    if type(bits) is not int or bits not in (4,8) or type(group_size) is not int or not 1<=group_size<=256 or group_size&(group_size-1):raise ValueError('invalid quantized matrix settings')
    if len(shape)!=2 or any(type(n) is not int or n<1 for n in shape):raise ValueError('invalid matrix shape')
    rows,cols=shape;groups=(cols+group_size-1)//group_size;expected_count=rows*groups*group_size
    if type(code_count) is not int or code_count!=expected_count:raise ValueError('matrix code count mismatch')
    expected_bytes=(expected_count+1)//2 if bits==4 else expected_count
    if len(codes)!=expected_bytes or len(scale_bytes)!=rows*groups*4:raise ValueError('matrix payload length mismatch')
    offset=1<<(bits-1);data=np.frombuffer(codes,dtype=np.uint8)
    if bits==4:
        unpacked=np.empty(data.size*2,dtype=np.uint8);unpacked[0::2]=data&15;unpacked[1::2]=data>>4
        if expected_count%2 and int(unpacked[-1])!=offset:raise ValueError('nonzero packed tail nibble')
        unpacked=unpacked[:expected_count]
    else:unpacked=data
    if bool((unpacked==0).any()):raise ValueError('reserved signed-minimum code')
    unsigned=unpacked.reshape(rows,groups*group_size)
    if cols<groups*group_size and not bool((unsigned[:,cols:]==offset).all()):raise ValueError('nonzero matrix padding')
    scales=np.frombuffer(scale_bytes,dtype='<f4').reshape(rows,groups)
    if not bool(np.isfinite(scales).all()) or not bool((scales>=np.finfo(np.float32).tiny).all()):raise ValueError('invalid quantization scale')
    signed=unsigned.astype(np.int16)-offset
    decoded=(signed.reshape(rows,groups,group_size).astype(np.float32)*scales[:,:,None]).reshape(rows,-1)[:,:cols].copy()
    if not bool(np.isfinite(decoded).all()):raise ValueError('nonfinite decoded matrix')
    return decoded

def load_quantized(path):
    try:
        with zipfile.ZipFile(path) as archive:
            infos=archive.infolist();names=[i.filename for i in infos]
            if len(names)!=len(set(names)) or 'manifest.json' not in names or any(i.compress_type!=zipfile.ZIP_STORED for i in infos):raise ValueError('invalid quantization archive members/compression')
            if archive.getinfo('manifest.json').file_size>2_000_000:raise ValueError('oversized quantization manifest')
            raw=archive.read('manifest.json');manifest=json.loads(raw)
            if manifest.get('format')!='reservation-ptq-1' or manifest.get('byte_order')!='little' or manifest.get('archive_compression')!='stored':raise ValueError('unknown quantization format')
            if type(manifest.get('clip_factor')) not in (float,int) or not math.isfinite(manifest['clip_factor']) or not 0<manifest['clip_factor']<=1:raise ValueError('invalid clipping declaration')
            metadata=manifest['model_metadata'];vocab=Vocabulary(metadata['vocabulary'])
            if not 4<len(vocab.tokens)<=65536 or len(vocab.tokens)!=metadata['architecture']['vocabulary_size']:raise ValueError('model vocabulary mismatch')
            if metadata['format']=='reservation-neural-1':model=Translator(metadata['architecture'])
            elif metadata['format']=='reservation-fusion-1':model=FusionTranslator(metadata['architecture'])
            else:raise ValueError('unsupported packed model kind')
            expected=model.state_dict();entries=manifest['tensors']
            if len(entries)!=len(expected) or len({e['name'] for e in entries})!=len(entries) or {e['name'] for e in entries}!=set(expected):raise ValueError('packed parameter keys mismatch')
            expected_members={'manifest.json'};state={};packed=scales_size=kept=0
            def fetch(descriptor):
                name=descriptor['path']
                if not isinstance(name,str) or not name.startswith('tensors/') or '..' in name or '\\' in name or name in expected_members:raise ValueError('invalid or duplicate tensor member')
                expected_members.add(name)
                if type(descriptor['bytes']) is not int or descriptor['bytes']<0 or name not in names or archive.getinfo(name).file_size!=descriptor['bytes']:raise ValueError('declared tensor file length mismatch')
                data=archive.read(name)
                if hashlib.sha256(data).hexdigest()!=descriptor['sha256']:raise ValueError('tensor file digest mismatch')
                return data
            for entry in entries:
                name=entry['name'];shape=entry['shape']
                if shape!=list(expected[name].shape) or entry['dtype']!='float32':raise ValueError('tensor shape/dtype mismatch')
                if expected[name].ndim==2:
                    if entry['storage']!='row_group_integer' or entry['group_size']!=manifest['group_size']:raise ValueError('matrix storage contract')
                    codes=fetch(entry['codes']);scale=fetch(entry['scales'])
                    value=matrix_read(codes,scale,shape,manifest['bits'],entry['group_size'],entry['code_count']);packed+=len(codes);scales_size+=len(scale)
                else:
                    if entry['storage']!='fp32':raise ValueError('vector must remain FP32')
                    data=fetch(entry['values'])
                    if len(data)!=expected[name].numel()*4:raise ValueError('FP32 vector length mismatch')
                    value=np.frombuffer(data,dtype='<f4').reshape(shape).copy();kept+=len(data)
                    if not np.isfinite(value).all():raise ValueError('nonfinite unquantized vector')
                state[name]=torch.from_numpy(value)
            if set(names)!=expected_members:raise ValueError('unexpected quantization archive members')
            digest=state_digest(state)
            if digest!=manifest['dequantized_state_digest']:raise ValueError('decoded model state digest mismatch')
            sizes={'packed_weights':packed,'scales':scales_size,'unquantized_fp32':kept,'original_fp32_state':sum(t.numel()*4 for t in state.values())}
            if sizes!=manifest['payload_sizes']:raise ValueError('quantization size accounting mismatch')
            model.load_state_dict(state,strict=True);model.eval()
            bundle={**metadata,'state':state,'state_digest':digest,'quantization':{k:manifest[k] for k in ['format','bits','group_size','clip_factor','source_model_sha256','source_state_digest','calibration','execution']}}
            stats={'payload_sizes':sizes,'metadata_bytes':len(raw),'container_bytes':Path(path).stat().st_size,
                   'zip_overhead_bytes':Path(path).stat().st_size-len(raw)-packed-scales_size-kept,
                   'decoded_FP32_state_bytes':sizes['original_fp32_state'],'native_low_bit_execution':False}
            return model,vocab,bundle,stats
    except (zipfile.BadZipFile,KeyError,TypeError,OverflowError,json.JSONDecodeError) as error:
        raise ValueError('malformed quantization pack') from error
