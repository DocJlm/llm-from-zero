from pathlib import Path
import copy,hashlib,json,struct,sys,zipfile
import numpy as np
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L));torch.set_num_threads(2)
from reservation_quant_pack import matrix_pack,write_pack
from reservation_quant_read import matrix_read,load_quantized
from reservation_memory import memory_counters
root=L/'runs/ptq-controls-v1';root.mkdir(parents=True,exist_ok=False);checks=[]
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except (ValueError,FileExistsError):checks.append(name)
    else:raise AssertionError(name)
for bits,weights,expected in [(4,[-7,-1,0,1,7],bytes([0x71,0x98,0x8f,0x88])),(8,[-127,-1,0,1,127],bytes([1,127,128,129,255,128,128,128]))]:
    a=np.array([weights],dtype=np.float32);codes,scales,decoded,stats=matrix_pack(a,bits,8,1.)
    check(f'int{bits}_payload_matches_hand_bytes',codes==expected and scales==struct.pack('<f',1.))
    recovered=matrix_read(codes,scales,[1,5],bits,8,8)
    check(f'int{bits}_independent_read_matches_hand_values',np.array_equal(recovered,a) and np.array_equal(decoded,a))
    check(f'int{bits}_no_clip_at_factor1',stats['clipped_values']==0)
    bad=bytearray(codes);bad[0]=0
    rejects(f'int{bits}_reserved_code_rejected',lambda:matrix_read(bytes(bad),scales,[1,5],bits,8,8))
    bad=bytearray(codes);bad[-1]=0x99 if bits==4 else 129
    rejects(f'int{bits}_nonzero_padding_rejected',lambda:matrix_read(bytes(bad),scales,[1,5],bits,8,8))
    rejects(f'int{bits}_short_payload_rejected',lambda:matrix_read(codes[:-1],scales,[1,5],bits,8,8))
codes,scales,decoded,_=matrix_pack(np.array([[-1.5,-.5,.5,1.5,7]],dtype=np.float32),4,8,1.)
check('ties_round_to_even',decoded.tolist()==[[-2.,0.,0.,2.,7.]])
codes,scales,decoded,_=matrix_pack(np.zeros((1,1),dtype=np.float32),4,1,1.)
check('odd_code_count_zero_tail_nibble',codes==bytes([0x88]) and matrix_read(codes,scales,[1,1],4,1,1)[0,0]==0)
rejects('nonzero_unused_nibble_rejected',lambda:matrix_read(bytes([0x98]),scales,[1,1],4,1,1))
rejects('zero_scale_rejected',lambda:matrix_read(codes,struct.pack('<f',0.),[1,1],4,1,1))
rejects('NaN_scale_rejected',lambda:matrix_read(codes,struct.pack('<f',float('nan')),[1,1],4,1,1))
rejects('NaN_weight_rejected',lambda:matrix_pack(np.array([[float('nan')]],dtype=np.float32)))
rejects('unsupported_group_rejected',lambda:matrix_pack(np.ones((1,3)),4,3))
a=np.array([[.13,-.27,.6,1.,0.]],dtype=np.float32);codes,scales,decoded,stats=matrix_pack(a,4,4,1.)
step=np.repeat(np.frombuffer(scales,dtype='<f4').reshape(1,2),4,axis=1)[:,:5]
check('unclipped_error_bounded_by_half_step',np.all(np.abs(a-decoded)<=step/2+1e-7))
model_path=L/'runs/core-v2/sft-continuous/model.pt';pack=root/'base4.qpack';report=write_pack(model_path,pack,4,64,1.)
model,vocab,bundle,storage=load_quantized(pack)
check('real_model_readback_digest_matches_writer',bundle['state_digest']==report['dequantized_state_digest'])
check('all_byte_components_sum_to_container',sum(storage['payload_sizes'][k] for k in ['packed_weights','scales','unquantized_fp32'])+storage['metadata_bytes']+storage['zip_overhead_bytes']==pack.stat().st_size)
check('runtime_materializes_FP32',all(v.dtype==torch.float32 for v in model.state_dict().values()) and not storage['native_low_bit_execution'])
second=root/'base4-again.qpack';write_pack(model_path,second,4,64,1.);check('same_source_codec_produces_same_bytes',pack.read_bytes()==second.read_bytes())
rejects('pack_does_not_overwrite',lambda:write_pack(model_path,pack,4,64,1.))
with zipfile.ZipFile(pack) as z:original={name:z.read(name) for name in z.namelist()}
def corrupt(name,edit):
    blobs=copy.deepcopy(original);manifest=json.loads(blobs['manifest.json']);edit(manifest,blobs)
    blobs['manifest.json']=(json.dumps(manifest,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
    path=root/(name+'.qpack')
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_STORED) as z:
        for key,data in blobs.items():z.writestr(key,data)
    rejects(name,lambda:load_quantized(path))
corrupt('bad_declared_hash',lambda m,b:m['tensors'][0].get('codes',m['tensors'][0].get('values')).update(sha256='0'*64))
def reserved(m,b):
    e=next(e for e in m['tensors'] if e['storage']=='row_group_integer');p=e['codes']['path'];value=bytearray(b[p]);value[0]&=0xf0;b[p]=bytes(value);e['codes']['sha256']=hashlib.sha256(b[p]).hexdigest()
corrupt('reserved_code_even_with_correct_file_hash',reserved)
corrupt('unexpected_archive_member',lambda m,b:b.update({'unexpected.bin':b'x'}))
corrupt('incorrect_parameter_shape',lambda m,b:m['tensors'][0].update(shape=[1]))
corrupt('incorrect_decoded_digest',lambda m,b:m.update(dequantized_state_digest='0'*64))
memory=memory_counters();check('native_process_peak_counter_readable',memory['peak_working_set_bytes']>0 and memory['peak_working_set_bytes']>=memory['working_set_bytes'])
result={'passed':True,'checks':len(checks),'cases':checks,'example_pack':report,'native_memory_counter':memory,'model_forward':0,'neural_backward_calls':0,'updates':0,
        'scope':'hand-coded byte fixtures, independent matrix/model readback and corrupt-pack rejection; no model quality claim'}
(D/'codec-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'checks':len(checks),'container_bytes':pack.stat().st_size}))
