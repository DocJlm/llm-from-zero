"""Author finite input tables and hand-declared expectations, before implementation.

No sampling/decoding implementation is used to obtain the expected selections.
This material generator refuses to overwrite either frozen JSON file.
"""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def main():
    destinations = [HERE/'timeline-inputs-v1.json', HERE/'timeline-expected-v1.json']
    if any(p.exists() for p in destinations):
        raise SystemExit('Existing authored v1 material refused.')
    pts = ['1000','1040','1120','1160','1320','1400','1440']
    duration = ['40','80','40','160','80','40','80']
    position = ['left','slot','slot','slot','right','right','right']
    content = ['left-dark','slot-dark','slot-light','slot-dark','right-dark','right-dark','right-dark']
    source = {'source_id':'authored-vfr-seven','time_base':[1,1000],
              'origin_tick':'1000','end_tick':'1520',
              'timestamp_provenance':'author_declared_pts_not_ffprobe_output',
              'frames':[{'frame_id':f'F{i}','pts_tick':p,'duration_tick':d,
                         'content_id':c,'state':{'card':x,'lamp_on':i==2}}
                        for i,(p,d,c,x) in enumerate(zip(pts,duration,content,position))]}
    cases = []
    expected = []

    def add(case_id, operation, args, result):
        cases.append({'id':case_id,'operation':operation,**args})
        expected.append({'id':case_id,'expected':result})

    add('T01','normalize',{}, {'times':['0','1/25','3/25','4/25','8/25','2/5','11/25'],
        'durations':['1/25','2/25','1/25','4/25','2/25','1/25','2/25'],
        'end':'13/25','source_frame_count':7,'unique_content_count':4})
    add('T02','uniform_slots',{'count':4,'policy':'nearest_pts'},
        {'queries':['13/200','39/200','13/40','91/200'],'frames':['F1','F3','F4','F6'],
         'signed_errors':['-1/40','-7/200','-1/200','-3/200'],
         'successes':4,'unique_frames':4,'unique_contents':2,'lamp_evidence':'unobserved'})
    add('T03','uniform_slots',{'count':8,'policy':'nearest_pts'},
        {'queries':['13/400','39/400','13/80','91/400','117/400','143/400','169/400','39/80'],
         'frames':['F1','F2','F3','F3','F4','F4','F6','F6'],
         'signed_errors':['3/400','9/400','-1/400','-27/400','11/400','-3/80','7/400','-19/400'],
         'successes':8,'unique_frames':5,'unique_contents':3,'lamp_evidence':'observed'})
    add('T04','uniform_slots',{'count':8,'policy':'nearest_pts','max_error':'1/20'},
        {'frames':['F1','F2','F3',None,'F4','F4','F6','F6'],
         'statuses':['selected','selected','selected','too_far','selected','selected','selected','selected'],
         'successes':7,'query_count':8,'success_fraction':'7/8','unique_frames':5,'unique_contents':3})
    add('T05','sample',{'queries':['2/25'],'policy':'nearest_pts'},
        {'frames':['F1'],'signed_errors':['-1/25'],'tie_policy':'earlier_pts'})
    add('T06','sample',{'queries':['1/4'],'policy':'nearest_pts','max_error':'2/25'},
        {'frames':['F4'],'signed_errors':['7/100'],'future':[True],'statuses':['selected']})
    add('T07','sample',{'queries':['1/4'],'policy':'causal_previous'},
        {'frames':['F3'],'signed_errors':['-9/100'],'future':[False],'statuses':['selected']})
    add('T08','sample',{'queries':['1/4'],'policy':'causal_previous','max_error':'2/25'},
        {'frames':[None],'statuses':['too_far'],'success_fraction':'0'})
    add('T09','sample',{'queries':['-1/1000','0','1/25','3/25','4/25','8/25','2/5','11/25','13/25'],
                       'policy':'hold_interval'},
        {'frames':[None,'F0','F1','F2','F3','F4','F5','F6',None],
         'statuses':['out_of_segment']+['selected']*7+['out_of_segment'],'success_fraction':'7/9'})
    add('T10','sample',{'source_edits':[{'path':['frames',3,'duration_tick'],'value':'40'}],
                       'queries':['11/50'],'policy':'hold_interval'},
        {'frames':[None],'statuses':['uncovered']})
    add('T11','sample',{'source_edits':[{'path':['frames',6,'duration_tick'],'value':None}],
                       'queries':['1/2'],'policy':'hold_interval'},
        {'frames':[None],'statuses':['unknown_duration']})
    add('T12','sample',{'queries':['441/1000','89/200','9/20'],'policy':'nearest_pts'},
        {'frames':['F6','F6','F6'],'successes':3,'query_count':3,'unique_frames':1,'unique_contents':1})
    add('T13','packet_order',{'packet_table':'authored-four-reordered'},
        {'decode_ids':['P0','P1','P2','P3'],'presentation_ids':['P0','P2','P3','P1'],
         'all_pts_ge_dts':True,'origin_relative_presentation_times':['0','1/25','2/25','3/25']})
    add('T14','rate_counterexample',{'frame_index':3,'assumed_constant_rate':'25','authored_count_over_span_rate':'175/13'},
        {'true_time':'4/25','index_over_constant':'3/25','constant_signed_error':'-1/25',
         'index_over_average':'39/175','average_signed_error':'11/175'})
    add('T15','audio_clock',{'audio_time_base':[1,48000],'audio_start_tick':'45600','sample_offset':'8160'},
        {'absolute_time':'28/25','common_relative_time':'3/25','audio_independent_zero':'17/100',
         'independent_reset_error':'1/20','aligned_source_frame':'F2'})
    add('T16','crop',{'interval':['1/10','7/20'],'selection':'pts_inside','reset_origin':'1/10'},
        {'frames':['F2','F3','F4'],'reset_pts':['1/50','3/50','11/50'],
         'inverse_source_times':['3/25','4/25','8/25']})
    add('T17','crop',{'interval':['1/10','7/20'],'selection':'interval_overlap','reset_origin':'1/10'},
        {'frames':['F1','F2','F3','F4'],
         'clipped_intervals':[['1/10','3/25'],['3/25','4/25'],['4/25','8/25'],['8/25','7/20']],
         'reset_intervals':[['0','1/50'],['1/50','3/50'],['3/50','11/50'],['11/50','1/4']],
         'union_duration':'1/4'})
    add('T18','interval_iou',{'truth':['3/25','4/25'],'predictions':[['1/10','1/5'],['0','1/10'],None]},
        {'iou':['2/5','0',None],'submitted_predictions':3,'known_predictions':2,'unknown_predictions':1})
    add('T19','affine_clock',{'scale':'1001/1000','offset':'-1/20','local_times':['0','100']},
        {'common_times':['-1/20','2001/20'],'offset_only_residual_at_100':'1/10'})
    add('T20','tick_precision',{'origin_tick':'9007199254740992','pts_tick':'9007199254740993','time_base':[1,1000]},
        {'relative_seconds':'1/1000','scope':'authored_numeric_boundary_not_physical_record'})
    add('T21','sample',{'queries':[],'policy':'nearest_pts'},
        {'frames':[],'statuses':[],'successes':0,'query_count':0,'success_fraction':None,'unique_frames':0,'unique_contents':0})
    add('T22','sample',{'source_edits':[{'path':['frames'],'value':[]}],'queries':['0'],'policy':'nearest_pts'},
        {'frames':[None],'statuses':['no_frame'],'successes':0,'query_count':1,'success_fraction':'0'})
    add('T23','sample',{'queries':['2/25'],'policy':'nearest_pts','max_error':'1/25'},
        {'frames':['F1'],'signed_errors':['-1/25'],'statuses':['selected']})

    rejection_cases = []
    mutations = [
        ('N01',['time_base',1],0,'invalid_time_base'),
        ('N02',['time_base',0],0,'invalid_time_base'),
        ('N03',['time_base',1],True,'invalid_time_base'),
        ('N04',['frames',2,'pts_tick'],None,'missing_pts'),
        ('N05',['frames',2,'pts_tick'],'1040','non_increasing_pts'),
        ('N06',['frames',3,'pts_tick'],'1100','non_increasing_pts'),
        ('N07',['frames',1,'frame_id'],'F0','duplicate_frame_id'),
        ('N08',['frames',2,'duration_tick'],'-1','invalid_duration'),
        ('N09',['frames',2,'duration_tick'],'0','invalid_duration'),
        ('N10',['frames',2,'duration_tick'],'80','overlapping_duration'),
        ('N11',['frames',6,'duration_tick'],'81','duration_exceeds_end'),
        ('N12',['origin_tick'],'1001','pts_out_of_segment'),
        ('N13',['end_tick'],'1000','invalid_segment'),
        ('N14',['frames',0,'pts_tick'],'1000.5','invalid_tick'),
        ('N15',['frames',0,'pts_tick'],'9223372036854775808','tick_out_of_int64'),
    ]
    for i,p,v,error in mutations:
        rejection_cases.append({'id':i,'operation':'normalize','source_edits':[{'path':p,'value':v}],
                                'expected_status':'rejected','expected_reason':error})
    for i,op,args,reason in [
        ('N16','sample',{'queries':['0'],'policy':'nearest_pts','max_error':'-1'},'invalid_tolerance'),
        ('N17','uniform_slots',{'count':0,'policy':'nearest_pts'},'invalid_count'),
        ('N18','uniform_slots',{'count':True,'policy':'nearest_pts'},'invalid_count'),
        ('N19','sample',{'queries':['0'],'policy':'invented'},'unknown_policy'),
        ('N20','sample',{'queries':['nan'],'policy':'nearest_pts'},'invalid_fraction'),
        ('N21','interval_iou',{'truth':['0','0'],'predictions':[['0','1']]},'invalid_interval'),
        ('N22','affine_clock',{'scale':'0','offset':'0','local_times':['0']},'invalid_clock_scale'),
    ]:
        rejection_cases.append({'id':i,'operation':op,**args,'expected_status':'rejected','expected_reason':reason})

    inputs={'schema_version':1,'scope':'Author-declared finite timing materials, not observed FFmpeg/model data',
            'actual_results':None,'source':source,
            'event_truth':{'lamp_on':['3/25','4/25'],'truth_provenance':'authored_state_interval'},
            'packet_table':{'id':'authored-four-reordered','time_base':[1,1000],'origin_tick':'1000',
                'packets':[{'id':i,'pts_tick':p,'dts_tick':d,'pict_type':k} for i,p,d,k in [
                    ('P0','1000','920','I'),('P1','1120','960','P'),('P2','1040','1000','B'),('P3','1080','1040','B')]],
                'scope':'Separate pedagogical table, not the seven-frame source or measured compressed packets'},
            'cases':cases,'rejection_cases':rejection_cases,
            'validation_precedence':'Parse types/ranges, validate segment, all frame identities and PTS order, then duration spans; then operation arguments.'}
    answers={'schema_version':1,'scope':'Declared expectations before processor implementation; not experimental output',
             'actual_results':None,'cases':expected}
    assert len(cases)==23 and len(rejection_cases)==22
    for p,obj in zip(destinations,[inputs,answers]):
        p.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'authored_cases':len(cases),'rejection_expectations':len(rejection_cases),'processor_executed':False}))


if __name__=='__main__':
    main()
