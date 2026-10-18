"""Create the original finite motion index and inspectable montage; no training."""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter,defaultdict
import argparse,hashlib,json,sys,traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def sha(data):return hashlib.sha256(data).hexdigest()
def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=sha(b))


def frame_bytes(cfg,x,y,color):
    w,h=cfg['width'],cfg['height'];s=cfg['side'];n=cfg['notch']
    assert 0<=x<=w-s and 0<=y<=h-s
    data=bytearray(bytes(cfg['background'])*(w*h))
    for dy in range(s):
        for dx in range(s):
            index=3*((y+dy)*w+x+dx)
            data[index:index+3]=bytes([0,0,0] if dx<n and dy<n else color)
    return bytes(data)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();out=args.output.resolve()
    if out.exists():ap.error('Existing evidence is never overwritten')
    cfg=json.loads((HERE/'b-data-inputs-v1.json').read_bytes());out.mkdir(parents=True)
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),command=sys.argv,passed=False,failure=None,
        inputs=[identity(HERE/p) for p in ['B_DATA_CONTRACT_V1.md','b-data-inputs-v1.json','b_build_data_v1.py']],
        trained_model_runs=0,downloaded_data=False,encoded_video=False)
    try:
        from PIL import Image,ImageDraw,__version__ as pillow_version
        groups=[]
        for x in cfg['start_x']:
            for y in cfg['start_y']:
                for color in cfg['colors']:
                    gid=f'x{x:02d}_y{y:02d}_{color}'
                    groups.append(dict(group_id=gid,x=x,y=y,color=color,sort_key=sha((cfg['version']+'|'+gid).encode('ascii'))))
        groups.sort(key=lambda g:(g['sort_key'],g['group_id']));assert len(groups)==60
        start=0
        for split,count in cfg['group_split_counts'].items():
            for g in groups[start:start+count]:g['split']=split
            start+=count
        rows=[];firsts=defaultdict(set);group_firsts=defaultdict(set);positions=defaultdict(set);directions=defaultdict(Counter)
        for g in groups:
            variants=[(g['split'],s) for s in cfg['speeds']]
            if g['split']=='test':variants.append(('test_speed_ood',cfg['ood_speed']))
            for split,s in variants:
                for d in cfg['directions']:
                    xs=[g['x']+d*s*j for j in range(cfg['frames'])]
                    frames=[frame_bytes(cfg,x,g['y'],cfg['colors'][g['color']]) for x in xs]
                    direction='left' if d<0 else 'right'
                    row=dict(id=f"{g['group_id']}_{direction}_s{s}",group_id=g['group_id'],split=split,
                        color=g['color'],direction=d,speed_pixels_per_frame=s,
                        caption=f"{g['color']} notched square moves {direction} {s} pixels per frame",
                        condition=[d,s],positions=[[x,g['y']] for x in xs],timestamps=[j/cfg['fps'] for j in range(cfg['frames'])],
                        shape=[cfg['frames'],cfg['height'],cfg['width'],3],dtype='uint8',
                        first_frame_sha256=sha(frames[0]),frame_sha256=[sha(b) for b in frames],clip_rgb_sha256=sha(b''.join(frames)))
                    rows.append(row);firsts[split].add(row['first_frame_sha256']);group_firsts[g['group_id']].add(row['first_frame_sha256'])
                    positions[g['group_id']].add(tuple(xs));directions[split][direction]+=1
        counts=dict(Counter(r['split'] for r in rows));assert counts==cfg['expected_clip_counts']
        assert len({r['id'] for r in rows})==len(rows)==260
        assert all(len(v)==1 for v in group_firsts.values())
        assert all(len(positions[g['group_id']])==(6 if g['split']=='test' else 4) for g in groups)
        for a,b in [('train','validation'),('train','test'),('validation','test'),('train','test_speed_ood'),('validation','test_speed_ood')]:assert firsts[a].isdisjoint(firsts[b])
        assert firsts['test_speed_ood']==firsts['test']
        assert all(c['left']==c['right'] for c in directions.values())
        controls=[]
        for s in [1,2,3]:
            target=[s*j for j in range(9)];copy=[0]*9;reverse=[-s*j for j in range(9)]
            copy_mae=sum(abs(a-b) for a,b in zip(copy,target))/9
            reverse_mae=sum(abs(a-b) for a,b in zip(reverse,target))/9
            assert copy_mae==4*s and reverse_mae==8*s
            controls.append(dict(speed=s,copy_position_mae=copy_mae,copy_endpoint_error=8*s,copy_direction_correct=False,reverse_position_mae=reverse_mae,analytic_control=True))
        index=out/'clips.jsonl';index.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
        groupfile=out/'groups.json';groupfile.write_text(json.dumps(groups,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        # Every selected frame is freshly rendered from the contract; no generated model output.
        gid=groups[0]['group_id'];sample=[r for r in rows if r['group_id']==gid and r['speed_pixels_per_frame']<=2]
        montage=Image.new('RGB',(9*64,4*84),(244,244,244));draw=ImageDraw.Draw(montage)
        for k,r in enumerate(sample):
            draw.text((4,k*84+3),r['id'],fill=(20,20,20))
            for j,(x,y) in enumerate(r['positions']):
                image=Image.frombytes('RGB',(64,64),frame_bytes(cfg,x,y,cfg['colors'][r['color']]))
                montage.paste(image,(j*64,k*84+20))
        panel=out/'paired-motion-montage.png';montage.save(panel)
        report.update(passed=True,groups=len(groups),clips=len(rows),counts=counts,direction_counts={k:dict(v) for k,v in directions.items()},
            first_frame_hash_disjoint_across_main_splits=True,test_ood_intentionally_shares_test_groups=True,
            all_variants_share_group_first_frame=True,all_rectangles_in_bounds=True,
            observation_span_seconds=2,nominal_container_duration_at_4fps=2.25,
            negative_controls=controls,outputs=[identity(index),identity(groupfile),identity(panel)],
            montage_groups=[gid],montage_model_output=False,runtime=dict(python=sys.version,Pillow=pillow_version),
            full_B_training_design_complete=False)
    except Exception:report['failure']=traceback.format_exc()
    finally:
        report['completed_at']=datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__':main()
