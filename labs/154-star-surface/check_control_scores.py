import argparse
from pathlib import Path
import json
import time
import numpy as np
from PIL import Image,ImageDraw
from star3d_assets.controls import OBJECT,geometry,build
from star3d_assets.assess import score
from star3d.render import to_srgb
from star3d.io import write_json

def main(output):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    output.mkdir(parents=True);write_json(output/'truth.json',OBJECT);mesh=geometry();results=[];tiles=[];started=time.perf_counter()
    for variant in ['oracle','copy_back','thin_slab','gray','baked_lighting']:
        print('exporting '+variant,flush=True)
        first=build(output/variant/'L0',variant,0,mesh);second=build(output/variant/'L1',variant,1,mesh)
        print('scoring '+variant+' from files',flush=True)
        result,previews=score(first,OBJECT,second);write_json(output/variant/'score.json',result)
        results.append({'variant':variant,'gates':result['gates'],'joint_success':result['joint_success'],'volume_iou':result['volume_iou'],
          'front_star_iou':result['front_star_iou'],'back_star_false_positive':result['back_star_false_positive'],'HDR_normalized_MAE':result['HDR_normalized_MAE']})
        for az in ['0','90','180']:
            hdr=previews[az]['prediction'];png=np.round(to_srgb(hdr/(1+hdr))*255).astype('uint8')
            tile=Image.new('RGB',(192,216),(22,26,32));tile.paste(Image.fromarray(png).resize((192,192),Image.Resampling.NEAREST));ImageDraw.Draw(tile).text((5,198),variant+' az'+az,fill='white');tiles.append(tile)
        print(json.dumps(results[-1]),flush=True)
    sheet=Image.new('RGB',(576,1080))
    for i,tile in enumerate(tiles):sheet.paste(tile,((i%3)*192,(i//3)*216))
    sheet.save(output/'control-renders.png')
    # Save observations before assertions so a failed positive control remains inspectable.
    write_json(output/'observations.json',{'results':results,'seconds':time.perf_counter()-started,'model_execution':0})
    assert results[0]['joint_success'],'Positive control failed: inspect the file/render/scorer chain'
    assert not any(x['joint_success'] for x in results[1:]),'A deliberately wrong asset passed'
    assert not results[1]['gates']['labels'] and not results[2]['gates']['geometry'] and not results[3]['gates']['material'] and not results[4]['gates']['lighting']
    write_json(output/'checks.json',{'passed':True,'oracle_passes':True,'four_negative_controls_rejected':True,
        'all_scores_from_reloaded_files':True,'input_light_pair_controls':'two separately exported analytic assets; not learned invariance',
        'thresholds_unchanged':True,'neural_execution':0,'results':results})
    print('All analytic positive/negative asset gates passed')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
