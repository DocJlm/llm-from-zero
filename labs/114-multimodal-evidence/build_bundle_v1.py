"""Build original Lab114 media views from unchanged prior course materials."""
from pathlib import Path
import argparse,json,shutil,wave,sys
from PIL import Image,__version__ as pillow_version
from evidence_v1 import inspect_file,sha,need

LAB=Path(__file__).resolve().parent;ROOT=LAB.parents[1]
SOURCES=[
 ('page-01','image','labs/101-image-resolution/document-inputs-v1/P1.png','90acec4dd7491be06cf08c55740beb9351b9c49ac699f8a454675c288d6e5c33'),
 ('page-02','image','labs/101-image-resolution/document-inputs-v1/P2.png','5bb748475acd4920e39d75e5f5e4a08fff502fbb51917bb3e4307034fca19894'),
 ('audio-01','audio','labs/104-audio-inputs/materials/reference-v1/low_then_high.wav','d006e9b9dab3d40819222ad45bb9673731f6fc3474634af9b7916db30ebc6f0f'),
 ('audio-02','audio','labs/104-audio-inputs/materials/reference-v1/high_then_low.wav','0b855fdeb840c8d28cc13d8f10d3b8d43ba546faba7a058b22a9f0cf318ca75b')]

def new_output(output):
    path=Path(output).resolve();base=(LAB/'results').resolve()
    need(path.is_relative_to(base) and path!=base and not path.exists(),'output_not_new_lab_directory')
    path.mkdir(parents=True);return path

def build(output):
    need(pillow_version=='12.0.0','pillow_version')
    for _,_,name,digest in SOURCES:need(sha((ROOT/name).read_bytes())==digest,'adopted_source_changed')
    output=new_output(output);(output/'assets').mkdir();(output/'views').mkdir()
    assets=[];views=[]
    for aid,kind,name,digest in SOURCES:
        relative='assets/'+aid+Path(name).suffix
        shutil.copyfile(ROOT/name,output/relative)
        identity=inspect_file(output,relative,kind)
        asset={'asset_id':aid,'revision':1,'kind':kind,'path':relative,'identity':identity,'adopted_from':name}
        assets.append(asset)
        if kind=='image':
            with Image.open(output/relative) as source:
                for label,crop,size,pad in [
                    ('full',[0,0,source.width,source.height],[source.width,source.height],[0,0,0,0]),
                    ('context',[0,360,720,840],[360,240],[20,10,20,10]),
                    ('number',[300,480,355,515],[110,70],[0,0,0,0])]:
                    transform={'crop':crop,'resize':size,'pad':pad,'resample':'NEAREST'}
                    path=relative
                    if label!='full':
                        view=source.crop(crop).resize(size,Image.Resampling.NEAREST)
                        frame=Image.new('RGB',(size[0]+pad[0]+pad[2],size[1]+pad[1]+pad[3]),(255,255,255))
                        frame.paste(view,(pad[0],pad[1]));path='views/'+aid+'-'+label+'.png';frame.save(output/path)
                    views.append({'view_id':aid+'-'+label,'source_id':aid,'source_sha256':digest,'path':path,'identity':inspect_file(output,path,kind),'transform':transform})
        else:
            with wave.open(str(output/relative),'rb') as source:
                frames=source.getnframes();rate=source.getframerate();pcm=source.readframes(frames)
            for label,a,b in [('full',0,frames),('clip',8000,24000)]:
                path=relative
                if label!='full':
                    path='views/'+aid+'-clip.wav'
                    with wave.open(str(output/path),'wb') as out:
                        out.setparams((1,2,rate,b-a,'NONE','not compressed'));out.writeframes(pcm[2*a:2*b])
                views.append({'view_id':aid+'-'+label,'source_id':aid,'source_sha256':digest,'path':path,'identity':inspect_file(output,path,kind),'transform':{'start_frame':a,'end_frame':b,'resample':False}})
    catalog={'schema':'lab114.bundle.v1','assets':assets,'views':views,'scope':'original course materials; no model answers, OCR or ASR transcripts'}
    (output/'catalog.json').write_bytes(json.dumps(catalog,ensure_ascii=False,indent=2).encode('utf-8')+b'\n')
    provenance={'catalog_sha256':sha((output/'catalog.json').read_bytes()),'python':sys.version,'pillow':pillow_version,
                'sources':[{'path':p.relative_to(ROOT).as_posix(),'bytes':len(p.read_bytes()),'sha256':sha(p.read_bytes())} for p in [Path(__file__),LAB/'evidence_v1.py',LAB/'CONTRACT_V1.md']],
                'model_runs':0,'auditory_review':False,'visual_review':False}
    (output/'build.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return {'output':output.relative_to(ROOT).as_posix(),'assets':len(assets),'views':len(views),'catalog_sha256':provenance['catalog_sha256']}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    print(json.dumps(build(args.output),ensure_ascii=False))
