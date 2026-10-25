from pathlib import Path
import json,sys
import numpy as np
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/155-doorway-world'
wheel=R/'.references/doorway-world-assets-v1/plyfile-1.1.5-py3-none-any.whl'
sys.path.insert(0,str(wheel));sys.path.insert(0,str(L))
import plyfile
from doorway_assets.reader import read_ply
assert str(wheel) in str(plyfile.__file__)
paths=list((L/'results/asset-controls-v1/assets').glob('*/mesh.ply'))
paths += [L/'results/asset-mechanics-v2'/x for x in ['asset-0/mesh.ply','asset-1/mesh.ply','cube.ply','overlap.ply','black.ply']]
rows=[]
for p in paths:
    independent=plyfile.PlyData.read(str(p));own=read_ply(p)
    xyz=np.stack([independent['vertex'][k] for k in ['x','y','z']],axis=-1)
    linear=np.stack([independent['vertex'][k] for k in ['linear_red','linear_green','linear_blue']],axis=-1)
    faces=np.array(list(independent['face']['vertex_indices']),dtype=np.int64).reshape(-1,3)
    assert np.array_equal(xyz,own['vertices']) and np.array_equal(linear,own['linear_rgb']) and np.array_equal(faces,own['faces'])
    assert np.array_equal(independent['face']['component'],own['component']) and np.array_equal(independent['face']['category'],own['category'])
    rows.append({'file':p.relative_to(R).as_posix(),'vertices':len(xyz),'faces':len(faces),'all_properties_identical':True})
result={'passed':True,'reader':'plyfile1.1.5 from hash-locked temporary wheel','files_checked':len(rows),'rows':rows,
        'scope':'independent PLY serialization parsing, not a geometry-quality certificate','new_neural_calls':0,'dependency_installs':0}
(D/'ply-interop.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in result.items() if k!='rows'}))
