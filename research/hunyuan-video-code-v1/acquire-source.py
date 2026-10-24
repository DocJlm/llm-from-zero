from fetch_primary import *
ids=read(R/'research/hunyuan-video-primary-v1/acquisition-intake.json')['identities']
paths={
'video':['sample_video.py','hyvideo/inference.py','hyvideo/config.py','hyvideo/diffusion/schedulers/scheduling_flow_match_discrete.py','hyvideo/diffusion/pipelines/pipeline_hunyuan_video.py','hyvideo/modules/models.py','hyvideo/modules/attenion.py','hyvideo/vae/__init__.py'],
'i2v':['sample_image2video.py','hyvideo/inference.py','hyvideo/config.py','hyvideo/diffusion/schedulers/scheduling_flow_match_discrete.py','hyvideo/diffusion/pipelines/pipeline_hunyuan_video.py','hyvideo/modules/models.py','hyvideo/text_encoder/__init__.py','hyvideo/diffusion/flow/transport.py','hyvideo/diffusion/flow/path.py','train_image2video_lora.py','hyvideo/hyvae_extract/dataset.py','hyvideo/hyvae_extract/run.py','hyvideo/dataset/video_loader.py'],
'video15':['generate.py','hyvideo/pipelines/hunyuan_video_pipeline.py','hyvideo/pipelines/hunyuan_video_sr_pipeline.py','hyvideo/pipelines/pipeline_utils.py','hyvideo/schedulers/scheduling_flow_match_discrete.py','hyvideo/models/transformers/hunyuanvideo_1_5_transformer.py','hyvideo/models/transformers/modules/attention.py','hyvideo/models/transformers/modules/ssta_attention.py','hyvideo/models/transformers/modules/upsample.py','hyvideo/models/text_encoders/__init__.py','hyvideo/models/vision_encoder/__init__.py','hyvideo/commons/infer_state.py','hyvideo/commons/parallel_states.py','hyvideo/utils/infer_utils.py','hyvideo/utils/multitask_utils.py','train.py']}
targets=[]
for key,names in paths.items():
    obj=ids[key]
    for name in names:targets.append((key+'/'+name,'https://raw.githubusercontent.com/'+obj['repo']+'/'+obj['sha']+'/'+name))
save('acquisition-source.json',{'identities':{k:ids[k] for k in paths},'sources':batch(targets),'runtime_reading':'downloaded_not_read'})
