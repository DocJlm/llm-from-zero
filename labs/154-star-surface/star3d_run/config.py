from star3d_run.common import VARIANTS

PROFILES={
 'diagnostic':{'updates':6,'global_batch':2,'queries':64,'warmup':2,'validate_every':3,'resolution':16,'device':'cpu'},
 'cpu':{'updates':5000,'global_batch':4,'queries':512,'warmup':100,'validate_every':250,'resolution':64,'device':'cpu'},
 'gpu':{'updates':20000,'global_batch':16,'queries':2048,'warmup':400,'validate_every':250,'resolution':64,'device':'cuda'}}

def make(profile,variant,seed=17,world_size=1,micro_batch=None,precision='fp32'):
    if profile not in PROFILES or variant not in VARIANTS or seed not in [17,29,43]:raise ValueError('Profile/variant/seed')
    cfg={'format':2,'profile':profile,'variant':variant,'seed':seed,**PROFILES[profile],
         'world_size':world_size,'lr':.0003,'weight_decay':.01,'gradient_clip':1.,'precision':precision,'chunk_size':4096}
    cfg['micro_batch']=micro_batch or cfg['global_batch']//world_size
    validate(cfg);return cfg

def validate(cfg):
    profile=cfg['profile']
    if cfg['format']!=2 or profile not in PROFILES or cfg['variant'] not in VARIANTS or cfg['seed'] not in [17,29,43]:raise ValueError('Run configuration')
    for k,v in PROFILES[profile].items():
        if cfg[k]!=v:raise ValueError('Budget or protocol changed: '+k)
    world=cfg['world_size'];micro=cfg['micro_batch']
    if type(world) is not int or world not in [1,2,4] or cfg['global_batch']%world:raise ValueError('World/global batch')
    local=cfg['global_batch']//world
    if type(micro) is not int or micro<1 or local%micro:raise ValueError('Microbatch must divide local batch')
    if cfg['precision'] not in ['fp32','bf16'] or (cfg['precision']=='bf16' and cfg['device']!='cuda'):raise ValueError('Precision mode')
    if cfg['lr']!=.0003 or cfg['weight_decay']!=.01 or cfg['gradient_clip']!=1. or cfg['chunk_size']!=4096:raise ValueError('Frozen optimizer/prediction contract')
    return cfg
