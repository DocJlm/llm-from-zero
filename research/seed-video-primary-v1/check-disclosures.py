"""Check the logic of disclosure ranges; do not turn brackets into exact sizes."""
from pathlib import Path
from fractions import Fraction
import json
D=Path(__file__).resolve().parent
bounds={'text_tokens':[10**9,10**13],'image_count_strict_lower':10**9,'audio_hours_strict_lower':10**6,'video_hours_strict_lower':10**6}
assert Fraction(bounds['text_tokens'][1],bounds['text_tokens'][0])==10000
examples=[{'old':2000000,'new':1100000},{'old':1100000,'new':2000000},{'old':1500000,'new':1500000}]
assert all(x['old']>10**6 and x['new']>10**6 for x in examples)
assert [x['new']>x['old'] for x in examples]==[False,True,False]
# Both tracks can come from the same underlying recordings.
video_hours=1200000;associated_audio_hours=1200000;standalone_audio_hours=10000
distinct_recording_hours=video_hours+standalone_audio_hours
assert associated_audio_hours+standalone_audio_hours>10**6 and distinct_recording_hours<video_hours+associated_audio_hours+standalone_audio_hours
out={'status':'passed','groups':1,'bounds_per_disclosure':bounds,'numeric_bounds_checked':10,'versions':['Seedance2.0','Seedance2.5'],
 'text_interval_span_ratio':10000,'original_compatible_video_hour_examples':examples,'equal_brackets_do_not_prove_equal_sizes_or_growth':True,
 'original_overlapping_audio_video_example':{'video_hours':video_hours,'associated_audio_hours':associated_audio_hours,'standalone_audio_hours':standalone_audio_hours,'distinct_recording_hours':distinct_recording_hours},
 'source_claims_not_independently_audited':True,'data_summary_is_not_architecture_report':True,'model_calls':0,'GPU_runs':0,'paid_cloud_usage':0}
with (D/'disclosure-checks-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'status':'passed','groups':1,'numeric_bounds_checked':10}))
