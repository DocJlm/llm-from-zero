"""Original procedural paper boats. This renderer is never a predictor."""
from pathlib import Path
import io
import numpy as np
from PIL import Image
from protocol import SPEC,digest
def boat_mask(shape):
    mask=np.array([[c=='#' for c in row] for row in SPEC['boat_rows']],dtype=bool)
    if shape==1:mask=mask[:,::-1].copy()
    elif shape!=0:raise ValueError('bad shape')
    return mask
def background(kind,marker_color,marker_x):
    a=np.empty((32,32,3),dtype=np.uint8)
    for y in range(32):
        for x in range(32):
            sx=min(x,31-x)//4;sy=min(y,31-y)//4
            if kind==0:value=(248,248,248)
            elif kind==1:value=(248,248,248) if sy%2==0 else (232,232,232)
            elif kind==2:value=(242,246,250) if sx%2==0 else (220,228,236)
            elif kind==3:value=(240,240,240) if (sx+sy)%2==0 else (224,224,224)
            else:raise ValueError('bad background')
            a[y,x]=value
    a[0,marker_x-1:marker_x+2]=SPEC['marker_colors'][marker_color]
    return a
def centers(start,horizontal,vertical,turn_frame):
    x,y=start;result=[(x,y)]
    for f in range(1,13):
        if f<=turn_frame:x+=horizontal
        else:y+=vertical
        result.append((x,y))
    return result
def render(bg,center,color,shape):
    x,y=center;mask=boat_mask(shape);a=bg.copy()
    if x-3<0 or x+3>=32 or y-2<0 or y+2>=32:raise ValueError('boat outside canvas')
    view=a[y-2:y+3,x-3:x+4];view[mask]=SPEC['colors'][color]
    return a
def png_bytes(array):
    out=io.BytesIO();Image.fromarray(array).save(out,format='PNG',compress_level=9,optimize=False);return out.getvalue()
def save_content(root,folder,array):
    data=png_bytes(array);sha=digest(data);relative=f'{folder}/{sha}.png';p=Path(root)/relative
    if p.exists():
        if p.read_bytes()!=data:raise RuntimeError('content digest collision')
    else:p.write_bytes(data)
    return relative,sha
