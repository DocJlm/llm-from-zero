"""Render our numeric transcription, not an edit/OCR of upstream imagery."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib
import json

D=Path(__file__).resolve().parent
I=json.loads((D/'check-inputs.json').read_bytes())
M=json.loads((D/'mechanisms-v2.json').read_bytes())
font_path=Path('C:/Windows/Fonts/arial.ttf')
font=lambda size:ImageFont.truetype(str(font_path),size)
grid=I['seed_p66_square_manual_grid']
squares=next(x['evidence']['squares_x_y_side'] for x in M['results'] if x['name']=='complete_square_boundaries')
paths=[]

def save(im,name):
    p=D/name
    assert not p.exists()
    im.save(p)
    paths.append({'path':name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})

im=Image.new('RGB',(1620,1040),'#faf9f4');d=ImageDraw.Draw(im)
d.text((36,22),'Figure28: manual equal-grid transcription and complete-boundary enumeration',font=font(27),fill='#172630')
d.text((36,65),'Computed here: 6 + 6 + 3 + 2 = 17. Paper response: 10 + 4 + 2 + 1 = 17.',font=font(23),fill='#8c322b')
def draw_grid(x0,y0,scale,highlight=None,labels=False):
    for x,lo,hi in grid['vertical_x_y0_y1']:
        d.line((x0+x*scale,y0+lo*scale,x0+x*scale,y0+hi*scale),fill='#3c5361',width=2)
    for y,lo,hi in grid['horizontal_y_x0_x1']:
        d.line((x0+lo*scale,y0+y*scale,x0+hi*scale,y0+y*scale),fill='#3c5361',width=2)
    if highlight:
        x,y,s=highlight
        d.rectangle((x0+x*scale,y0+y*scale,x0+(x+s)*scale,y0+(y+s)*scale),outline='#c65e27',width=5)
    if labels:
        for k in range(6):
            d.text((x0+k*scale-5,y0-28),str(k),font=font(18),fill='#172630')
            d.text((x0-28,y0+k*scale-8),str(k),font=font(18),fill='#172630')
draw_grid(65,155,67,labels=True)
d.text((36,535),'Coordinates: x right, y down.',font=font(21),fill='#172630')
d.text((36,572),'A square needs all four boundaries.',font=font(21),fill='#172630')
d.text((36,609),'Internal lines do not invalidate it.',font=font(21),fill='#172630')
d.text((36,673),'Two enumerators agree:',font=font(22),fill='#172630')
d.text((36,710),'unit-edge sets / full line intervals',font=font(20),fill='#172630')
d.text((36,774),'This is a manual transcription.',font=font(20),fill='#8c322b')
d.text((36,811),'It is not OCR or official ground truth.',font=font(20),fill='#8c322b')
for i,square in enumerate(squares):
    col,row=i%5,i//5
    x0,y0=485+col*220,158+row*215
    d.text((x0,y0-30),f'{i+1}: x={square[0]}, y={square[1]}, s={square[2]}',font=font(18),fill='#172630')
    draw_grid(x0,y0,29,square)
save(im,'square-boundaries.png')

im=Image.new('RGB',(1210,715),'#faf9f4');d=ImageDraw.Draw(im)
d.text((24,18),'BAGEL Figure15: two manually reconstructed attention masks',font=font(27),fill='#172630')
d.text((24,58),'Rows = queries; columns = keys; blue = allowed. Diagram check only, no upstream model run.',font=font(19),fill='#172630')
for ix,mode in enumerate(['a','b']):
    x0,y0=65+ix*590,155
    d.text((x0-15,108),'(a) clean previous image context' if mode=='a' else '(b) noisy previous groups',font=font(23),fill='#172630')
    spec=I[f'bagel_p31_mask_{mode}']
    for q,row in enumerate(spec['manual_rows']):
        for k,c in enumerate(row):
            box=(x0+k*34,y0+q*34,x0+(k+1)*34,y0+(q+1)*34)
            d.rectangle(box,fill='#bedae7' if c=='1' else 'white',outline='#b2b9be',width=1)
    for j in range(14):
        d.text((x0+j*34+7,y0-25),str(j),font=font(15),fill='#172630')
        d.text((x0-26,y0+j*34+8),str(j),font=font(15),fill='#172630')
    for _,start,stop in spec['groups_type_start_stop']:
        for cut in [start,stop]:
            d.line((x0+cut*34,y0,x0+cut*34,y0+476),fill='#172630',width=2)
            d.line((x0,y0+cut*34,x0+476,y0+cut*34),fill='#172630',width=2)
d.text((24,666),'Both 14 x 14 grids match manual cell transcription; production masks and packed samples remain to be read.',font=font(19),fill='#8c322b')
save(im,'attention-masks.png')
with (D/'diagram-render.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'images':paths,'scope':'Original numeric diagrams; not edited source images; visual inspection pending'},f,indent=2);f.write('\n')
print(json.dumps({'rendered':len(paths),'images':[x['path'] for x in paths]}))
