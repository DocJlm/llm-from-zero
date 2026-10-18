"""C request planning and native/thumbnail diagnostics; no model loading."""
from pathlib import Path
from collections import Counter, defaultdict
import argparse
import hashlib
import json
import re
import numpy as np
from PIL import Image
import data_eval_v1 as material

HERE=Path(__file__).resolve().parent
RELEASE=HERE/'c-release-v1.json'
LABELS={'color':['red','green','blue'],'brightness':['dim','bright'],
        'position':['top_left','top_right','bottom_left','bottom_right'],'pattern':['solid','checker']}


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def pixel_sha(array):
    return hashlib.sha256(np.asarray(array,dtype=np.uint8).tobytes()).hexdigest()


def inside(root,relative):
    root=Path(root).resolve();path=(root/relative).resolve()
    if not path.is_relative_to(root):raise ValueError('path outside artifact directory')
    return path


def native(image16):
    return np.asarray(Image.fromarray(np.asarray(image16,dtype=np.uint8)).resize((384,384),Image.Resampling.NEAREST))


def thumbnail(array):
    array=np.asarray(array)
    if array.shape!=(384,384,3) or array.dtype!=np.uint8:raise ValueError('native RGB must be 384x384 uint8')
    return np.asarray(Image.fromarray(array).resize((16,16),Image.Resampling.NEAREST))


def question(attribute):
    return ('This is pixel art with one colored square on a gray background. '
            'Report the square '+attribute+'. Reply with exactly one label from: '+', '.join(LABELS[attribute])+'.')


def generation_prompt(condition):
    x,y=material.POSITIONS[condition['position']]
    pattern='a solid color' if condition['pattern']=='solid' else 'a 4 by 4 checkerboard of alternating full and 75 percent color intensity'
    return (f"A flat 384 by 384 pixel-art RGB image on a plain gray background. Draw exactly one {condition['color']} "
            f"square, 96 by 96 pixels, with its top-left corner at ({x*24}, {y*24}). The square has {pattern}. "
            "Either bright or dim color is allowed. No text, border, shadow, perspective, or other objects.")


def parse_answer(raw,attribute):
    if not isinstance(raw,str):return None
    value=raw.strip().lower().rstrip('.!').strip()
    aliases={'top left':'top_left','top-left':'top_left','top right':'top_right','top-right':'top_right',
             'bottom left':'bottom_left','bottom-left':'bottom_left','bottom right':'bottom_right','bottom-right':'bottom_right'}
    value=aliases.get(value,value)
    return value if value in LABELS[attribute] else None


def structure(array,condition=None):
    a=np.asarray(array,dtype=np.int16)
    if a.shape!=(384,384,3):raise ValueError('native image shape mismatch')
    ys,xs=np.where(a.max(-1)-a.min(-1)>=40)
    box=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)] if len(xs) else None
    output={'foreground_pixels':len(xs),'bbox':box,'geometry_match':False}
    if condition is not None:
        x,y=material.POSITIONS[condition['position']]
        output['expected_bbox']=[x*24,y*24,(x+4)*24,(y+4)*24]
        output['geometry_match']=box==output['expected_bbox'] and len(xs)==96*96
    return output


