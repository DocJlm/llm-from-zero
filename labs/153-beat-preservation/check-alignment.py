"""Compare timestamp mappings with exact rationals over all frozen templates."""
import argparse,json
from fractions import Fraction
from protocol import Store,new_dir,write_json,write_bytes

def nearest(x):
    return (2*x.numerator+x.denominator)//(2*x.denominator)

def check(data,output):
    out=new_dir(output);store=Store(data);plan=store.json('plan.json','plan');rows=[]
    for template,events in enumerate(plan['templates']):
        for ordinal,j in enumerate(events,1):
            seconds=Fraction(j,12)
            maps={'physical_seconds':nearest(seconds*50),
                  'endpoints_47_to_199':nearest(Fraction(j*199,47)),
                  'wrong_same_index':j}
            errors={name:float(abs(Fraction(k,50)-seconds)*1000) for name,k in maps.items()}
            assert errors['physical_seconds']<=10
            rows.append({'template':template,'event':ordinal,'video_frame':j,
                         'time_seconds_fraction':str(seconds),'control_frames':maps,'absolute_error_ms':errors})
    summary={name:{'mean_absolute_error_ms':sum(r['absolute_error_ms'][name] for r in rows)/len(rows),
                   'max_absolute_error_ms':max(r['absolute_error_ms'][name] for r in rows)} for name in maps}
    report={'passed':True,'templates':len(plan['templates']),'events':len(rows),'methods':summary,'rows':rows,
            'scope':'Exact coordinate comparison, not neural inference or resampling-quality measurement',
            'endpoint_method':'j*199/47 maps the two endpoint indices; it changes the physical time scale'}
    write_json(out/'results.json',report);write_json(out/'read-audit.json',store.audit)
    lines=['# 三种时间映射逐项比较','','所有误差为毫秒绝对值；时间列采用精确分数。端点法把索引0/47映射到0/199，这会改变实际时间比例。','','| 模板 | 第几次 | 视频帧 | 秒 | 物理时间法 | 端点比例法 | 错当同索引 |','|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        e=r['absolute_error_ms'];lines.append(f"| {r['template']} | {r['event']} | {r['video_frame']} | {r['time_seconds_fraction']} | {e['physical_seconds']:.3f} | {e['endpoints_47_to_199']:.3f} | {e['wrong_same_index']:.3f} |")
    write_bytes(out/'table.md',('\n'.join(lines)+'\n').encode('utf8'));print(json.dumps({'passed':True,'events':len(rows),'methods':summary}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args();check(a.data,a.output)
