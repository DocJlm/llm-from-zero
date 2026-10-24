from pathlib import Path
import json,hashlib,warnings
from PIL import Image
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-primary-v1';out=C/'image-reading';out.mkdir(exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Read the official large JPEG header without full decode, then request JPEG
# decoder subsampling before allocating pixels. Originals stay unchanged.
Image.MAX_IMAGE_PIXELS=None
rows=[]
for name,p,factor in [('github-main',C/'git/assets/benchmark.jpg',8),('github-appendix',C/'git/assets/benchmark-appendix.jpg',2)]:
 with Image.open(p) as im:
  original=list(im.size);assert original[0]*original[1]<350_000_000;im.draft('RGB',(im.width//factor,im.height//factor));assert im.width*im.height<20_000_000;im.load();target=out/(name+'.png');im.save(target);rows.append({'source':p.relative_to(R).as_posix(),'source_sha256':sha(p),'original_size':original,'decoder_reduced_size':list(im.size),'preview':target.relative_to(R).as_posix(),'preview_sha256':sha(target),'scope':'Reading derivative, no source alteration or fabricated data'})
  if name=='github-appendix':
   for i,top in enumerate(range(0,im.height,1800)):
    tile=out/f'appendix-part-{i+1}.png';im.crop((0,top,im.width,min(top+1850,im.height))).save(tile);rows.append({'source_preview':target.relative_to(R).as_posix(),'crop':[0,top,im.width,min(top+1850,im.height)],'preview':tile.relative_to(R).as_posix(),'preview_sha256':sha(tile),'scope':'Overlapping source-reading crop'})
with Image.open(C/'official/images/08.png') as im:
 original=list(im.size);assert im.width*im.height<85_000_000;im.thumbnail((3036,1694));target=out/'official-main.png';im.save(target);rows.append({'source':'.references/hunyuan-hy4-primary-v1/official/images/08.png','original_size':original,'preview':target.relative_to(R).as_posix(),'preview_size':list(im.size),'preview_sha256':sha(target)})
assert sha(C/'official/images/36.jpg')==sha(C/'git/assets/benchmark-appendix.jpg')
(D/'image-reading-map.json').write_text(json.dumps({'images':rows,'official_appendix_identical_to_github':True,'initial_header_attempt':'Pillow default rejected329053824px JPEG; no full decode performed then','safe_followup':'Bound checked header; JPEG draft subsampling before pixel load, maximum decoded JPEG<20Mpx','reading_credit':'Not until actual view_image'},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'derived_files':len(rows),'official_appendix_same_bytes':True})