def generate_plan(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False);(output/'inputs').mkdir()
    scenes,requests=material.load_data(HERE/'results/data-v1')
    main=[s for s in scenes.values() if s['split']=='test']
    validation=next(s for s in scenes.values() if s['split']=='validation')
    def swap(s):
        color=list(material.PALETTE);other={**s,'color':color[(color.index(s['color'])+1)%3]}
        return scenes[material.scene_id(other)]
    used={s['scene_id']:s for s in main+[validation,swap(validation)]}
    inputs={}
    for index,(key,scene) in enumerate(sorted(used.items())):
        array=native(material.render(scene));file=f'inputs/s{index:03}.png'
        Image.fromarray(array).save(output/file)
        inputs[key]={'file':file,'file_sha256':digest(output/file),'native_pixel_sha256':pixel_sha(array),
                     'original_pixel_sha256':scene['pixel_sha256'],'native_shape':[384,384,3],'scale':24}
    jobs=[]
    def qjobs(stage,source,attributes):
        for attribute in attributes:
            pair=f'{stage}/{source["scene_id"]}/{attribute}'
            for condition in ['full','no_image','swap_color']:
                actual=swap(source) if condition=='swap_color' else source
                jobs.append({'job_id':pair+'/'+condition,'pair_id':pair,'stage':stage,'task':'Q','condition':condition,
                             'attribute':attribute,'prompt':question(attribute),
                             'input':None if condition=='no_image' else inputs[actual['scene_id']],
                             'expected_answer':actual[attribute],'status':'not_started','result':None})
    def codec_job(stage,scene):
        jobs.append({'job_id':f'{stage}/{scene["scene_id"]}/codec_R','stage':stage,'task':'codec_R',
                     'input':inputs[scene['scene_id']],'status':'not_started','result':None})
    def gjobs(stage,conditions,seeds):
        for condition in conditions:
            key='/'.join(condition.values())
            for seed in seeds:
                random_seed=int.from_bytes(hashlib.sha256(f'C/{stage}/{key}/{seed}'.encode()).digest()[:8],'big')%(2**63-1)
                for cfg in [5,1]:
                    jobs.append({'job_id':f'{stage}/G/{key}/seed{seed}/cfg{cfg}','stage':stage,'task':'G',
                                 'prompt':generation_prompt(condition),'condition':condition,'cfg':cfg,'seed':seed,
                                 'rng_seed':random_seed,'temperature':1.,'image_codes':576,'status':'not_started','result':None})
    qjobs('preflight',validation,['color']);codec_job('preflight',validation)
    gjobs('preflight',[dict(color='red',position='top_left',pattern='solid')],[11])
    for scene in main:qjobs('main',scene,LABELS);codec_job('main',scene)
    conditions=[dict(color=color,position=position,pattern=pattern)
                for color in material.PALETTE for position in material.POSITIONS for pattern in material.PATTERNS]
    gjobs('main',conditions,[11,29,47,83])
    material.dump(output/'inputs.json',inputs);material.dump_lines(output/'requests.jsonl',jobs)
    manifest={'schema':'lab113-C-plan-v1','inputs':len(inputs),'requests':len(jobs),
              'stage_counts':dict(Counter(j['stage'] for j in jobs)),
              'main_tasks':dict(Counter(j['task'] for j in jobs if j['stage']=='main')),
              'requests_sha256':digest(output/'requests.jsonl'),'inputs_sha256':digest(output/'inputs.json'),
              'release_sha256':digest(RELEASE),'planner_sha256':digest(__file__),'model_jobs_executed':0}
    material.dump(output/'manifest.json',manifest)
    material.dump(output/'human-review-template.json',{'status':'not_started','fields':['job_id','extra_objects','text_present',
                          'square_geometry','checker_pattern','prompt_match','reviewer','notes'],'rows':[]})
    return manifest


def load_plan(directory):
    directory=Path(directory);m=json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    for name,field in [('requests.jsonl','requests_sha256'),('inputs.json','inputs_sha256')]:
        if digest(directory/name)!=m[field]:raise ValueError('plan identity mismatch: '+name)
    if m['release_sha256']!=digest(RELEASE) or m['planner_sha256']!=digest(__file__):
        raise ValueError('planner/release differs from frozen plan')
    jobs=material.read_lines(directory/'requests.jsonl');inputs=json.loads((directory/'inputs.json').read_text(encoding='utf-8'))
    if len({j['job_id'] for j in jobs})!=len(jobs):raise ValueError('duplicate planned job')
    for item in inputs.values():
        p=inside(directory,item['file'])
        if digest(p)!=item['file_sha256']:raise ValueError('input PNG identity mismatch')
        with Image.open(p) as im:
            im.load();a=np.asarray(im.convert('RGB'))
        if a.shape!=(384,384,3) or pixel_sha(a)!=item['native_pixel_sha256']:
            raise ValueError('input RGB identity mismatch')
    return jobs


