"""Original, public specification. No renderer or target lookup in this module."""
import hashlib,json
SIZE=64
CENTERS=((16,14),(48,14),(16,38),(48,38))
COLORS=((230,65,65),(45,170,95),(55,100,220))
COLOR_NAMES=('红色','绿色','蓝色')
SHAPE_NAMES=('圆形','方形','三角形')
CELL_NAMES=('左上','右上','左下','右下')
GLYPHS={
 'A':('01110','10001','10001','11111','10001','10001','10001'),
 'B':('11110','10001','10001','11110','10001','10001','11110'),
 'C':('01111','10000','10000','10000','10000','10000','01111'),
 'D':('11110','10001','10001','10001','10001','10001','11110'),
 '0':('01110','10001','10011','10101','11001','10001','01110'),
 '1':('00100','01100','00100','00100','00100','00100','01110'),
 '2':('01110','10001','00001','00010','00100','01000','11111'),
 '3':('11110','00001','00001','01110','00001','00001','11110'),
}
ALPHABET=tuple(GLYPHS)
LABEL_X=(26,34);LABEL_Y=54
VOCAB=('PAD','BOS','EOS','COLOR','SHAPE','DELETE','ADD','LABEL',
       'CELL0','CELL1','CELL2','CELL3','RED','GREEN','BLUE','CIRCLE','SQUARE','TRIANGLE',
       'CHAR0','CHAR1',*ALPHABET)
MAX_TEXT=8
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf8')
def digest(x):return hashlib.sha256(x).hexdigest()
def image_digest(pixels):return digest(b'RGB64x64\0'+pixels)
def rect(command):
    if command['op']=='label':return [LABEL_X[command['slot']],LABEL_Y,LABEL_X[command['slot']]+5,LABEL_Y+7]
    c=command['cell'];return [c%2*32,c//2*24,(c%2+1)*32,(c//2+1)*24]
def tokens(command):
    op=command['op']
    if op=='color':v=[1,3,8+command['cell'],12+command['color'],2]
    elif op=='shape':v=[1,4,8+command['cell'],15+command['shape'],2]
    elif op=='delete':v=[1,5,8+command['cell'],2]
    elif op=='add':v=[1,6,8+command['cell'],15+command['shape'],12+command['color'],2]
    elif op=='label':v=[1,7,18+command['slot'],20+ALPHABET.index(command['value']),2]
    else:raise ValueError(op)
    return v+[0]*(MAX_TEXT-len(v))
def text(command):
    op=command['op']
    if op=='label':return f"把标签第{command['slot']+1}个字符改成{command['value']}，其他保持。"
    cell=CELL_NAMES[command['cell']]
    if op=='color':return f"把{cell}格改成{COLOR_NAMES[command['color']]}，其他保持。"
    if op=='shape':return f"把{cell}格改成{SHAPE_NAMES[command['shape']]}，其他保持。"
    if op=='delete':return f'删掉{cell}格的对象，其他保持。'
    return f"在{cell}空格放入{COLOR_NAMES[command['color']]}{SHAPE_NAMES[command['shape']]}，其他保持。"
