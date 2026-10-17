"""Author C2 inputs and independent expectations using only the Python standard library.

No numpy, torch, transformers, tokenizer execution, media, network, or weights.
Coordinates identify locations; they are not RGB observations or learned features.
"""
from pathlib import Path
from fractions import Fraction
from copy import deepcopy
import json

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'qwen3vl-c2-inputs-v1.json'
EXPECTED = ROOT / 'qwen3vl-c2-expected-v1.json'
MODEL_REVISION = '89644892e4d85e24eaac8bacfd4f463576704203'
TF_COMMIT = '47b0e478f324b54f177ea7998a0791870fdd0324'
VS, VE, VP, PAD = 151652, 151653, 151656, 151643


def coordinate_video(name, t, h, w, offset, fps, indices, total):
    return {'id': name, 'shape_TCHW': [t, 3, h, w], 'dtype': 'float32',
            'recipe': {'kind': 'coordinate', 'offset': offset,
                       'value': 'offset + 100000*t + 10000*c + 100*y + x'},
            'metadata': {'total_num_frames': total, 'fps': fps, 'frames_indices': indices}}


def pixel(video, t, c, y, x):
    recipe = video['recipe']
    if recipe['kind'] == 'constant_rgb':
        return recipe['rgb'][c]
    return recipe['offset'] + 100000*t + 10000*c + 100*y + x