def evaluate(plan,runs,stage):
    jobs={j['job_id']:j for j in load_plan(plan) if j['stage']==stage};provided={}
    for directory in runs:
        directory=Path(directory)
        for row in material.read_lines(directory/'records.jsonl'):
            key=row['job_id']
            if key not in jobs or key in provided:raise ValueError('duplicate, unknown or wrong-stage job_id')
            provided[key]=(row,directory)
    rows=[]
    for key,job in jobs.items():
        value=provided.get(key);record=value[0] if value else None
        item={'job_id':key,'task':job['task'],'condition':job.get('condition'),'attribute':job.get('attribute'),
              'pair_id':job.get('pair_id'),'cfg':job.get('cfg'),'status':record['status'] if record else 'missing',
              'format_valid':False,'correct':False}
        if record is None or record['status']!='ok':
            item['reason']='missing' if record is None else record.get('reason','runtime_error');rows.append(item);continue
        if job['task']=='Q':
            raw=record.get('raw_answer');answer=parse_answer(raw,job['attribute'])
            item.update(raw_answer=raw,parsed_answer=answer,format_valid=answer is not None,correct=answer==job['expected_answer'])
        else:
            try:
                p=inside(value[1],record['image_file'])
                if digest(p)!=record['image_file_sha256']:raise ValueError('output file SHA mismatch')
                with Image.open(p) as im:
                    im.load()
                    if im.mode!='RGB' or im.size!=(384,384):raise ValueError('native output mode/size')
                    array=np.array(im)
                if pixel_sha(array)!=record['native_pixel_sha256']:raise ValueError('native output pixel SHA')
                small=thumbnail(array);parsed=material.parse_square(small.tolist())
                item.update(format_valid=True,native=structure(array,job.get('condition') if job['task']=='G' else None),
                            thumbnail_parsed=parsed)
                if job['task']=='G':
                    item['thumbnail_condition_match']=parsed['valid'] and all(parsed[k]==v for k,v in job['condition'].items())
                else:
                    original=inside(plan,job['input']['file'])
                    with Image.open(original) as im:target=np.array(im.convert('RGB'))
                    item['native_mse_RGB']=float(np.square(array.astype(np.float64)-target).mean())
                    item['thumbnail_mse_RGB']=float(np.square(small.astype(np.float64)-thumbnail(target)).mean())
            except Exception as error:item['reason']=repr(error)
        rows.append(item)
    groups=defaultdict(list)
    for row in rows:
        group=('Q/'+row['condition']+'/'+row['attribute'] if row['task']=='Q' else
               'G/cfg'+str(row['cfg']) if row['task']=='G' else 'codec_R')
        groups[group].append(row)
    summaries={}
    for group,items in groups.items():
        n=len(items);valid=sum(x['format_valid'] for x in items)
        summary={'requests':n,'format_valid':valid,'status_counts':dict(Counter(x['status'] for x in items))}
        if group.startswith('Q/'):
            correct=sum(x['correct'] for x in items)
            summary.update(correct=correct,accuracy_all=correct/n,accuracy_given_parseable=correct/valid if valid else None)
        elif group.startswith('G/'):
            summary.update(native_geometry_matches=sum(x.get('native',{}).get('geometry_match',False) for x in items),
                           thumbnail_matches=sum(x.get('thumbnail_condition_match',False) for x in items))
        else:
            scored=[x['native_mse_RGB'] for x in items if 'native_mse_RGB' in x]
            summary.update(scored=len(scored),native_mse_given_valid=sum(scored)/len(scored) if scored else None)
        summaries[group]=summary
    pairs=defaultdict(dict)
    for row in rows:
        if row['task']=='Q':pairs[row['pair_id']][row['condition']]=row
    pair_rows=[]
    for key,pair in pairs.items():
        full,swap=pair.get('full',{}),pair.get('swap_color',{})
        available=full.get('format_valid',False) and swap.get('format_valid',False)
        pair_rows.append({'pair_id':key,'both_parseable':available,
                          'answer_changed':full.get('parsed_answer')!=swap.get('parsed_answer') if available else None,
                          'both_correct':full.get('correct',False) and swap.get('correct',False)})
    return {'stage':stage,'expected_requests':len(jobs),'records_received':len(provided),'groups':summaries,
            'pairs':pair_rows,'rows':rows,'boundary':'native/thumbnail synthetic-task diagnostics, not general image quality'}


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('plan');a.add_argument('--output',type=Path,required=True)
    e=sub.add_parser('evaluate');e.add_argument('--plan',type=Path,required=True);e.add_argument('--runs',type=Path,nargs='+',required=True)
    e.add_argument('--stage',choices=['preflight','main'],required=True);e.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.command=='plan':result=generate_plan(args.output)
    else:
        args.output.mkdir(parents=True,exist_ok=False)
        try:
            result=evaluate(args.plan,args.runs,args.stage);material.dump(args.output/'report.json',result)
        except Exception as error:
            material.dump(args.output/'failure.json',{'error':repr(error)});raise
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','pairs']},ensure_ascii=False))


if __name__=='__main__':main()
