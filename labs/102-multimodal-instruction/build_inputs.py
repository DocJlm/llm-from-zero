"""Render authored specifications and serialize teaching records; no model or auditor."""
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw
import PIL

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
OUT = LAB / 'inputs-v1'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(path, value):
    assert not path.exists()
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    assert not OUT.exists(), 'Keep existing source material; use another explicit version.'
    assert not (LAB / 'audit.py').exists(), 'This first material batch precedes the auditor.'
    spec = read(LAB / 'author-spec.json')
    answers = read(LAB / 'author-answers.json')
    OUT.mkdir()
    (OUT / 'assets').mkdir()
    (OUT / 'previews').mkdir()
    glyph_source = ROOT / 'labs/101-image-resolution/glyphs.json'
    glyphs = copy.deepcopy(read(glyph_source)['glyphs'])
    glyphs.update({
        '5': ['11111','10000','10000','11110','00001','00001','11110'],
        '6': ['01110','10000','10000','11110','10001','10001','01110'],
        '7': ['11111','00001','00010','00100','01000','01000','01000'],
        '9': ['01110','10001','10001','01111','00001','00001','01110'],
        'P': ['11110','10001','10001','11110','10000','10000','10000'],
        'G': ['01110','10001','10000','10111','10001','10001','01110'],
        'O': ['01110','10001','10001','10001','10001','10001','01110'],
        'K': ['10001','10010','10100','11000','10100','10010','10001'],
    })
    save(OUT / 'glyphs.json', dict(width=5,height=7,glyphs=glyphs,source=identity(glyph_source),
                                  modifications='Authored5,6,7,9,P,G,O,K; no external font.'))
    images, assets, annotations, edges, sources = {}, [], {}, [], []
    layout = spec['layout']

    def text(draw, value, x, y, scale):
        for i, char in enumerate(value):
            for row, bits in enumerate(glyphs[char]):
                for col, bit in enumerate(bits):
                    if bit == '1':
                        a, b = x + (6*i+col)*scale, y + row*scale
                        draw.rectangle((a,b,a+scale-1,b+scale-1), fill=tuple(spec['canvas']['ink']))

    def page(group, page_number, rows):
        im = Image.new('RGB',(800,1300),tuple(spec['canvas']['background']))
        draw = ImageDraw.Draw(im)
        for value, key in [('BOOK '+group[1:],'book_label'),('PAGE '+str(page_number),'page_label')]:
            pos=layout[key];text(draw,value,pos['x'],pos['y'],pos['scale'])
        for x in layout['table_x_edges']:
            draw.line((x,320,x,840),fill=tuple(spec['canvas']['grid_color']),width=3)
        for y in layout['table_y_edges']:
            draw.line((80,y,720,y),fill=tuple(spec['canvas']['grid_color']),width=3)
        for col in layout['column_labels']:
            text(draw,col['text'],col['x'],360,3)
        fields=[]
        for r, row in enumerate(rows,1):
            y=layout['row_text_y'][r-1]
            text(draw,'A'+str(r),110,y,5)
            for column,value,x,left,right in [('VALUE',row[0],300,240,480),('DETAIL',row[1],540,480,720)]:
                text(draw,str(value),x,y,8)
                fields.append(dict(row=r,column=column,value=value,text_box=[x,y,x+88,y+56],
                                   cell_box=[left,440+200*(r-1),right,640+200*(r-1)]))
        return im,dict(page=page_number,fields=fields,review_status='pending_visual_review')

    def register(key, im, annotation, group, operation, parent=None, audit_only=False, compression=9, raw_copy=None):
        path=OUT/'assets'/f'{key}.png'
        if raw_copy is None: im.save(path,compress_level=compression)
        else: path.write_bytes(raw_copy)
        images[key]=im.copy()
        annotations[key]=copy.deepcopy(annotation)
        assets.append(dict(id=key,path=f'assets/{key}.png',group=group,source_id=f'SRC-{group}',
                           allowed_in_model=not audit_only,operation=operation,parent=parent,
                           identity=dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                         pixel_sha256=hashlib.sha256(im.tobytes()).hexdigest(),mode='RGB',width=im.width,height=im.height)))
        if parent: edges.append(dict(a=parent,b=key,kind=operation))

    for group in spec['groups']:
        gid=group['id']
        sources.append(dict(id=f'SRC-{gid}',group=gid,kind='authored_notebook',license=spec['license'],
                            author='llm-from-zero project',basis='author-spec.json',external_content=False))
        for number,rows in enumerate(group['pages'],1):
            im,annotation=page(gid,number,rows)
            register(f'{gid}-P{number}',im,annotation,gid,'original')
        edges.append(dict(a=f'{gid}-P1',b=f'{gid}-P2',kind='same_notebook'))
        rows=copy.deepcopy(group['pages'][0]);rows[0][0]=group['alternative_page1_value']
        im,annotation=page(gid,1,rows)
        register(f'{gid}-P1-B',im,annotation,gid,'counterfactual_witness',f'{gid}-P1',True)
        for parent,key,audit_only in [(f'{gid}-P1',f'{gid}-CROP',False),(f'{gid}-P1-B',f'{gid}-CROP-B',True)]:
            crop=images[parent].crop(tuple(layout['unknown_crop_box']))
            detail=group['pages'][0][0][1]
            ann=dict(page_visible=False,fields=[dict(row=1,column='DETAIL',value=detail,
                     text_box=[60,160,148,216],cell_box=[0,120,240,320])],missing_fields=['VALUE'],review_status='pending_visual_review')
            register(key,crop,ann,gid,'crop_detail_only',parent,audit_only)
        im=images[f'{gid}-P2'].copy()
        draw=ImageDraw.Draw(im);a,b,c,d=layout['highlight_box']
        draw.rectangle((a,b,c-1,d-1),outline=tuple(layout['highlight_color']),width=layout['highlight_width'])
        ann=copy.deepcopy(annotations[f'{gid}-P2']);ann['highlighted_field']=dict(row=2,column='DETAIL')
        register(f'{gid}-P2-REGION',im,ann,gid,'highlight',f'{gid}-P2')
    for extra in spec['additional_assets']:
        parent=extra['parent'];key=extra['id']
        raw=(OUT/'assets'/f'{parent}.png').read_bytes() if extra['operation']=='byte_copy' else None
        register(key,images[parent],annotations[parent],key[:3],extra['operation'],parent,
                 audit_only=key=='G03-P1-A',compression=extra.get('compress_level',9),raw_copy=raw)
    # Each preview is an author-review aid, not a new dataset image or OCR output.
    for group in spec['groups']:
        gid=group['id'];preview=Image.new('RGB',(1600,1000),'white')
        for index,key in enumerate([f'{gid}-P1',f'{gid}-P2',f'{gid}-P1-B',f'{gid}-P2-REGION']):
            preview.paste(images[key].resize((400,650),resample=Image.Resampling.NEAREST),(400*index,0))
        preview.paste(images[f'{gid}-CROP'],(30,680))
        preview.paste(images[f'{gid}-CROP-B'],(320,680))
        preview.save(OUT/'previews'/f'{gid}.png',compress_level=9)
    records=[]

    def user(keys, question):
        return dict(role='user',content=[dict(type='image',asset_id=k) for k in keys]+[dict(type='text',text=question)])

    def assistant(answer): return dict(role='assistant',content=answer)

    def claim(occurrence,row,column,value): return dict(occurrence=occurrence,row=row,column=column,value=value)

    def record(gid, rid, task, turns, evidence):
        messages=[dict(role='system',content=answers['system'])]+turns
        order=[item['asset_id'] for message in turns if message['role']=='user' for item in message['content'] if item['type']=='image']
        records.append(dict(id=f'{gid}-{rid}',group=gid,source_id=f'SRC-{gid}',task=task,messages=messages,
                            image_order=order,evidence=evidence,review_status='pending_author_review'))

    for group in spec['groups']:
        gid=group['id'];p1,p2=f'{gid}-P1',f'{gid}-P2';given=answers['groups'][gid]
        first,second=group['pages']
        for rid,column,value in [('R1','VALUE',first[0][0]),('R2','DETAIL',first[0][1])]:
            record(gid,rid,'field_read',[user([p1],answers['questions'][rid]),assistant(given[rid])],
                   [dict(assistant_message=2,kind='field',claims=[claim(0,1,column,value)])])
        turns=[user([p1],answers['questions']['R3_first']),assistant(given['R3'][0]),
               user([p2],answers['questions']['R3_second']),assistant(given['R3'][1])]
        ev=[dict(assistant_message=2,kind='field',claims=[claim(0,1,'VALUE',first[0][0])]),
            dict(assistant_message=4,kind='comparison',claims=[claim(0,1,'VALUE',first[0][0]),claim(1,1,'VALUE',second[0][0])])]
        if group['repeat_page1_in_history']:
            turns.extend([user([p1],answers['questions']['R3_repeat']),assistant(given['R3'][2])])
            ev.append(dict(assistant_message=6,kind='field',claims=[claim(2,1,'DETAIL',first[0][1])]))
        record(gid,'R3','history_compare',turns,ev)
        ordered=[f'{gid}-P{n}' for n in group['same_turn_order']]
        record(gid,'R4','ordered_images',[user(ordered,answers['questions']['R4']),assistant(given['R4'])],
               [dict(assistant_message=2,kind='ordered_fields',claims=[claim(i,1,'VALUE',group['pages'][n-1][0][0]) for i,n in enumerate(group['same_turn_order'])])])
        witness_first='G03-P1-A' if gid=='G03' else p1
        record(gid,'R5','insufficient_evidence',[user([f'{gid}-CROP'],answers['questions']['R5']),assistant(given['R5'])],
               [dict(assistant_message=2,kind='unknown',observed_occurrence=0,missing_column='VALUE',row=1,
                     witness_assets=[witness_first,f'{gid}-P1-B'],witness_crops=[f'{gid}-CROP',f'{gid}-CROP-B'])])
        record(gid,'R6','region_association',[user([f'{gid}-P2-REGION'],answers['questions']['R6']),assistant(given['R6'])],
               [dict(assistant_message=2,kind='region',page=2,claims=[claim(0,2,'DETAIL',second[1][1])])])
    for text_source in spec['text_sources']:
        tid=text_source['id']
        sources.append(dict(id=f'SRC-{tid}',group=tid,kind='authored_text',license=spec['license'],
                            author='llm-from-zero project',basis='author-spec.json',external_content=False))
        record(tid,'R1','text_format',[user([],text_source['question']),assistant(text_source['answer'])],
               [dict(assistant_message=2,kind='text',value=text_source['value'],visible_in_question=True)])
    preferences=copy.deepcopy(read(ROOT/'research/reading/multimodal-instruction-preference-candidates-v1.json')['pairs'])
    for pair in preferences:
        pair['condition']=[dict(role='system',content=answers['system']),user(pair['image_occurrences'],pair['question'])]
        pair['review_status']='pending_asset_review'
        pair['source_id']='SRC-'+pair['group']
    nodes=[dict(id=a['id'],group=a['group'],kind='image') for a in assets]
    nodes += [dict(id='text:'+t['id'],group=t['id'],kind='text_source') for t in spec['text_sources']]
    splits={g['id']:g['split'] for g in spec['groups']+spec['text_sources']}
    save(OUT/'assets.json',assets)
    save(OUT/'annotations.json',annotations)
    save(OUT/'sources.json',sources)
    save(OUT/'relations.json',dict(nodes=nodes,edges=edges))
    save(OUT/'splits.json',splits)
    for name,rows in [('records.jsonl',records),('preferences.jsonl',preferences)]:
        (OUT/name).write_text(''.join(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n' for row in rows),encoding='utf-8')
    save(OUT/'origin.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),status='generated_not_visually_reviewed_not_frozen',
         builder=identity(Path(__file__).resolve()),authored_inputs=[identity(LAB/n) for n in ['author-spec.json','author-answers.json','author-reference.json']],
         preference_candidate=identity(ROOT/'research/reading/multimodal-instruction-preference-candidates-v1.json'),
         environment=dict(pillow=PIL.__version__),model_executed=False,auditor_absent=True))
    print(json.dumps(dict(output=OUT.relative_to(ROOT).as_posix(),assets=len(assets),records=len(records),preferences=len(preferences),
                         status='generated_not_reviewed_not_frozen')))


if __name__=='__main__':main()
