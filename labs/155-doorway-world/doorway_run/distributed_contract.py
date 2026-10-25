"""Executable schedule/compatibility contract, not a DDP or BF16 training runtime."""

def execution(profile,world_size,micro_groups=1,precision='fp32'):
    budgets={'diagnostic':(4,12),'cpu-v1':(16,4000),'gpu-scaled-v1':(64,20000)}
    if profile not in budgets or type(world_size) is not int or world_size not in [1,2,4,8]:raise ValueError('Profile/world size')
    if precision not in ['fp32','bf16'] or type(micro_groups) is not int or micro_groups<1:raise ValueError('Precision/microbatch')
    worlds,updates=budgets[profile];groups=worlds//2
    if groups%world_size:raise ValueError('Whole layout groups cannot be split across these ranks')
    per_rank=groups//world_size
    if micro_groups>per_rank:raise ValueError('Microbatch exceeds rank allocation')
    ranks=[]
    for rank in range(world_size):
        ids=list(range(rank*per_rank,(rank+1)*per_rank));micro=[ids[i:i+micro_groups] for i in range(0,len(ids),micro_groups)]
        ranks.append({'rank':rank,'global_group_indices':ids,
                      'microbatches':[{'groups':g,'worlds':2*len(g),'no_sync':i<len(micro)-1,
                                       'loss_sum_scale':world_size/worlds} for i,g in enumerate(micro)]})
    return {'format':'doorway-distributed-contract-v1','profile':profile,'global_worlds':worlds,'global_groups':groups,
            'world_size':world_size,'precision':precision,'updates':updates,'ranks':ranks,
            'runtime_implemented':False,'DDP_run':False,'BF16_run':False,
            'global_schedule':'Generate groups, observation modes, view-order coins and pixel samples before rank slicing; never split the two branches of a group.',
            'synchronization':'Enter no_sync around forward and backward on all but the last microbatch. Clip and optimizer.step once after synchronization.',
            'failure_policy':'Bad data or nonfinite loss aborts the whole update on all ranks; never skip a rank or silently change the global denominator.'}

def resume(saved,requested,allow_world_size_change=False):
    exact=['profile','model','seed','precision','global_worlds','data_sha256','source_sha256','config_sha256']
    if any(saved[k]!=requested[k] for k in exact):raise ValueError('Resume identity/precision differs')
    fields=['update','model_state','optimizer_state','scheduler_state','scaler_state','CPU_RNG','CUDA_RNG_by_rank','global_schedule_cursor','best_validation']
    if any(k not in saved for k in fields):raise ValueError('Missing update-boundary state')
    if type(saved['update']) is not int or saved['update']<0:raise ValueError('Update cursor')
    changed=saved['world_size']!=requested['world_size']
    if changed and not allow_world_size_change:raise ValueError('World size change needs explicit numeric-equivalence experiment')
    if len(saved['CUDA_RNG_by_rank'])!=saved['world_size']:raise ValueError('Missing per-rank RNG states')
    return {'identity_compatible':True,'same_world_size':not changed,'bitwise_equivalence_claimed':False,
            'required_validation':'same-global-schedule tolerance comparison' if changed else 'continuous versus resumed same-precision/device-count comparison',
            'executed_runtime_validation':False}
