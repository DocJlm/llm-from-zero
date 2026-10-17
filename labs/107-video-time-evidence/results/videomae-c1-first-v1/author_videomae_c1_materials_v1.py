"""Author C1 inputs and independent expected values; does not execute the processor."""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def main():
    inputs=HERE/'videomae-c1-inputs-v1.json';expected=HERE/'videomae-c1-expected-v1.json'
    if inputs.exists() or expected.exists():raise SystemExit('Keep frozen materials.')
    manifest=json.loads((ROOT/'research/manifests/multimodal-video-videomae-code-v1.json').read_bytes())
    names={'masking_generator.py','engine_for_pretraining.py','modeling_pretrain.py','modeling_finetune.py','run_videomae_vis.py'}
    sources=[{k:x[k] for k in ['upstream_path','path','bytes','sha256','url']} for x in manifest['files'] if x['upstream_path'] in names]
    assert len(sources)==5
    for x in sources:
        b=(ROOT/x['path']).read_bytes()
        assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
    tensor=[[[[[1000*b+100*c+10*t+4*h+w for w in range(4)] for h in range(2)] for t in range(4)] for c in range(3)] for b in range(2)]
    cases=[
      {'id':'M01','operation':'upstream_tube_mask','grid':[8,14,14],'ratio':0.9,'seed':7},
      {'id':'M02','operation':'upstream_tube_mask','grid':[8,14,14],'ratio':0.95,'seed':11},
      {'id':'M03','operation':'upstream_tube_mask','grid':[8,14,14],'ratio':0.75,'seed':13},
      {'id':'M04','operation':'upstream_tube_mask','grid':[2,2,3],'ratio':0.5,'seed':17},
      {'id':'P01','operation':'pack_coordinates','tensor_ref':'coordinate_tensor','tubelet':2,'patch':2},
      {'id':'P02','operation':'mask_order','mask_ref':'fixed_masks'},
      {'id':'P03','operation':'channel_normalization','samples_ref':'normalization_samples','variance':'unbiased','epsilon':1e-6},
      {'id':'P04','operation':'masked_mse','tensor_ref':'coordinate_tensor','mask_ref':'fixed_masks','prediction_delta':2},
      {'id':'P05','operation':'display_statistics','constant_rgb':[[0.2,0.4,0.6],[0.3,0.5,0.7]],'samples_per_patch':8,'normalized_prediction':0,'epsilon':1e-6},
      {'id':'P06','operation':'wrong_label_order','tensor_ref':'coordinate_tensor','mask_ref':'fixed_masks','perturbation':'reverse_two_masked_tokens_per_video'}]
    rejections=[
      {'id':'R01','operation':'validate_generator','grid':[8,14,14],'ratio':0},
      {'id':'R02','operation':'validate_generator','grid':[8,14,14],'ratio':1},
      {'id':'R03','operation':'validate_generator','grid':[8,14,14],'ratio_special':'nan'},
      {'id':'R04','operation':'validate_generator','grid':[8,0,14],'ratio':0.9},
      {'id':'R05','operation':'validate_generator','grid':[True,14,14],'ratio':0.9},
      {'id':'R06','operation':'validate_generator','grid':[2,2,3],'ratio':0.1},
      {'id':'R07','operation':'validate_target_masks','token_count':4,'masks':[[1,0,0,0],[1,1,1,0]]},
      {'id':'R08','operation':'validate_target_masks','token_count':4,'masks':[[1,0,1],[0,1,0]]}]
    data={'scope':'Authored finite C1 materials before execution; no model outputs','source_commit':manifest['commit'],'sources':sources,
      'coordinate_tensor_shape':[2,3,4,2,4],'coordinate_rule':'1000*b+100*c+10*t+4*h+w; labels, not RGB',
      'coordinate_tensor':tensor,'fixed_masks':[[1,0,1,0],[0,1,0,1]],
      'normalization_samples':[[0.1,0.7,0.2],[0.3,0.7,0.6]]*4,'cases':cases,'rejections':rejections,'actual_results':None}
    exp={'scope':'Independent author expectations, not measurements','expected':{
      'M01':{'total':1568,'masked_per_time':176,'masked':1408,'visible':160,'all_time_masks_identical':True},
      'M02':{'total':1568,'masked_per_time':186,'masked':1488,'visible':80,'all_time_masks_identical':True},
      'M03':{'total':1568,'masked_per_time':147,'masked':1176,'visible':392,'all_time_masks_identical':True},
      'M04':{'total':12,'masked_per_time':3,'masked':6,'visible':6,'all_time_masks_identical':True},
      'P01':{'shape':[2,4,24],'first_token':[0,100,200,1,101,201,4,104,204,5,105,205,10,110,210,11,111,211,14,114,214,15,115,215],'first_scalar_by_token':[[0,2,20,22],[1000,1002,1020,1022]]},
      'P02':{'visible_indices':[[1,3],[0,2]],'masked_indices':[[0,2],[1,3]],'decoder_order':[[1,3,0,2],[0,2,1,3]],'masked_label_shape':[2,2,24]},
      'P03':{'mean':['1/5','7/10','2/5'],'unbiased_variance':['2/175','0','8/175'],'epsilon':'1/1000000','formula':'(x-mean)/(sqrt(unbiased_variance)+epsilon)','constant_channel_all_zero':True},
      'P04':{'scalar_count':96,'squared_error_sum':384,'mean_squared_error':4},
      'P05':{'both_normalized_targets_all_zero':True,'recovered_first_rgb':[[0.2,0.4,0.6],[0.3,0.5,0.7]],'display_uses_original_patch_statistics':True},
      'P06':{'correct_order_mse':0,'wrong_order_mse':400}},
      'rejection_ids':[x['id'] for x in rejections],'numeric_policy':{'dtype':'CPU float64','atol':1e-10,'rtol':1e-10},'actual_results':None}
    for p,value in [(inputs,data),(expected,exp)]:p.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps({'positive_cases':len(cases),'rejections':len(rejections),'coordinate_scalar_count':192,'execution':'materials only','actual_results':None}))


if __name__=='__main__':main()
