"""Independent operation/geometry implementation; never imports render.py."""
import numpy as np
from spec import SIZE,CENTERS,COLORS,GLYPHS,LABEL_X,LABEL_Y
def apply(scene,command):
    obj=[None if x is None else dict(x) for x in scene['objects']];label=list(scene['label']);op=command['op']
    if op=='label':label[command['slot']]=command['value']
    elif op=='delete':obj[command['cell']]=None
    elif op=='add':obj[command['cell']]={'shape':command['shape'],'color':command['color']}
    elif op in ['color','shape']:
        cell=command['cell'];assert obj[cell] is not None;obj[cell]={**obj[cell],op:command[op]}
    else:raise ValueError(op)
    return {'objects':obj,'offsets':[list(x) for x in scene['offsets']],'label':''.join(label)}
def pixels(scene):
    a=np.full((SIZE,SIZE,3),255,np.uint8);yy,xx=np.indices((SIZE,SIZE))
    for i,obj in enumerate(scene['objects']):
        if obj is None:continue
        x=xx-CENTERS[i][0]-scene['offsets'][i][0];y=yy-CENTERS[i][1]-scene['offsets'][i][1]
        if obj['shape']==0:mask=x*x+y*y<=36
        elif obj['shape']==1:mask=(np.abs(x)<=6)&(np.abs(y)<=6)
        else:mask=(y>=-6)&(y<=6)&(2*np.abs(x)<=y+6)
        a[mask]=COLORS[obj['color']]
    for i,c in enumerate(scene['label']):
        bitmap=np.array([[int(v) for v in row] for row in GLYPHS[c]],dtype=bool)
        region=a[LABEL_Y:LABEL_Y+7,LABEL_X[i]:LABEL_X[i]+5];region[bitmap]=0
    return a
def allowed(command):
    mask=np.zeros((SIZE,SIZE),bool)
    if command['op']=='label':mask[LABEL_Y:LABEL_Y+7,LABEL_X[command['slot']]:LABEL_X[command['slot']]+5]=True
    else:
        r,c=divmod(command['cell'],2);mask[r*24:r*24+24,c*32:c*32+32]=True
    return mask
