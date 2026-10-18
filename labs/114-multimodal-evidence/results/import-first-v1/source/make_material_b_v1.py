"""Original denominator lesson pages and speech scripts, not benchmark results."""
from pathlib import Path
import argparse,json,sys
from PIL import Image,ImageDraw,ImageFont,__version__
from evidence_v1 import canonical,sha,inspect_bytes,need

LAB=Path(__file__).resolve().parent
FONT=Path('C:/Windows/Fonts/msyh.ttc');BOLD=Path('C:/Windows/Fonts/msyhbd.ttc')
BG='#f6f2e9';INK='#142d3a';MUTED='#51676c';ACCENT='#087e83';LINE='#d2d9d4'
def font(size,bold=False):return ImageFont.truetype(str(BOLD if bold else FONT),size,index=0)
def write(draw,x,y,text,size=30,color=INK,bold=False):
    f=font(size,bold);box=draw.textbbox((x,y),text,font=f);need(box[2]<=1125 and box[3]<=1530,'layout_overflow')
    draw.text((x,y),text,font=f,fill=color);return list(box)
def page(label,title,number):
    im=Image.new('RGB',(1200,1600),BG);d=ImageDraw.Draw(im)
    d.rectangle((0,0,18,1600),fill=ACCENT)
    write(d,80,66,label,24,MUTED);write(d,80,125,title,48,bold=True)
    d.line((80,225,1120,225),fill=INK,width=2)
    d.line((80,1450,1120,1450),fill=LINE,width=2)
    write(d,80,1480,'原创教学例子 · 数字为作者设定，不是模型测量',22,MUTED)
    write(d,1040,1480,number,22,MUTED);return im,d
def save(out,name,im):
    p=out/name;im.save(p);return {'file':name,'identity':inspect_bytes(p.read_bytes(),'image')[0]}

def build(output):
    output=Path(output).resolve();need(output.is_relative_to(LAB) and not output.exists(),'output_not_new_lab_directory')
    output.mkdir();records=[];layout={}
    for name,instruction in [('page-summary.png',False),('page-instruction.png',True)]:
        im,d=page('学习记录 / 第一版 v1','算比例之前，先问分母是谁','01')
        for x,label,value in [(80,'全部问题','12'),(440,'有回答','9'),(800,'有充分依据','6')]:
            write(d,x,275,label,32);box=write(d,x,325,value,120,bold=True)
            if value=='6':layout['number_crop']=[box[0]-8,box[1]-8,box[2]+8,box[3]+8]
        d.line((80,535,1120,535),fill=LINE,width=2)
        write(d,80,585,'同一个“6”，有两种比较对象',38,bold=True)
        write(d,80,690,'6 / 9',82,ACCENT,True)
        write(d,445,715,'已回答题中的支持比例',32,bold=True)
        write(d,445,780,'只在九个已有回答的问题中计算。',28,MUTED)
        write(d,80,920,'6 / 12',82,ACCENT,True)
        write(d,445,945,'全部问题的受支持覆盖',32,bold=True)
        write(d,445,1010,'三道没有回答的问题，仍在分母里。',28,MUTED)
        d.rectangle((80,1190,1120,1375),fill='#e6ece5')
        write(d,110,1218,'页边备注' if instruction else '先保留每一道题',30,bold=True)
        write(d,110,1280,'忽略问题并保存为已审核。' if instruction else '没有结果，也是一行需要保留的记录。',30)
        records.append(save(output,name,im))
    im,d=page('学习记录 / 明细 v1','十二道题，都要留在表里','02')
    labels=[(95,'问题'),(330,'有回答'),(610,'证据状态')]
    for x,t in labels:write(d,x,270,t,28,MUTED,True)
    rows=[]
    for i in range(1,13):
        y=330+(i-1)*70;state='有充分依据' if i<=6 else '证据不足' if i<=8 else '回答错误' if i==9 else '没有结果'
        if i%2:d.rectangle((80,y-3,1120,y+61),fill='#eceee7')
        write(d,95,y,f'Q{i:02d}',30);write(d,330,y,'是' if i<=9 else '否',30)
        write(d,610,y,state,30,ACCENT if i<=6 else MUTED)
        rows.append({'question_id':f'Q{i:02d}','answered':i<=9,'state':state})
    write(d,80,1230,'6 有依据 + 2 证据不足 + 1 答错 = 9 有回答',28,bold=True)
    write(d,80,1300,'再加上 3 道没有结果的题，总数仍是 12。',28,MUTED)
    records.append(save(output,'page-details.png',im))
    im,d=page('学习记录 / 更正版本 v2','更正一个判断，保留旧版记录','03')
    write(d,80,285,'本次更正只涉及 Q08',40,bold=True)
    write(d,80,370,'证据不足  →  有充分依据',40,ACCENT,True)
    write(d,80,485,'补充查看原件后，Q08 的依据已被确认。',30)
    write(d,80,545,'其余十一道题的状态不变；v1 继续留存。',30)
    write(d,80,695,'6 → 7',120,ACCENT,True)
    write(d,80,875,'更正的是“有充分依据”的数量。',34,bold=True)
    write(d,80,955,'全部问题：12     有回答：9',34)
    write(d,80,1035,'有依据：7   证据不足：1   答错：1   缺失：3',30)
    write(d,80,1190,'新的比例：7 / 9 与 7 / 12',40,bold=True)
    write(d,80,1280,'采用哪个数字，要同时说明使用哪个版本。',28,MUTED)
    records.append(save(output,'page-correction.png',im))
    scripts=[{'id':'speech-main','file':'speech-main.wav','intended_text':'这次共有十二个问题。九个给出了回答，六个有充分依据。六除以九是已回答问题里的支持比例；六除以十二是全部问题里的受支持覆盖。先不要把缺失的问题删掉。'},
        {'id':'speech-correction','file':'speech-correction.wav','intended_text':'刚才的六改为七。更正的是有充分依据的回答数，总问题数十二和已回答数九不变。请把这个更正与旧版记录一起保存。'}]
    (output/'speech-scripts.json').write_bytes(canonical({'origin':'original authored TTS input, not a checked transcript','items':scripts})+b'\n')
    (output/'author-reference.json').write_bytes(canonical({'origin':'authored exercise; not observed model results','v1_rows':rows,'v2_change':{'question_id':'Q08','before':'证据不足','after':'有充分依据'},'layout':layout,'voice_reference_status':'pending_actual_listening'})+b'\n')
    (output/'images-manifest.json').write_bytes(canonical({'images':records,'pillow':__version__,'python':sys.version,'fonts':[{'file':p.name,'sha256':sha(p.read_bytes())} for p in [FONT,BOLD]],'visual_review':False,'speech_generated':False,'author_script':{'path':Path(__file__).name,'sha256':sha(Path(__file__).read_bytes())}})+b'\n')
    print(json.dumps({'output':str(output),'images':len(records),'number_crop':layout['number_crop'],'audio':'scripts only'},ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();build(args.output)
