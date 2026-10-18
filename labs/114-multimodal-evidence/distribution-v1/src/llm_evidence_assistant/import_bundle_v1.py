"""Import operator-selected media bytes into a new bounded evidence bundle."""
from pathlib import Path
import argparse,copy,io,json,re,sys,wave
from PIL import Image,__version__ as pillow_version
from .evidence_v1 import need,exact_keys,canonical,sha,inspect_bytes,bounded_bytes,ints,EvidenceError
from .packet_v4 import strict_json,identifier,text_size

def make_bundle(assets,views):
    need(type(assets) is list and 1<=len(assets)<=16,'import_asset_count')
    need(type(views) is list and 1<=len(views)<=64,'import_view_count')
    names=set();records={};files={};total=0
    for item in assets:
        exact_keys(item,{'asset_id','kind','raw','expected_sha256','provenance'})
        aid=item['asset_id'];identifier(aid);need(aid not in names,'duplicate_asset');names.add(aid)
        kind=item['kind'];need(kind in ('image','audio'),'unknown_kind');raw=item['raw']
        need(type(raw) is bytes and len(raw)<=20*1024*1024,'import_file_too_large');total+=len(raw);need(total<=64*1024*1024,'import_total_too_large')
        need(sha(raw)==item['expected_sha256'],'import_source_digest');text_size(item['provenance'],2048,'invalid_provenance')
        identity,_=inspect_bytes(raw,kind);name='assets/'+aid+('.png' if kind=='image' else '.wav');files[name]=raw
        records[aid]={'asset_id':aid,'revision':1,'kind':kind,'path':name,'identity':identity,'adopted_from':'operator-selected bytes','provenance':item['provenance']}
    result_views=[];seen=set()
    for item in views:
        exact_keys(item,{'view_id','source_id','selector'});vid=item['view_id'];identifier(vid)
        need(vid not in seen,'duplicate_view');seen.add(vid);need(type(item['source_id']) is str and item['source_id'] in records,'unknown_source')
        source=records[item['source_id']];raw=files[source['path']];meta=source['identity']['decoded'];selector=item['selector'];path=source['path']
        if selector=={'kind':'full'}:
            selector={'kind':'image','units':'pixel','box':[0,0,meta['width'],meta['height']]} if source['kind']=='image' else {'kind':'audio','units':'sample_frame','interval':[0,meta['frames']]}
        if source['kind']=='image':
            exact_keys(selector,{'kind','units','box'});box=selector['box']
            need(selector['kind']=='image' and selector['units']=='pixel' and ints(box,4),'invalid_image_crop')
            l,t,r,b=box;need(0<=l<r<=meta['width'] and 0<=t<b<=meta['height'],'invalid_image_crop')
            transform={'crop':box,'resize':[r-l,b-t],'pad':[0,0,0,0],'resample':'NEAREST'}
            if box!=[0,0,meta['width'],meta['height']]:
                with Image.open(io.BytesIO(raw)) as im:
                    out=io.BytesIO();im.crop(box).save(out,format='PNG');raw=out.getvalue()
                path='views/'+vid+'.png';files[path]=raw
        else:
            exact_keys(selector,{'kind','units','interval'});interval=selector['interval']
            need(selector['kind']=='audio' and selector['units']=='sample_frame' and ints(interval,2),'invalid_audio_crop')
            a,b=interval;need(0<=a<b<=meta['frames'],'invalid_audio_crop')
            transform={'start_frame':a,'end_frame':b,'resample':False}
            if interval!=[0,meta['frames']]:
                _,pcm=inspect_bytes(raw,'audio');out=io.BytesIO()
                with wave.open(out,'wb') as writer:
                    writer.setparams((1,2,meta['rate_hz'],b-a,'NONE','not compressed'));writer.writeframes(pcm[2*a:2*b])
                raw=out.getvalue();path='views/'+vid+'.wav';files[path]=raw
        identity,_=inspect_bytes(raw,source['kind'])
        result_views.append({'view_id':vid,'source_id':source['asset_id'],'source_sha256':source['identity']['sha256'],'path':path,'identity':identity,'transform':transform})
    need(sum(map(len,files.values()))<=64*1024*1024,'bundle_too_large')
    return {'schema':'lab114.bundle.v1','assets':list(records.values()),'views':result_views,'scope':'operator supplied materials; provenance is an operator statement, not a model verdict'},files

def write_bundle(output,catalog,files):
    output=Path(output).resolve();need(not output.exists(),'output_exists')
    need(type(files) is dict and all(type(name) is str and re.fullmatch(r'(assets|views)/[A-Za-z][A-Za-z0-9_-]{0,31}\.(png|wav)',name) for name in files),'invalid_output_path')
    # All decoding, source identities and transforms finished before creating a directory.
    output.mkdir(parents=True,exist_ok=False)
    for name,raw in files.items():
        path=output/name;path.parent.mkdir(exist_ok=True);path.write_bytes(raw)
    data=canonical(catalog)+b'\n';(output/'catalog.json').write_bytes(data)
    receipt={'catalog_sha256':sha(data),'assets':len(catalog['assets']),'views':len(catalog['views']),'source_bytes_preserved':True,'adopted_to_workspace':False,
             'python':sys.version,'pillow':pillow_version,'importer_sha256':sha(Path(__file__).read_bytes())}
    (output/'build.json').write_bytes(canonical(receipt)+b'\n');return receipt

def import_request(request,base,output):
    exact_keys(request,{'schema','assets','views'});need(request['schema']=='lab114.import.v1','invalid_import_schema')
    need(type(request['assets']) is list and 1<=len(request['assets'])<=16,'import_asset_count');assets=[]
    for item in request['assets']:
        exact_keys(item,{'asset_id','kind','path','expected_sha256','provenance'})
        path=item['path'];need(type(path) is str and path and '\x00' not in path and not re.match(r'^[A-Za-z]+://',path),'invalid_import_path')
        file=Path(path);file=file if file.is_absolute() else Path(base)/file
        assets.append({k:v for k,v in item.items() if k!='path'}|{'raw':bounded_bytes(file)})
    return write_bundle(output,*make_bundle(assets,request['views']))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--request',required=True);p.add_argument('--output',required=True);args=p.parse_args()
    try:
        source=Path(args.request).resolve();request=strict_json(bounded_bytes(source),1024*1024)
        result=import_request(request,source.parent,args.output);print(json.dumps({'status':'ok','result':result},ensure_ascii=False));return 0
    except (EvidenceError,OSError) as exc:
        print(json.dumps({'status':'error','code':getattr(exc,'code','file_io')},ensure_ascii=False));return 2

if __name__=='__main__':raise SystemExit(main())
