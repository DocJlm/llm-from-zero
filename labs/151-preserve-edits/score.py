"""Independent fixed-domain pixel scoring; no renderer or model imported."""
import numpy as np
from functools import lru_cache
from spec import CENTERS,COLORS,GLYPHS,LABEL_X,LABEL_Y
import oracle
# A single empty template avoids fake ties between nonexistent empty positions.
_object_templates=None
def templates():
    global _object_templates
    if _object_templates is not None:return _object_templates
    yy,xx=np.indices((24,32));images=[np.ones((24,32,3),np.float32)];labels=[None]
    for shape in range(3):
        for color in range(3):
            for dx in range(-2,3):
                for dy in range(-2,3):
                    x=xx-16-dx;y=yy-14-dy
                    if shape==0:mask=x*x+y*y<=36
                    elif shape==1:mask=(abs(x)<=6)&(abs(y)<=6)
                    else:mask=(y>=-6)&(y<=6)&(2*abs(x)<=y+6)
                    a=np.ones((24,32,3),np.float32);a[mask]=np.array(COLORS[color],np.float32)/255
                    images.append(a);labels.append((shape,color,dx,dy))
    _object_templates=(np.stack(images),labels);return _object_templates
@lru_cache(maxsize=2048)
def object_value(raw):
    image=np.frombuffer(raw,np.uint8).reshape(24,32,3).astype(np.float32)/255;bank,labels=templates()
    errors=((bank-image)**2).mean((1,2,3));best=float(errors.min());ix=np.flatnonzero(np.isclose(errors,best,rtol=0,atol=1e-8))
    if len(ix)!=1 or best>0.02:return ('reject',best)
    return (labels[int(ix[0])],best)
@lru_cache(maxsize=256)
def glyph_value(raw):
    image=np.frombuffer(raw,np.uint8).reshape(7,5,3).astype(np.float32)/255;scores=[]
    for char,rows in GLYPHS.items():
        mask=np.array([[int(x) for x in row] for row in rows],dtype=np.float32)
        target=np.repeat((1-mask)[:,:,None],3,2);scores.append((float(((target-image)**2).mean()),char))
    scores.sort();best=scores[0][0]
    if best>0.02 or abs(scores[1][0]-best)<=1e-8:return ('reject',best)
    return (scores[0][1],best)
def matches(value,obj,offset):
    if obj is None:return value is None
    return isinstance(value,tuple) and value[:2]==(obj['shape'],obj['color']) and abs(value[2]-offset[0])<=1 and abs(value[3]-offset[1])<=1
def score_pixels(pred,source,target_scene,command,raw_finite=True):
    invalid={'valid':False,'edited_correct':False,'objects_correct':False,'label_correct':False,'keep_pass':False,'strict_success':False,'total_MAE':None,'edit_MAE':None,'keep_MAE':None,'extra_ink_fraction':None}
    if not raw_finite or not isinstance(pred,np.ndarray) or pred.dtype!=np.uint8 or pred.shape!=(64,64,3):return invalid
    if source.dtype!=np.uint8 or source.shape!=(64,64,3):raise ValueError('source image')
    target=oracle.pixels(target_scene);mask=oracle.allowed(command)
    p=pred.astype(np.float32)/255;s=source.astype(np.float32)/255;y=target.astype(np.float32)/255
    values=[];errors=[]
    for i in range(4):
        r,c=divmod(i,2);v,e=object_value(pred[r*24:r*24+24,c*32:c*32+32].tobytes());values.append(v);errors.append(e)
    letters=[glyph_value(pred[LABEL_Y:LABEL_Y+7,x:x+5].tobytes())[0] for x in LABEL_X]
    correct=[matches(v,obj,off) for v,obj,off in zip(values,target_scene['objects'],target_scene['offsets'])]
    label=letters==list(target_scene['label'])
    edited=(letters[command['slot']]==target_scene['label'][command['slot']]) if command['op']=='label' else correct[command['cell']]
    support=np.zeros((64,64),bool)
    for cx,cy in CENTERS:support[cy-8:cy+9,cx-8:cx+9]=True
    for x in LABEL_X:support[LABEL_Y:LABEL_Y+7,x:x+5]=True
    extra=float(np.any(pred<250,axis=-1)[~support].mean())
    total=float(abs(p-y).mean());edit=float(abs(p-y)[mask].mean());keep=float(abs(p-s)[~mask].mean())
    return {'valid':True,'edited_correct':bool(edited),'objects_correct':all(correct),'label_correct':label,'keep_pass':keep<=0.02,'strict_success':bool(edited and all(correct) and label and keep<=0.02 and total<=0.02 and extra<=0.005),'total_MAE':total,'edit_MAE':edit,'keep_MAE':keep,'extra_ink_fraction':extra,'decoded_objects':values,'decoded_label':letters,'object_match_MSE':errors}
