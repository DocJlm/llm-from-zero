"""Freeze independently authored expectations using only the standard library."""
from pathlib import Path
from fractions import Fraction as Q
import json
import math

ROOT = Path(__file__).resolve().parent


def main():
    files = [ROOT/'timesformer-c3-inputs-v1.json', ROOT/'timesformer-c3-expected-v1.json']
    if any(p.exists() for p in files):
        raise SystemExit('Preserve frozen materials.')
    inputs = [
        {'id':'T01','op':'patch','B':2,'T':3,'H':4,'W':6},
        {'id':'T02','op':'core','B':2,'T':3,'H':4,'W':6,'tag_cls':False},
        {'id':'T03','op':'core','B':2,'T':3,'H':4,'W':6,'tag_cls':True},
        {'id':'T04','op':'initialization','depth':3},
        {'id':'T05','op':'block','kind':'divided_space_time'},
        {'id':'T06','op':'block','kind':'joint_space_time'},
        {'id':'T07','op':'positions'},
        {'id':'T08','op':'sampling'},
        {'id':'T09','op':'meter','logits':[[8,0],[-3,0],[-3,0]]},
        {'id':'T10','op':'accumulate','unused':False,'steps':10,'accumulate':8,'lr':0.1},
        {'id':'T11','op':'sample_count'},
        {'id':'O01','op':'accumulate','unused':True,'steps':8,'accumulate':8,'lr':0.1},
        {'id':'O02','op':'saved_results'},
    ]
    patch = [[[4000*b+400*t+80*h+8*w+22] for h in range(2) for w in range(3)] for b in range(2) for t in range(3)]
    pre = []
    for b in range(2):
        row = [[107,108,109,110]]
        for p, spatial in enumerate([0,0,10,20,20,30]):
            h,w = divmod(p,3)
            for t in range(3):
                value=4000*b+400*t+80*h+8*w+22
                row.append([value*(d+1)+spatial+([0,0,1000][t]) for d in range(4)])
        pre.append(row)
    tagged = json.loads(json.dumps(pre))
    tagged[1][0] = [108,109,110,111]
    def block(kind):
        out=[]
        for b in range(2):
            cls=Q(10 if b==0 else 100)
            values=[Q(v+100*b) for v in [1,2,3,4,5,6]]
            if kind=='divided':
                temporal=[sum(values[:3])/3]*3+[sum(values[3:])/3]*3
                xt=[a+c for a,c in zip(values,temporal)]
                spatial=[(cls+xt[t]+xt[t+3])/3 for t in range(3)]
                scalars=[cls+sum(spatial)/3]+[xt[p*3+t]+spatial[t] for p in range(2) for t in range(3)]
            else:
                mean=(cls+sum(values))/7
                scalars=[cls+mean]+[x+mean for x in values]
            out.append([[float(v),float(2*v)] for v in scalars])
        return out
    prob=[math.exp(a)/(math.exp(a)+math.exp(b)) for a,b in inputs[8]['logits']]
    expected={
        'T01':{'tokens':patch,'T':3,'W':3,'shape':[6,6,1]},
        'T02':{'preblock':pre,'output':[[107,108,109,110]]*2,'shape':[2,19,4]},
        'T03':{'preblock':tagged,'output':[[107,108,109,110],[108,109,110,111]],'shape':[2,19,4]},
        'T04':{'matched_types':['ModuleList','Block','Block','Block'],'temporal_weight_nonzero':[0,0,0],'temporal_bias_nonzero':[0,0,0],'spatial_weights_nonzero':[True,True,True]},
        'T05':{'output':block('divided'),'temporal_input_shape':[4,3,2],'spatial_input_shape':[6,3,2]},
        'T06':{'output':block('joint'),'spatial_input_shape':[2,7,2]},
        'T07':{'forward_position':[99,0,1,0,1,2,3],'loader_position':[99,0,0,1,2,2,3],'loader_time':[10,10,20]},
        'T08':{'views':[[0,255],[248,503],[496,751]],'grid':[0,36,72,109,145,182,218,255],'clamped':[0,0,3,6,7]},
        'T09':{'sums':[[2,0]],'labels':[1],'clip_count':[3],'sum_winner':0,'mean_probability_A':sum(prob)/3,'probability_winner':1},
        'T10':{'updates_at':[8],'weight':0.1,'remaining_grad':-1.8,'losses':[0.5]*8+[0.405]*2},
        'T11':{'tensor_count':3,'list_count':2,'actual_batch':2},
        'O01':{'exception':'TypeError','message_contains':'NoneType','updates_at':[]},
        'O02':{'saved_shapes':[[1],[1]],'saved_values':[[1],[1]],'predictions_shape':[1,2]},
    }
    for p,obj in zip(files,[{'scope':'Authored CPU finite contract; no model weights or semantic benchmark','cases':inputs,'actual_results':None}, {'atol':1e-10,'rtol':1e-10,'cases':expected,'actual_results':None}]):
        with p.open('xb') as f:f.write((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'frozen_cases':len(inputs),'standard_library_only':True,'actual_results':None}))


if __name__=='__main__':main()
