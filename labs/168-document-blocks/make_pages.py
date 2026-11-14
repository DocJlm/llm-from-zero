"""Render the two original reservation notices and freeze their word/region annotations."""
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'pages'
REGIONS = {'header':(24,16,456,44), 'title':(24,55,456,99), 'day':(24,115,215,153),
           'time':(242,115,456,153), 'table':(24,173,456,279)}


def render(day, hall, close, page_index):
    image = Image.new('RGB', (480,320),'white')
    ink = ImageDraw.Draw(image)
    regular = ImageFont.load_default(size=18)
    values = {'header':'BLUE HALL', 'title':hall, 'day':day, 'time':close,
              'table':'OPEN HOURS | 09:00 | '+close}
    blocks = []
    for key,box in REGIONS.items():
        x,y,right,bottom = box
        ink.rectangle((x,y,right-1,bottom-1),outline='#172635',width=2)
        if key=='table':
            ink.line((x,y+50,right-1,y+50),fill='#172635',width=2)
            mid=(x+right)//2
            ink.line((mid,y+50,mid,bottom-1),fill='#172635',width=2)
            ink.text((x+12,y+10),'OPEN HOURS',font=regular,fill='black')
            ink.text((x+12,y+62),'09:00',font=regular,fill='black')
            ink.text((mid+12,y+62),close,font=regular,fill='black')
        else:
            ink.text((x+12,y+4),values[key],font=regular,fill='black')
        block = dict(key=key, page=page_index, type={'day':'text','time':'text'}.get(key,key),
                     text=values[key], box=list(box))
        if key=='table':
            block['cells']=[dict(row=0,col=0,colspan=2,text='OPEN HOURS'),
                            dict(row=1,col=0,colspan=1,text='09:00'),
                            dict(row=1,col=1,colspan=1,text=close)]
        blocks.append(block)
    path=DATA/f'page-{page_index}.png'
    image.save(path)
    return {'index':page_index,'image':path.name,'dimensions':list(image.size),
            'pixels_sha256':sha256(image.tobytes()).hexdigest(),'blocks':blocks}


if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    pages=[render('MON','BLUE HALL','18:00',0), render('TUE','GOLD HALL','20:00',1)]
    (DATA/'annotations.json').write_bytes((json.dumps(pages,indent=2)+'\n').encode())
