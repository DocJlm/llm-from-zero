"""Original teaching weight-only quantizer. Writes real integer payloads, not FP32 pseudo-packs."""
from pathlib import Path
import hashlib,io,json,math,zipfile
import numpy as np
import torch
from reservation_model import state_digest

def sha(data):return hashlib.sha256(data).hexdigest()
def matrix_pack(weight,bits=4,group_size=64,clip_factor=1.):
    if bits not in (4,8) or type(bits) is not int or type(group_size) is not int or not 1<=group_size<=256 or group_size&(group_size-1):raise ValueError('unsupported quantizer bits/group size')
    if type(clip_factor) not in (float,int) or not math.isfinite(clip_factor) or not 0<clip_factor<=1:raise ValueError('invalid clipping factor')
    a=np.asarray(weight,dtype=np.float32)
    if a.ndim!=2 or 0 in a.shape or not np.isfinite(a).all():raise ValueError('finite nonempty matrix required')
    rows,cols=a.shape;groups=(cols+group_size-1)//group_size;qmax=(1<<(bits-1))-1;offset=1<<(bits-1)
    padded=np.zeros((rows,groups*group_size),dtype=np.float32);padded[:,:cols]=a
    values=padded.reshape(rows,groups,group_size);maximum=np.max(np.abs(values),axis=-1)
    scales=np.where(maximum==0,np.float32(1),np.maximum(maximum*np.float32(clip_factor)/np.float32(qmax),np.finfo(np.float32).tiny)).astype(np.float32)
    integers=np.clip(np.rint(values/scales[:,:,None]),-qmax,qmax).astype(np.int16)
    codes=(integers+offset).astype(np.uint8).reshape(-1);count=codes.size
    if bits==4:
        if count%2:codes=np.concatenate([codes,np.array([offset],dtype=np.uint8)])
        payload=(codes[0::2]|(codes[1::2]<<4)).tobytes()
    else:payload=codes.tobytes()
    decoded=(integers.astype(np.float32)*scales[:,:,None]).reshape(rows,-1)[:,:cols].copy()
    error=(decoded-a).astype(np.float64)
    report={'shape':[int(rows),int(cols)],'group_size':group_size,'code_count':int(count),'packed_bytes':len(payload),'scale_bytes':scales.size*4,
            'squared_error_sum':float(np.square(error).sum()),'max_abs_error':float(np.abs(error).max()),
            'clipped_values':int((np.abs(a)>np.repeat(maximum*np.float32(clip_factor),group_size,axis=1)[:,:cols]).sum())}
    return payload,scales.astype('<f4').tobytes(order='C'),decoded,report

def write_pack(model_path,out,bits=4,group_size=64,clip_factor=1.,calibration=None):
    raw=Path(model_path).read_bytes();bundle=torch.load(io.BytesIO(raw),map_location='cpu',weights_only=True)
    if bundle.get('format') not in {'reservation-neural-1','reservation-fusion-1'} or state_digest(bundle['state'])!=bundle['state_digest']:raise ValueError('invalid source model bundle')
    entries=[];blobs={};reconstructed={};packed=scales_bytes=kept=parameters=0;squared=0.;max_error=0.;clipped=0
    for i,(name,tensor) in enumerate(sorted(bundle['state'].items())):
        if tensor.dtype!=torch.float32 or tensor.ndim not in (1,2) or not bool(torch.isfinite(tensor).all()):raise ValueError('only finite FP32 vectors/matrices supported')
        array=tensor.detach().cpu().contiguous().numpy();parameters+=array.size
        entry={'name':name,'shape':list(array.shape),'dtype':'float32'}
        if array.ndim==2:
            codes,scale,decoded,stats=matrix_pack(array,bits,group_size,clip_factor)
            entry.update(storage='row_group_integer',group_size=group_size,code_count=stats['code_count'])
            values=[('codes',f'tensors/{i:04d}.codes',codes),('scales',f'tensors/{i:04d}.scales',scale)]
            packed+=len(codes);scales_bytes+=len(scale);squared+=stats['squared_error_sum'];max_error=max(max_error,stats['max_abs_error']);clipped+=stats['clipped_values']
        else:
            decoded=array.copy();payload=array.astype('<f4').tobytes(order='C');values=[('values',f'tensors/{i:04d}.fp32',payload)];entry['storage']='fp32';kept+=len(payload)
        for key,path,payload in values:
            blobs[path]=payload;entry[key]={'path':path,'bytes':len(payload),'sha256':sha(payload)}
        entries.append(entry);reconstructed[name]=torch.from_numpy(decoded.copy())
    metadata={k:v for k,v in bundle.items() if k not in {'state','state_digest'}}
    manifest={'format':'reservation-ptq-1','bits':bits,'group_size':group_size,'clip_factor':float(clip_factor),
              'rule':'per-row groups; symmetric -(2^(b-1)-1)..+(2^(b-1)-1); round-to-even; offset=2^(b-1); code0 reserved; int4 low nibble first',
              'byte_order':'little','archive_compression':'stored','source_model_sha256':sha(raw),'source_state_digest':bundle['state_digest'],
              'dequantized_state_digest':state_digest(reconstructed),'model_metadata':metadata,'calibration':calibration,'tensors':entries,
              'payload_sizes':{'packed_weights':packed,'scales':scales_bytes,'unquantized_fp32':kept,'original_fp32_state':parameters*4},
              'weight_error':{'mse':squared/parameters,'max_abs':max_error,'clipped_values':clipped},
              'execution':'decode all weights to FP32; no native integer kernel or acceleration claim'}
    manifest['writer_source_sha256']=sha(Path(__file__).read_bytes())
    encoded=(json.dumps(manifest,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf8')
    blobs['manifest.json']=encoded
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_STORED) as archive:
        for name,payload in sorted(blobs.items()):
            info=zipfile.ZipInfo(name,date_time=(2026,10,25,0,0,0));info.compress_type=zipfile.ZIP_STORED;archive.writestr(info,payload)
    size=Path(out).stat().st_size
    return {'path':str(out),'sha256':sha(Path(out).read_bytes()),'bits':bits,'clip_factor':float(clip_factor),'payload_sizes':manifest['payload_sizes'],
            'metadata_bytes':len(encoded),'zip_overhead_bytes':size-sum(map(len,blobs.values())),'container_bytes':size,
            'weight_error':manifest['weight_error'],'dequantized_state_digest':manifest['dequantized_state_digest'],'source_model_bytes':len(raw)}
