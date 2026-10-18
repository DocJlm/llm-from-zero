"""Create original still inputs and a frozen 96-request plan; never load a model."""
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import sys
from PIL import Image, ImageDraw, __version__ as pillow_version
from c_release_interfaces_v1 import prepare_image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CASES=[
 dict(id='teal-right',shape='notched-square',color=[32,160,128],box=[300,200,348,248],
      prompt='A teal notched square moves steadily to the right across a light gray background. The camera stays still.',constraints=['teal square','moves right','fixed camera']),
 dict(id='orange-left',shape='notched-square',color=[224,96,32],box=[372,200,420,248],
      prompt='An orange notched square moves steadily to the left across a light gray background. The camera stays still.',constraints=['orange square','moves left','fixed camera']),
 dict(id='red-line',shape='ball',color=[208,32,32],box=[300,200,348,248],
      prompt='A red ball moves to the right and crosses a vertical white line on a gray background. The camera stays still.',constraints=['red ball','moves right','crosses white line','fixed camera']),
 dict(id='blue-up',shape='triangle',color=[32,80,208],box=[336,240,384,288],
      prompt='A blue triangle moves upward across a light gray background. The camera stays still.',constraints=['blue triangle','moves up','fixed camera'])
]


def identity(path):
    data=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    out=ap.parse_args().output.resolve()
    if out.exists():ap.error('Keep existing evidence; choose a new directory')
    out.mkdir(parents=True)
    originals=out/'originals';prepared=out/'prepared';originals.mkdir();prepared.mkdir()
    images=[];panel=Image.new('RGB',(720,480),(248,248,248))
    for index,case in enumerate(CASES):
        image=Image.new('RGB',(720,480),(192,192,192));draw=ImageDraw.Draw(image)
        x0,y0,x1,y1=case['box'];color=tuple(case['color'])
        if case['shape']=='notched-square':
            draw.rectangle((x0,y0,x1-1,y1-1),fill=color);draw.rectangle((x0,y0,x0+11,y0+11),fill=(0,0,0))
        elif case['shape']=='ball':
            draw.rectangle((500,0,505,479),fill=(255,255,255));draw.ellipse((x0,y0,x1-1,y1-1),fill=color)
        else:draw.polygon(((x0+x1-1)//2,y0,x0,y1-1,x1-1,y1-1),fill=color)
        source=originals/(case['id']+'.png')
        with source.open('xb') as f:image.save(f,format='PNG')
        item=dict(**case,original=identity(source),rgb_sha256=hashlib.sha256(image.tobytes()).hexdigest(),width=720,height=480,prepared={})
        for model in ['svd14','cog5b-i2v']:
            destination=prepared/(case['id']+'__'+model+'.png')
            metadata=prepare_image(source,destination,model)
            with Image.open(destination) as check:
                assert list(check.size)==metadata['geometry']['output_wh']
                assert hashlib.sha256(check.convert('RGB').tobytes()).hexdigest()==metadata['rgb_pixel_sha256']
            item['prepared'][model]=dict(file=identity(destination),metadata=metadata)
        images.append(item)
        panel.paste(image.resize((360,240),Image.Resampling.NEAREST),((index%2)*360,(index//2)*240))
    with (out/'original-input-montage.png').open('xb') as f:panel.save(f,format='PNG')
    requests=[]
    for route in ['svd14','cog5b-t2v','cog5b-i2v']:
        variants=['motion127','motion200'] if route=='svd14' else ['official-cfg','reader-progress-v1']
        for case in images:
            for seed in [101,103,107,109]:
                for variant in variants:
                    image=None if route=='cog5b-t2v' else case['prepared'][route if route=='svd14' else 'cog5b-i2v']
                    requests.append(dict(job_id=f'{route}__{case["id"]}__{seed}__{variant}',route=route,case_id=case['id'],seed=seed,
                        variant=variant,source_commit='e8cd657656fa5d61688191730d0e03242bf4ed44' if route=='svd14' else '4aebdb4b661d351f35c329d8433dfce3b3929907',
                        prepared_image=image,prompt=None if route=='svd14' else case['prompt'],
                        evaluate_text_constraints=False if route=='svd14' else case['constraints'],
                        width=1024 if route=='svd14' else 720,height=576 if route=='svd14' else 480,
                        frames=14 if route=='svd14' else 49,latent_frames=None if route=='svd14' else 13,
                        steps=25 if route=='svd14' else 50,playback_fps=7 if route=='svd14' else 8,
                        fps_id=6 if route=='svd14' else None,motion_bucket_id=int(variant[6:]) if route=='svd14' else None,
                        cond_aug=.02 if route=='svd14' else None,decoding_t=14 if route=='svd14' else None,
                        explicit_output_adapter_required=route=='svd14',original_entry_output_fps=None if route=='svd14' else 8,
                        reader_sampler_adapter_required=variant=='reader-progress-v1',status='not_started',attempts=[],
                        weights_manifest=None,output=None,elapsed_seconds=None,peak_memory_bytes=None,metrics=None))
    assert len(requests)==len({r['job_id'] for r in requests})==96
    assert dict(Counter(r['route'] for r in requests))=={'svd14':32,'cog5b-t2v':32,'cog5b-i2v':32}
    with (out/'requests.jsonl').open('x',encoding='utf8',newline='\n') as f:
        for row in requests:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n')
    with (out/'inputs.json').open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(images,ensure_ascii=False,indent=2)+'\n')
    template=dict(status='awaiting_local_weights',source_commit=None,dependency_lock=None,device=None,
        weights=[dict(role=role,path=None,bytes=None,sha256=None,source_revision=None,license=None,loaded=False) for role in
            ['svd_main','svd_image_encoder','svd_output_filter','cog_t2v_transformer','cog_i2v_transformer','cog_vae','t5_shards_and_index','tokenizer_assets']],
        phases=[],attempts=[],sampler_resume_verified=False,media_verified=False)
    with (out/'runtime-template.json').open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(template,ensure_ascii=False,indent=2)+'\n')
    report=dict(created_at=datetime.now(timezone.utc).isoformat(),command=sys.argv,plan_complete=True,requests=96,
        route_counts=dict(Counter(r['route'] for r in requests)),original_inputs=4,prepared_inputs=8,
        source_inputs=[identity(HERE/p) for p in ['C_EXPERIMENT_DESIGN_V1.md','c_job_plan_v1.py','c_release_interfaces_v1.py']],
        outputs=[identity(p) for p in sorted(out.rglob('*')) if p.is_file()],
        runtime=dict(python=sys.version,pillow=pillow_version),source_readback=dict(tool='092a7e',finding='SVD mimwrite has no explicit fps; fps_id is not output container fps'),
        pretrained_weights=False,model_runs=0,media_encoded=False,GPU_used=False,real_runtime_fields='all null/not_started')
    with (out/'report.json').open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(output=str(out),requests=96,original_inputs=4,prepared_inputs=8,model_runs=0),ensure_ascii=False))


if __name__=='__main__':main()