def reference_pack(video, selected=None, normalize=False):
    """Coordinate loops are independent of the upstream reshape/permute implementation."""
    t, channels, height, width = video['shape_TCHW']
    selected = list(range(t)) if selected is None else list(selected)
    if len(selected) % 2:
        selected.append(selected[-1])
    grid = [len(selected)//2, height//16, width//16]
    rows = []
    coordinates = []
    for temporal_group in range(grid[0]):
        for merged_y in range(height//32):
            for merged_x in range(width//32):
                for inside_y in range(2):
                    for inside_x in range(2):
                        patch_y = merged_y*2 + inside_y
                        patch_x = merged_x*2 + inside_x
                        row = []
                        for c in range(channels):
                            for local_t in range(2):
                                frame = selected[temporal_group*2 + local_t]
                                for py in range(16):
                                    for px in range(16):
                                        value = pixel(video, frame, c, patch_y*16+py, patch_x*16+px)
                                        row.append(float(Fraction(2*value, 255)-1) if normalize else value)
                        rows.append(row)
                        coordinates.append([temporal_group, patch_y, patch_x])
    return {'video_grid_thw': grid, 'packed_shape': [len(rows), 1536],
            'packed_values': rows, 'patch_coordinates': coordinates,
            'selected_input_indices_after_padding': selected,
            'llm_visual_positions': grid[0]*grid[1]*grid[2]//4}


def chat_expectation(groups, question='Q'):
    """Frozen ASCII-piece hypotheses, derived from the inspected template and vocabulary data.

    No tokenizer is called. Runtime must compare the entire ID sequence, not just counts.
    """
    raw_video = '<|vision_start|><|video_pad|><|vision_end|>'
    raw = '<|im_start|>user\n' + raw_video*len(groups) + question + '<|im_end|>\n<|im_start|>assistant\n'
    expanded = '<|im_start|>user\n'
    ids = [151644, 872, 198]
    spans = []
    for video_index, video_groups in enumerate(groups):
        for timestamp, count in video_groups:
            assert timestamp in ['0.0', '0.1', '0.2', '1.0', '1.2']
            ids.extend([27, 15+int(timestamp[0]), 13, 15+int(timestamp[2]), 6486, 29, VS])
            start = len(ids)
            ids.extend([VP]*count)
            spans.append({'video': video_index, 'timestamp': timestamp, 'start': start, 'end': len(ids)})
            ids.append(VE)
            expanded += '<'+timestamp+' seconds><|vision_start|>' + '<|video_pad|>'*count + '<|vision_end|>'
    ids.extend([{'Q':48, 'A':32}[question], 151645, 198, 151644, 77091, 198])
    expanded += question + '<|im_end|>\n<|im_start|>assistant\n'
    return {'raw_template': raw, 'expanded_text': expanded, 'input_ids': ids,
            'attention_mask': [1]*len(ids), 'visual_spans': spans,
            'video_token_count': sum(b['end']-b['start'] for b in spans)}


def main():
    if INPUT.exists() or EXPECTED.exists():
        raise SystemExit('Preserve frozen originals; inspect prior outcome.')
    videos = [
        coordinate_video('c4',4,64,96,0,10,[0,4,10,14],16),
        coordinate_video('a4',4,32,64,1000000,2,[0,1,2,3],4),
        coordinate_video('b2',2,64,32,2000000,2,[0,1],2),
        coordinate_video('a4b',4,32,64,3000000,2,[0,1,2,3],4),
        coordinate_video('odd3',3,32,32,4000000,10,[0,4,10],16),
        coordinate_video('small2',2,32,32,5000000,2,[0,1],2),
        coordinate_video('raw16',16,32,32,6000000,10,list(range(16)),16),
        {'id':'rgb2','shape_TCHW':[2,3,32,32],'dtype':'uint8',
         'recipe':{'kind':'constant_rgb','rgb':[0,128,255]},
         'metadata':{'total_num_frames':2,'fps':2,'frames_indices':[0,1]}},
    ]
    by_id = {v['id']:v for v in videos}
    normal = [
        {'id':'V01','kind':'video_pack','videos':['c4']},
        {'id':'V02','kind':'video_pack','videos':['a4','b2','a4b']},
        {'id':'V03','kind':'video_pack','videos':['odd3']},
        {'id':'V04','kind':'video_pack','videos':['rgb2'],'normalize_rgb':True},
        {'id':'V05','kind':'video_pack','videos':['raw16'],'sample_fps':2},
        {'id':'P01','kind':'processor','rows':[{'videos':['c4'],'question':'Q'}]},
        {'id':'P02','kind':'processor','rows':[{'videos':['c4','odd3'],'question':'Q'},
                                            {'videos':['small2'],'question':'A'}],'padding_side':'right'},
        {'id':'P03','kind':'processor','rows':[{'videos':['c4'],'question':'Q'}],
         'omit_metadata':True,'allow_missing_metadata_observation':True},
        {'id':'P04','kind':'processor','rows':[{'videos':['c4'],'question':'Q'}],
         'metadata_override':[{'total_num_frames':106,'fps':1000,'frames_indices':[100,102,103,105]}]},
        {'id':'P05','kind':'text_only','text':['Q']},
        {'id':'T01','kind':'timestamp_helper','indices':[0,4,10],'fps':10,'forms':['list','ndarray']},
        {'id':'T02','kind':'timestamp_helper','indices':[0,4,10,14],'fps':20,'forms':['list']},
        {'id':'I01','kind':'rope_positions','input_ids':[[1,VS]+[VP]*6+[VE,2,VS]+[VP]*6+[VE,3]],
         'video_grid_thw':[[2,4,6]],'attention_mask':[[1]*19]},
        {'id':'I02','kind':'rope_padding','first_row_case':'I01',
         'second_row':[1,VS,VP,VE,2],'second_grid':[1,2,2],'sides':['left','right'],'pad_id':PAD},
        {'id':'I03','kind':'interleaved_frequency_tags','shape':[3,1,2,64],
         'recipe':'10000*axis + 100*sequence_position + frequency_index','mrope_section':[24,20,20]},
        {'id':'A01','kind':'vision_attention','hidden_size':4,'num_heads':1,'dtype':'float64',
         'implementation':'eager','cu_seqlens':[0,2,6],
         'values':[[1,2,3,4],[3,4,5,6],[10,20,30,40],[20,30,40,50],[30,40,50,60],[40,50,60,70]],
         'qkv_weight':[[int(row>=8 and row-8==col) for col in range(4)] for row in range(12)],
         'qkv_bias':[0]*12,'output_weight':[[int(row==col) for col in range(4)] for row in range(4)],
         'output_bias':[0]*4,'position_cos':[[1]*4 for _ in range(6)],'position_sin':[[0]*4 for _ in range(6)],
         'second_group_perturbation':100,'merged_control_cu_seqlens':[0,6]},
        {'id':'D01','kind':'deepstack_add','shape':[2,5,3],
         'hidden_recipe':'100*batch + 10*position + channel',
         'visual_mask':[[False,True,False,True,False],[True,False,False,False,True]],
         'visual_values':[[1,2,3],[4,5,6],[7,8,9],[10,11,12]]},
    ]
    observations = [
        {'id':'O01','kind':'video_count_helper','video_sizes':[[4,64,96]],
         'expected_exception':'AttributeError','message_contains':['get_number_of_video_patches']},
        {'id':'O02','kind':'sampling_conflict','metadata':{'total_num_frames':16,'fps':10},
         'num_frames':4,'fps':2,'expected_exception':'ValueError','message_contains':['mutually exclusive']},
        {'id':'O03','kind':'truncation','base_case':'P01','max_length':1,
         'expected_exception':'ValueError','message_contains':['Mismatch in','video','token count']},
    ]
    # Rejections are the project envelope, not claims about upstream validation.
    rejects = [
        ('R01','fps_zero','fps_positive'), ('R02','fps_negative','fps_positive'),
        ('R03','fps_boolean','fps_type'), ('R04','indices_short','indices_length'),
        ('R05','boolean_index','index_type'), ('R06','index_out_of_range','index_range'),
        ('R07','decreasing_indices','index_order'), ('R08','metadata_count','metadata_count'),
        ('R09','channels_four','channel_count'), ('R10','height_not_divisible','spatial_multiple'),
        ('R11','resample_presampled','resample_presampled'), ('R12','placeholder_count','placeholder_count'),
        ('R13','resource_bound','resource_bound'), ('R14','fps_nan','fps_finite'),
    ]
    mutations = {
        'fps_zero': (['metadata',0,'fps'],0),
        'fps_negative': (['metadata',0,'fps'],-10),
        'fps_boolean': (['metadata',0,'fps'],True),
        'indices_short': (['metadata',0,'frames_indices'],[0,4,10]),
        'boolean_index': (['metadata',0,'frames_indices',1],True),
        'index_out_of_range': (['metadata',0,'frames_indices',3],16),
        'decreasing_indices': (['metadata',0,'frames_indices',2],3),
        'metadata_count': (['metadata'],[]),
        'channels_four': (['videos',0,'shape_TCHW',1],4),
        'height_not_divisible': (['videos',0,'shape_TCHW',2],65),
        'resample_presampled': (['do_sample_frames'],True),
        'placeholder_count': (['rows',0,'video_count'],0),
        'resource_bound': (['videos',0,'shape_TCHW',0],32),
        'fps_nan': (['metadata',0,'fps'],{'$float':'nan'}),
    }
    inputs = {'schema':'qwen3vl-c2-v1','actual_results':None,'model_revision':MODEL_REVISION,
              'transformers_commit':TF_COMMIT,'videos':videos,'normal_cases':normal,
              'envelope_limits':{'max_videos':3,'max_rows':2,'max_frames':16,'max_height':96,
                                 'max_width':96,'max_total_input_scalars':500000},
              'upstream_observations':observations,
              'project_rejections':[{'id':i,'base_case':'P01','mutation':m,
                  'operation':'set','path':mutations[m][0],'value':mutations[m][1],
                  'expected_error_code':c} for i,m,c in rejects]}
    # Full scalar references for all original recipes, plus a different selected sequence.
    refs = {name:reference_pack(video,normalize=name=='rgb2') for name,video in by_id.items() if name!='raw16'}
    refs['raw16-selected'] = reference_pack(by_id['raw16'],selected=[0,5,10,15])
    expectations = {}
    for case_id,names in [('V01',['c4']),('V02',['a4','b2','a4b']),('V03',['odd3']),
                          ('V04',['rgb2']),('V05',['raw16-selected'])]:
        expectations[case_id] = {'reference_packs':names,
            'concatenated_shape':[sum(refs[x]['packed_shape'][0] for x in names),1536],
            'video_grid_thw':[refs[x]['video_grid_thw'] for x in names]}
    expectations['V05']['sampled_indices']=[0,5,10,15]
    expectations['V05']['metadata_fps']=10
    expectations['P01']={'rows':[chat_expectation([[('0.2',6),('1.2',6)]])],
                         'reference_packs':['c4'],'metadata_indices':[[0,4,10,14]]}
    row0=chat_expectation([[('0.2',6),('1.2',6)],[('0.2',1),('1.0',1)]])
    row1=chat_expectation([[('0.2',1)]],question='A')
    padded=deepcopy(row1)
    pad_count=len(row0['input_ids'])-len(row1['input_ids'])
    padded['input_ids'] += [PAD]*pad_count
    padded['attention_mask'] += [0]*pad_count
    expectations['P02']={'rows':[row0,padded],'unpadded_row_lengths':[len(row0['input_ids']),len(row1['input_ids'])],
        'reference_packs':['c4','odd3','small2'],'metadata_indices':[[0,4,10,14],[0,4,10,10],[0,1]]}
    expectations['P03']={'rows':[chat_expectation([[('0.0',6),('0.1',6)]])],'reference_packs':['c4'],
        'metadata_fps':[24],'metadata_indices':[[0,1,2,3]],'warning_contains':['Defaulting to','24']}
    expectations['P04']={'rows':[chat_expectation([[('0.1',6),('0.1',6)]])],'reference_packs':['c4'],
        'metadata_indices':[[100,102,103,105]],'unformatted_times':[0.101,0.104]}
    expectations['P05']={'input_ids':[[48]],'attention_mask':[[1]],'video_keys_absent':True}
    expectations['T01']={'timestamps':[0.2,1.0],'list_after':[0,4,10,10],'ndarray_after':[0,4,10]}
    expectations['T02']={'timestamps':[0.1,0.6],'list_after':[0,4,10,14]}
    t=[0,1]+[2]*6+[5,6,7]+[8]*6+[11,12]
    h=[0,1]+[2,2,2,3,3,3]+[5,6,7]+[8,8,8,9,9,9]+[11,12]
    w=[0,1]+[2,3,4,2,3,4]+[5,6,7]+[8,9,10,8,9,10]+[11,12]
    expectations['I01']={'position_ids':[[t],[h],[w]],'rope_deltas':[[-6]]}
    expectations['I02']={}
    for side in ['left','right']:
        second=[1]*14+list(range(5)) if side=='left' else list(range(5))+[1]*14
        expectations['I02'][side]={'position_ids':[[axis,second] for axis in [t,h,w]],'rope_deltas':[[-6],[-14]]}
    axes=[1 if i in range(1,60,3) else 2 if i in range(2,60,3) else 0 for i in range(64)]
    expectations['I03']={'axis_per_frequency':axes,
        'output':[[[10000*axes[i]+100*s+i for i in range(64)] for s in range(2)]],
        'input_temporal_plane_mutated':True,'other_planes_unchanged':True}
    attention=next(x for x in normal if x['id']=='A01')
    mean=lambda rows:[float(sum(Fraction(r[c]) for r in rows)/len(rows)) for c in range(4)]
    first=mean(attention['values'][:2]); second=mean(attention['values'][2:])
    expectations['A01']={'grouped':[first]*2+[second]*4,
        'perturbed':[first]*2+[[x+100 for x in second]]*4,
        'merged_control':[mean(attention['values'])]*6,'first_group_unchanged_by_second_group_perturbation':True}
    hidden=[[[100*b+10*p+c for c in range(3)] for p in range(5)] for b in range(2)]
    d=next(x for x in normal if x['id']=='D01'); after=deepcopy(hidden); v=0
    for b in range(2):
        for p in range(5):
            if d['visual_mask'][b][p]:
                after[b][p]=[hidden[b][p][c]+d['visual_values'][v][c] for c in range(3)];v+=1
    expectations['D01']={'hidden_before':hidden,'hidden_after':after,'return_is_input_tensor':True}
    expected={'schema':'qwen3vl-c2-v1','actual_results':None,'expectations':expectations,'packing_references':refs,
        'comparison':{'integer_and_text':'exact','coordinate_float32':'exact integers below 2^24',
                      'normalized_float32':{'atol':1e-6,'rtol':1e-6},
                      'timestamp':{'atol':1e-12,'rtol':1e-12},
                      'attention':{'atol':1e-5,'rtol':1e-6}},
        'upstream_observations':observations,
        'project_rejections':{i:{'exception':'C2InputError','error_code':c} for i,m,c in rejects}}
    assert len(normal)==17 and len(observations)==3 and len(rejects)==14
    assert len(expectations)==17
    for path,data in [(INPUT,inputs),(EXPECTED,expected)]:
        path.write_bytes((json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
    print(json.dumps({'normal_cases':17,'upstream_expected_limitations':3,'project_rejections':14,
        'full_reference_scalars':sum(len(row) for ref in refs.values() for row in ref['packed_values']),
        'C2_executed':False,'actual_results':None}))


if __name__=='__main__':main()
