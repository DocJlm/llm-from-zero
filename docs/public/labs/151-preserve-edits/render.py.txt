"""Original integer rasterizer; evaluation has a separate vectorized renderer."""
from copy import deepcopy
from PIL import Image
from spec import SIZE,CENTERS,COLORS,GLYPHS,LABEL_X,LABEL_Y
def edit(scene,command):
    out=deepcopy(scene);op=command['op']
    if op=='label':
        label=list(out['label']);label[command['slot']]=command['value'];out['label']=''.join(label)
    elif op=='delete':out['objects'][command['cell']]=None
    elif op=='add':out['objects'][command['cell']]={k:command[k] for k in ['shape','color']}
    else:out['objects'][command['cell']][op]=command[op]
    return out
def render(scene):
    image=Image.new('RGB',(SIZE,SIZE),'white');px=image.load()
    for i,obj in enumerate(scene['objects']):
        if obj is None:continue
        cx,cy=CENTERS[i];dx,dy=scene['offsets'][i];cx+=dx;cy+=dy
        for y in range(-6,7):
            for x in range(-6,7):
                inside=(x*x+y*y<=36) if obj['shape']==0 else (True if obj['shape']==1 else abs(x)<=(y+6)//2)
                if inside:px[cx+x,cy+y]=COLORS[obj['color']]
    for i,char in enumerate(scene['label']):
        for y,row in enumerate(GLYPHS[char]):
            for x,bit in enumerate(row):
                if bit=='1':px[LABEL_X[i]+x,LABEL_Y+y]=(0,0,0)
    return image
