"""Original page/region mapping and table-association checks; no OCR model."""
import argparse
from datetime import datetime,timezone
from fractions import Fraction as F
import hashlib,json,math
from pathlib import Path
import shutil
from PIL import Image
from pipeline import ContractError,internvl_geometry,internvl_views
LAB=Path(__file__).resolve().parent;REPO=LAB.parents[1];SOURCE=LAB/'document-inputs-v1'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path,root):
    b=path.read_bytes();return dict(path=path.relative_to(root).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def inverse(item,page):
    view=item['view_index'];units=item['units'];box=item['box'];tile=page['tile_size']
    if type(view) is not int or not 0<=view<=page['thumbnail_index']:raise ContractError('unknown_view')
    if units not in (448,1000) or len(box)!=4 or any(type(x) is not int for x in box) or not (0<=box[0]<box[2]<=units and 0<=box[1]<box[3]<=units):
        raise ContractError('invalid_view_box')
    is_thumbnail=view==page['thumbnail_index']
    dx=0 if is_thumbnail else view%page['grid'][0]*tile
    dy=0 if is_thumbnail else view//page['grid'][0]*tile
    width,height=(tile,tile) if is_thumbnail else page['canvas']
    coords=[(F(box[i]*tile,units)+(dx if i%2==0 else dy))*F(page['width'] if i%2==0 else page['height'],width if i%2==0 else height) for i in range(4)]
    return dict(status='ok',page_id=page['page_id'],source_box_fraction=[str(x) for x in coords],
        source_box_xyxy=[float(x) for x in coords],pixel_cover=[math.floor(coords[0]),math.floor(coords[1]),math.ceil(coords[2]),math.ceil(coords[3])],
        source_image_sha256=page['image']['sha256'],view_role='thumbnail' if is_thumbnail else 'local',canvas_offset=[dx,dy])
def association(claim,regions):
    region=regions[claim['observed_region_id']]
    ocr=claim['transcription']==region['text'];assigned=all(claim['assigned'][k]==region[k] for k in ['page_id','row_id','column_id'])
    return dict(status='ok',transcription_correct=ocr,association_correct=assigned,accepted=ocr and assigned,
        actual_region=region,declared_field=claim['assigned'])
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    output=(LAB/args.output).resolve()
    if not output.is_relative_to(LAB/'results') or output==LAB/'results' or output.exists():parser.error('Choose a new directory under results/.')
    for record in read(SOURCE/'freeze.json')['files']:assert identity(REPO/record['path'],REPO)==record
    output.mkdir(parents=True);shutil.copytree(SOURCE,output/'input-copy');shutil.copyfile(__file__,output/'source-copy.py')
    spec=read(SOURCE/'spec.json');pages={p['page_id']:p for p in spec['pages']};actual={}
    for item in spec['mappings']:
        try:actual[item['id']]=inverse(item,pages[item['page_id']])
        except ContractError as error:actual[item['id']]=dict(status='rejected',code=error.code)
    for claim in spec['claims']:actual[claim['id']]=association(claim,spec['regions'])
    expected=read(SOURCE/'expectations.json');checks=[]
    for key,value in actual.items():
        checks.append(dict(id=key,passed=all(value[k]==v for k,v in expected[key].items()),expected=expected[key],actual=value))
    for page in spec['pages']:
        with Image.open(REPO/page['image']['path']) as im:
            views=internvl_views(im,internvl_geometry(im.width,im.height))
        views[3].save(output/(page['page_id']+'-view3.png'))
        views[3].crop((112,224,336,336)).save(output/(page['page_id']+'-view3-region.png'))
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,
        scope='12 coordinate and authored transcription/assignment checks; not OCR inference. Coordinate inverse cannot recover lost pixels.',
        sources=[identity(LAB/'pipeline.py',REPO),identity(SOURCE/'freeze.json',REPO)])
    (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (output/'manifest.json').write_text(json.dumps(dict(files=[identity(p,output) for p in sorted(output.rglob('*')) if p.is_file()]),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],checks=len(checks),report=identity(output/'report.json',REPO)),ensure_ascii=False))
    return 0 if report['status']=='passed' else 1
if __name__=='__main__':raise SystemExit(main())
