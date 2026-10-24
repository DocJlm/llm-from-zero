"""Original scalar examples and paper-table arithmetic; no model or torch imports."""
from pathlib import Path
from fractions import Fraction as F
import json,math
D=Path(__file__).resolve().parent;groups=[]
def record(name,observations,checks):
    assert all(checks),(name,checks)
    groups.append({'name':name,'checks':len(checks),'passed':True,'observations':observations})
def shape(frames,height,width,spatial,channels):
    assert (frames-1)%4==0 and height%spatial==width%spatial==0
    z=((frames-1)//4+1,height//spatial,width//spatial)
    return {'grid':z,'positions':math.prod(z),'scalars':math.prod(z)*channels,'two_byte_storage':math.prod(z)*channels*2}
old=shape(129,720,1280,8,16);new=shape(129,720,1280,16,32)
record('causal_first_frame_and_storage',{'old':old,'new':new,'RGB_uint8':129*720*1280*3},[old['grid']==(33,90,160),new['grid']==(33,45,80),old['scalars']==7603200,new['scalars']==3801600,old['two_byte_storage']==15206400,new['two_byte_storage']==7603200,old['positions']==4*new['positions'],old['scalars']==2*new['scalars']])
grid=[shape(f,32,32,16,32)['grid'][0] for f in [1,5,9,121,241]]
record('frame_endpoints',{'frames':[1,5,9,121,241],'latent_frames':grid,'121_frames_at_24fps':{'endpoint_span_seconds':120/24,'all_frames_displayed_seconds':121/24}},[grid==[1,2,3,31,61],F(129,4)!=33,F(120,24)==5,F(121,24)>5])
def shifted(t,s):return s*t/(1+(s-1)*t)
record('shift_endpoints_and_indexing',{'s7_midpoint':float(shifted(F(1,2),7)),'s17_midpoint':float(shifted(F(1,2),17)),'q_1_to_Q_50_first':float(1-F(1,50)),'q_0_to_Q_50_count':len(range(51))},[shifted(F(0),7)==0,shifted(F(1),7)==1,shifted(F(1,2),7)==F(7,8),shifted(F(1,2),17)==F(17,18),len([1-F(q,50) for q in range(1,51)])==50,1 not in [1-F(q,50) for q in range(1,51)],0 in [1-F(q,50) for q in range(1,51)]])
noise,data=3,1;v=data-noise;reverse_v=-v
record('time_coordinate_velocity',{'noise':noise,'data':data,'forward_velocity':v,'reverse_velocity':reverse_v,'wrong_reverse_result':noise+(0-1)*v},[noise+(1-0)*v==data,noise+(0-1)*reverse_v==data,noise+(0-1)*v==5])
sel={1,3,5};window={0,1,2}
record('SSTA_paper_AND_vs_OR_not_implementation',{'selective':sorted(sel),'window':sorted(window),'intersection':sorted(sel&window),'union':sorted(sel|window)},[sel&window=={1},sel|window=={0,1,2,3,5},len(sel&window)!=len(sel|window)])
t2v=[('Wan',34.90,17.78,40.70,6.62,17.12),('Kling',31.55,18.95,42.76,6.75,12.60),('Seed',31.67,20.65,38.61,9.06,11.02),('Veo',24.64,34.96,30.71,9.69,-10.32)]
i2v=[('Wan',45.60,32.95,18.60,2.85,12.65),('Kling',40.60,30.88,22.73,5.79,9.72),('Seed',30.62,36.39,26.61,6.38,-5.77),('Veo',37.44,41.05,18.44,3.07,-3.61)]
gsb=[];checks=[]
for task,rows in [('T2V',t2v),('I2V',i2v)]:
    for name,a,b,bad,good,net in rows:
        gsb.append({'task':task,'other':name,'net_pp':round(a-b,2),'decisive_fraction_percent':100*a/(a+b),'reported_category_sum':round(a+b+bad+good,2)})
        checks.extend([abs(a-b-net)<1e-8,abs(a+b+bad+good-100)<=0.011])
record('GSB_denominators',gsb,checks+[round(100*34.9/(34.9+17.78),2)==66.25])
record('speed_scopes',{'table7_per_step_ratio':5.5070/2.9475,'table8_50step_ratio':96.78/58.39,'50_to_8_step_count_ratio':50/8,'if_time_reduced_75_percent_ratio':1/.25},[round(5.5070/2.9475,2)==1.87,round(96.78/58.39,2)==1.66,50/8==6.25,1/.25==4,abs(1.9356*50-96.78)<1e-8,abs(1.1679*50-58.39)<.01])
ni=.000548*(5.8e7)**.5634;di=.324*(5.8e7)**.4325;nv=.0189*(7e7)**.3618;dv=.0108*(7e7)**.6289
record('scaling_fit_units',{'image_N_billion':ni,'image_D_billion':di,'video_N_billion':nv,'video_D_billion':dv,'image_C_flop':5.8e7*1e15,'video_C_flop':7e7*1e15},[12<ni<14,700<di<780,12<nv<14,880<dv<980,5.8e7*1e15==5.8e22])
record('head_rope_and_SR_config',{'old_head_width':3072//24,'new_head_width':2048//16,'rope_components':[16,56,56],'SR_in_channels':98,'two_32_channel_branches':64,'unexplained_difference':98-64},[3072%24==0,2048%16==0,3072//24==2048//16==128,16+56+56==128,98!=64])
out={'scope':'stdlib arithmetic only; no model inference, no performance measurements, no full experiment','groups':groups,'group_count':len(groups),'check_count':sum(g['checks'] for g in groups),'all_passed':True}
with (D/'teaching-arithmetic-v1.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({'groups':out['group_count'],'checks':out['check_count'],'passed':True})
