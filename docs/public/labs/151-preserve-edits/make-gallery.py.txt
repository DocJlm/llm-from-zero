"""Display actual diagnostic outputs and their references; no new model calls."""
from pathlib import Path
import argparse,json
from PIL import Image,ImageDraw
from runtime_data import Data
from spec import canonical,digest
def main(data,views,record,out):
    out.mkdir(parents=True,exist_ok=False);r=json.loads(record.read_bytes());assert r['passed'];folders={x['name']:Path(x['folder']) for x in r['runs']};d=Data(data,views);pub={x['id']:x for x in d.public('score')}
    pred={name:[json.loads(s) for s in (folders[name]/'predictions.jsonl').read_bytes().splitlines()] for name in ['text-full','clean-full','noisy-full','rollout','oracle']}
    sheet=Image.new('RGB',(5*132,4*154+28),'#dddddd');draw=ImageDraw.Draw(sheet);draw.text((8,6),'Actual diagnostic: 6 updates / 8 Euler steps; not complete learning',fill='black')
    for i,clean in enumerate(pred['clean-full']):
        rid=clean['id'];row=pub[rid];images=[Image.fromarray(d.source_array(row,'score'))];labels=['source '+row['command']['op']]
        for name in ['text-full','clean-full','noisy-full']:
            item=pred[name][i];assert item['id']==rid;path=folders[name]/item['image'];assert digest(path.read_bytes())==item['png_sha256']
            with Image.open(path) as im:images.append(im.copy())
            labels.append(name)
        images.append(Image.fromarray(d.target_array(row,'score')));labels.append('reference target')
        for j,(im,label) in enumerate(zip(images,labels)):
            x,y=j*132+2,i*154+30;draw.text((x,y),label,fill='black');sheet.paste(im.resize((128,128),Image.Resampling.NEAREST),(x,y+18))
    sheet.save(out/'single-comparison.png')
    chain=Image.new('RGB',(5*132,2*154+28),'#dddddd');draw=ImageDraw.Draw(chain);draw.text((8,6),'Paired second request: oracle intermediate vs actual first output',fill='black')
    for i in range(2):
        first,second=pred['rollout'][2*i:2*i+2];oracle=pred['oracle'][i];assert second['id']==oracle['id'];images=[Image.fromarray(d.source_array(pub[first['id']],'score'))]
        for name,item in [('rollout',first),('rollout',second),('oracle',oracle)]:
            with Image.open(folders[name]/item['image']) as im:images.append(im.copy())
        images.append(Image.fromarray(d.target_array(pub[second['id']],'score')))
        for j,(im,label) in enumerate(zip(images,['original','actual first','actual second','oracle-cond second','reference target'])):
            x,y=j*132+2,i*154+30;draw.text((x,y),label,fill='black');chain.paste(im.resize((128,128),Image.Resampling.NEAREST),(x,y+18))
    chain.save(out/'chain-comparison.png');(out/'read-audit.json').write_bytes(canonical(d.audit.events)+b'\n')
    info={'source_record_sha256':digest(record.read_bytes()),'single_requests':4,'chains':2,'new_neural_calls':0,'images':[{'path':n,'sha256':digest((out/n).read_bytes())} for n in ['single-comparison.png','chain-comparison.png']],'scope':'Only compositing existing actual outputs and original reference images. No output correction or generated success examples.'}
    (out/'manifest.json').write_bytes(canonical(info)+b'\n');print(json.dumps(info,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--generation-record',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.views,a.generation_record,a.out)
