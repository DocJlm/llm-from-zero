"""Logical storage/operation dimensions, not measured GPU memory or speed."""
import argparse,json
from protocol import *
def budget():
    parameters=79524;positions=7+48+200+200
    return {'parameters':parameters,'parameter_count_source':'results/model-check-v1/results.json; actual constructed BeatFlow','float32_parameter_bytes':parameters*4,'float32_weight_gradient_two_moments_bytes':parameters*4*4,'one_explicit_attention_score_matrix_bytes':8*4*positions**2*4,'sequence_positions':positions,'worlds':768,'requests':6144,'training_worlds':576,'full_updates_per_arm_seed':2000,'arms':2,'seeds':[153,154,155],'total_full_design_updates':12000,'full_test_requests_per_model':768,'full_design_test_requests':4608,'GPU_design':[{'devices':n,'per_rank_batch':8//n,'global_batch':8,'measured_peak_memory':None,'measured_seconds':None,'measured_cost':None} for n in [1,2,4,8]],'caution':'Logical tensors only; excludes many activations, workspaces, runtime allocations and possible optimizer/master copies. SDPA need not materialize this score matrix.','full_learning_executed':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();o=new_dir(a.output);r=budget();write_json(o/'budget.json',r);print(json.dumps(r))
