from PIL import Image
from glyphs import ROWS
from common import require
WIDTH,HEIGHT=160,48

def render(cells,style='A',control=None):
    require(len(cells)==6 and style in ['A','B'],'layout')
    im=Image.new('L',(WIDTH,HEIGHT),255);pix=im.load()
    for x in [8,56,104,152]:
        for y in range(8,41):pix[x,y]=128
    for y in [8,24,40]:
        for x in range(8,153):pix[x,y]=128
    gap=1 if style=='A' else 2
    for index,(label,quantity) in enumerate(cells):
        x0=8+(index%3)*48;y0=8+(index//3)*16
        if label is None:continue
        if label=='?':
            for y in range(y0+3,y0+12):
                for x in range(x0+2,x0+45):pix[x,y]=192
            continue
        require(len(label)==4 and len(quantity)==2,'text width')
        x=x0+3
        for i,ch in enumerate(label+quantity):
            for dy,row in enumerate(ROWS[ch]):
                for dx,bit in enumerate(row):
                    if bit=='1':pix[x+dx,y0+4+dy]=0
            x+=5+(3 if i==3 else gap)
    if control is not None:
        require(type(control) is int and 0<=control<16,'control id')
        # A single outside-grid marker at a distinct location, no text encoding.
        for y in [2,3]:
            for x in [4+control*9,5+control*9]:pix[x,y]=224
    return im

def glyph_atlas():
    im=Image.new('L',(360,240),255);pix=im.load()
    for n,(ch,rows) in enumerate(ROWS.items()):
        ox=(n%9)*40+10;oy=(n//9)*60+8
        for y,row in enumerate(rows):
            for x,b in enumerate(row):
                if b=='1':
                    for dy in range(5):
                        for dx in range(5):pix[ox+x*5+dx,oy+y*5+dy]=0
    return im
