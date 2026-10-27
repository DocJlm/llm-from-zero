"""Original standard-library camera and point-set examples; no upstream source imports."""
import math

def vector(p):
    return isinstance(p, (tuple, list)) and len(p) == 3 and all(type(x) in (int,float) and math.isfinite(x) for x in p)

def rotate(p, degrees):
    if not vector(p) or not math.isfinite(degrees):
        raise ValueError('finite vector and angle required')
    a=math.radians(degrees);c=math.cos(a);s=math.sin(a)
    return [c*p[0]+s*p[2],p[1],-s*p[0]+c*p[2]]

def camera(u=2,v=1,fx=2,fy=2,cx=0,cy=0,depth=2,yaw=0,tx=0,ty=0,tz=0):
    if not all(type(x) in (int,float) and math.isfinite(x) for x in [u,v,fx,fy,cx,cy,depth,yaw,tx,ty,tz]) or min(fx,fy,depth)<=0:
        raise ValueError('invalid camera')
    ray=[(u-cx)/fx,(v-cy)/fy,1];local=[depth*x for x in ray];t=[tx,ty,tz]
    world=[x+y for x,y in zip(rotate(local,yaw),t)]
    inverse=rotate([x-y for x,y in zip(world,t)],-yaw)
    return {'ray':ray,'camera':local,'world':world,'range':math.sqrt(sum(x*x for x in local)),
            'roundtrip':[fx*inverse[0]/inverse[2]+cx,fy*inverse[1]/inverse[2]+cy]}

def metrics(truth,prediction,threshold):
    if not truth or not all(vector(p) for p in truth) or not math.isfinite(threshold) or threshold<=0:
        raise ValueError('invalid metric domain')
    valid=sum(vector(p) for p in prediction)
    if not prediction or valid!=len(prediction):
        return {'status':'failed','truthCount':len(truth),'predictionCount':len(prediction),'validCount':valid,
                'precision':None,'recall':None,'f1':None,'distance':None}
    distance=lambda p,q:math.sqrt(sum((x-y)**2 for x,y in zip(p,q)))
    a=[min(distance(p,q) for q in truth) for p in prediction]
    b=[min(distance(p,q) for q in prediction) for p in truth]
    precision=sum(x<threshold for x in a)/len(a);recall=sum(x<threshold for x in b)/len(b)
    return {'status':'ok','truthCount':len(truth),'predictionCount':len(prediction),'validCount':valid,
            'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0.,
            'distance':(sum(a)/len(a)+sum(b)/len(b))/2}

def scenario(scale=1.5,yaw=30,tx=2,observation='complete',noise=0,aligned=True,threshold=.25):
    if not all(type(x) in (int,float) and math.isfinite(x) for x in [scale,yaw,tx,noise]) or scale<=0 or noise<0 or type(aligned) is not bool or observation not in ['complete','missing','extra','invalid','empty']:
        raise ValueError('invalid scenario')
    truth=[[x,y,0] for y in [-1,0,1] for x in [-1,0,1]]
    local=[[p[0]+noise,p[1],p[2]] for p in truth]
    if observation=='missing':local=local[:6]
    if observation=='extra':local += [[3,3,0],[4,3,0],[3,4,0]]
    if observation=='invalid':local[-1]=None
    if observation=='empty':local=[]
    t=[tx,1,-.5];raw=[None if p is None else [scale*x+y for x,y in zip(rotate(p,yaw),t)] for p in local]
    pred=[None if p is None else rotate([(x-y)/scale for x,y in zip(p,t)],-yaw) for p in raw] if aligned else raw
    return {'truth':truth,'raw':raw,'predicted':pred,'metrics':metrics(truth,pred,threshold)}

def auc(rotation,translation,threshold=3):
    if type(threshold) is not int or threshold<=0 or not rotation or len(rotation)!=len(translation):
        raise ValueError('invalid AUC domain')
    if not all(type(x) in (int,float) and math.isfinite(x) and x>=0 for x in rotation+translation):
        return {'status':'failed','count':len(rotation),'binned':None,'continuous':None,'histogram':[]}
    errors=[max(r,t) for r,t in zip(rotation,translation)];histogram=[0]*threshold
    for e in errors:
        if e<=threshold:histogram[min(threshold-1,math.floor(e))]+=1
    # Independent weighted-bin form equals averaging the cumulative histogram.
    binned=sum(count*(threshold-i) for i,count in enumerate(histogram))/(len(errors)*threshold)
    return {'status':'ok','count':len(errors),'histogram':histogram,'binned':binned,
            'continuous':sum(max(0,1-e/threshold) for e in errors)/len(errors)}
