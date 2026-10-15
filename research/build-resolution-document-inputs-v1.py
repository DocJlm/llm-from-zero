"""Freeze authored pages, inverse-coordinate cases and table-association references."""
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/101-image-resolution';OUT=LAB/'document-inputs-v1'
def identity(path):
    b=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    assert not OUT.exists() and not (LAB/'check_document_mapping.py').exists();OUT.mkdir()
    glyphs=json.loads((LAB/'glyphs.json').read_text(encoding='utf-8'))['glyphs']
    glyphs.update(P=['11110','10001','10001','11110','10000','10000','10000'],
                  G=['01110','10001','10000','10111','10001','10001','01110'])
    pages=[];regions={}
    for page_id,values in [('P1',[['18','81'],['43','28']]),('P2',[['28','43'],['18','81']])]:
        im=Image.new('RGB',(800,1300),(247,245,237));draw=ImageDraw.Draw(im)
        def text(value,x,y,scale):
            assert x+(len(value)*6-1)*scale<=800 and y+7*scale<=1300
            for i,ch in enumerate(value):
                for row,line in enumerate(glyphs[ch]):
                    for col,on in enumerate(line):
                        if on=='1':
                            a=x+(i*6+col)*scale;b=y+row*scale
                            draw.rectangle((a,b,a+scale-1,b+scale-1),fill=(23,30,38))
        text('PAGE '+page_id[-1],80,90,8)
        for x in [80,240,480,720]:draw.line((x,320,x,840),fill=(50,79,93),width=3)
        for y in [320,440,640,840]:draw.line((80,y,720,y),fill=(50,79,93),width=3)
        for name,x in [('ID',110),('VALUE',285),('DETAIL',525)]:text(name,x,360,3)
        for row_index,row in enumerate(values):
            row_id='A'+str(row_index+1);y=480+row_index*200;text(row_id,110,y,5)
            for col,value in zip(['VALUE','DETAIL'],row):
                x=300 if col=='VALUE' else 540;text(value,x,y,5)
                region_id=f'{page_id}-{row_id}-{col}'
                regions[region_id]=dict(page_id=page_id,row_id=row_id,column_id=col,text=value,
                    text_bbox=[x,y,x+55,y+35],cell_bbox=[240 if col=='VALUE' else 480,440+row_index*200,
                        480 if col=='VALUE' else 720,640+row_index*200])
        path=OUT/(page_id+'.png');im.save(path,compress_level=9)
        pages.append(dict(page_id=page_id,image=identity(path),width=800,height=1300,
            canvas=[896,1344],grid=[2,3],tile_size=448,thumbnail_index=6))
    maps=[];expected={}
    for key,page,view,box,units,target,cover in [
        ('R01','P1',3,[112,224,336,336],448,['500','650','700','2275/3'],[500,650,700,759]),
        ('R02','P1',3,[250,500,750,750],1000,['500','650','700','2275/3'],[500,650,700,759]),
        ('R03','P1',6,[250,500,750,1000],1000,['200','650','600','1300'],[200,650,600,1300]),
        ('R04','P1',0,[0,0,448,448],448,['0','0','400','1300/3'],[0,0,400,434]),
        ('R05','P1',7,[0,0,448,448],448,'unknown_view',None),
        ('R06','P1',3,[112,224,449,336],448,'invalid_view_box',None),
        ('R07','P1',3,[336,224,112,336],448,'invalid_view_box',None),
        ('R08','P2',3,[112,224,336,336],448,['500','650','700','2275/3'],[500,650,700,759]),
    ]:
        maps.append(dict(id=key,page_id=page,view_index=view,box=box,units=units))
        expected[key]=dict(status='rejected',code=target) if isinstance(target,str) else dict(status='ok',page_id=page,source_box_fraction=target,pixel_cover=cover)
    claims=[]
    for key,region,word,assigned,ocr,association in [
        ('C01','P1-A2-DETAIL','28',['P1','A2','DETAIL'],True,True),
        ('C02','P1-A2-DETAIL','28',['P1','A2','VALUE'],True,False),
        ('C03','P1-A2-DETAIL','23',['P1','A2','DETAIL'],False,True),
        ('C04','P2-A2-DETAIL','81',['P1','A2','DETAIL'],True,False),
    ]:
        claims.append(dict(id=key,observed_region_id=region,transcription=word,
            assigned=dict(zip(['page_id','row_id','column_id'],assigned))))
        expected[key]=dict(status='ok',transcription_correct=ocr,association_correct=association,
                           accepted=ocr and association)
    save('spec.json',dict(pages=pages,regions=regions,mappings=maps,claims=claims,
        convention='Continuous image edge coordinates, half-open boxes; units1000 is an authored interface convention, not a claim about a vendor model.'))
    save('expectations.json',expected)
    save('origin.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),generator=identity(Path(__file__)),
        input_count=12,implementation_absent=True,scope='Original two-page table and manual coordinate/association references; no OCR model.',
        hand_check='tile3 offset448,448; x=(u+448)*25/28,y=(v+448)*325/336; thumbnail has no tile offset.'))
    save('freeze.json',dict(files=[identity(p) for p in sorted(OUT.iterdir()) if p.is_file()],
                           created_utc=datetime.now(timezone.utc).isoformat(),implementation_absent=True))
    print(json.dumps(dict(inputs=12,images=2,freeze=identity(OUT/'freeze.json')),ensure_ascii=False))
if __name__=='__main__':main()
