"""Exterior union handling: sampled box faces, analytic patches and mesh clipping."""
import itertools
import numpy as np
from .spatial import TriangleIndex

def sample_boxes(boxes,n=16):
    points=[];weights=[]
    grid=(np.arange(n)+.5)/n
    for i,b in enumerate(boxes):
        lo=np.asarray(b['lo']);hi=np.asarray(b['hi']);size=hi-lo
        for axis in range(3):
            uv=[k for k in range(3) if k!=axis]
            for side in [0,1]:
                p=np.zeros((n*n,3));p[:,axis]=(lo if side==0 else hi)[axis]
                ab=np.array(list(itertools.product(grid,grid)));p[:,uv]=lo[uv]+ab*size[uv]
                probe=p.copy();probe[:,axis]+=(-1 if side==0 else 1)*1e-8
                keep=np.ones(len(p),dtype=bool)
                for j,other in enumerate(boxes):
                    if i!=j:
                        olo=np.asarray(other['lo']);ohi=np.asarray(other['hi'])
                        keep&=~((probe>olo+1e-10)&(probe<ohi-1e-10)).all(-1)
                        # Coincident outward faces belong to the earlier component once.
                        plane=(lo if side==0 else hi)[axis];otherplane=(olo if side==0 else ohi)[axis]
                        if j<i and abs(plane-otherplane)<1e-10:keep&=~((p>=olo-1e-10)&(p<=ohi+1e-10)).all(-1)
                points.extend(p[keep]);weights.extend([size[uv[0]]*size[uv[1]]/(n*n)]*int(keep.sum()))
    return np.asarray(points,dtype=float).reshape(-1,3),np.asarray(weights,dtype=float)
def analytic_patches(boxes):
    patches=[]
    for i,b in enumerate(boxes):
        lo=np.asarray(b['lo']);hi=np.asarray(b['hi'])
        for axis in range(3):
            uv=[k for k in range(3) if k!=axis]
            for side in [0,1]:
                plane=(lo if side==0 else hi)[axis];cuts=[[lo[k],hi[k]] for k in uv]
                for j,o in enumerate(boxes):
                    if i!=j:
                        for q,k in enumerate(uv):cuts[q].extend(float(x) for x in [o['lo'][k],o['hi'][k]] if lo[k]<x<hi[k])
                cuts=[sorted(set(x)) for x in cuts]
                for (a,b0),(c,d) in itertools.product(zip(cuts[0],cuts[0][1:]),zip(cuts[1],cuts[1][1:])):
                    probe=np.zeros(3);probe[axis]=plane+(-1 if side==0 else 1)*1e-8;probe[uv]=[(a+b0)/2,(c+d)/2]
                    centre=probe.copy();centre[axis]=plane
                    hidden=False
                    for j,o in enumerate(boxes):
                        if j==i:continue
                        olo=np.asarray(o['lo']);ohi=np.asarray(o['hi'])
                        hidden|=bool(np.all(probe>olo+1e-10) and np.all(probe<ohi-1e-10))
                        otherplane=(olo if side==0 else ohi)[axis]
                        hidden|=bool(j<i and abs(plane-otherplane)<1e-10 and np.all(centre>=olo-1e-10) and np.all(centre<=ohi+1e-10))
                    if not hidden:patches.append((axis,plane,uv,a,b0,c,d))
    return patches
def analytic_distance(points,patches):
    result=np.full(len(points),np.inf)
    for axis,plane,uv,a,b,c,d in patches:
        e=(points[:,axis]-plane)**2
        e+=np.maximum(np.maximum(a-points[:,uv[0]],points[:,uv[0]]-b),0)**2
        e+=np.maximum(np.maximum(c-points[:,uv[1]],points[:,uv[1]]-d),0)**2
        result=np.minimum(result,e)
    return np.sqrt(result)
def split_polygon(poly,axis,bound,sign):
    inside=[];outside=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        da=sign*(a[axis]-bound);db=sign*(b[axis]-bound)
        ia=da>=-1e-12;ib=db>=-1e-12
        (inside if ia else outside).append(a)
        if ia!=ib:
            p=a+(b-a)*(da/(da-db));inside.append(p);outside.append(p)
    return np.asarray(inside).reshape(-1,3),np.asarray(outside).reshape(-1,3)
def exterior_mesh_index(mesh,category):
    selected=[b for b in mesh['boxes'] if b['category'] in category];vertices=[];faces=[]
    for b in selected:
        for face in b['faces']:
            polygons=[mesh['vertices'][mesh['faces'][face]]]
            axis=int(abs(mesh['normals'][face]).argmax());sign=mesh['normals'][face,axis];plane=polygons[0][0,axis]
            for other in selected:
                if other['id']==b['id']:continue
                if plane<other['lo'][axis]-1e-10 or plane>other['hi'][axis]+1e-10:continue
                outward_coplanar=(sign<0 and abs(plane-other['lo'][axis])<1e-10) or (sign>0 and abs(plane-other['hi'][axis])<1e-10)
                if outward_coplanar and b['id']<other['id']:continue
                remaining=[]
                for poly in polygons:
                    inside=poly
                    for axis,bound,sign in [(k,other['lo'][k],1) for k in range(3)]+[(k,other['hi'][k],-1) for k in range(3)]:
                        if len(inside)<3:break
                        inside,outside=split_polygon(inside,axis,bound,sign)
                        if len(outside)>=3:remaining.append(outside)
                polygons=remaining
                if not polygons:break
            for poly in polygons:
                for j in range(1,len(poly)-1):
                    t=poly[[0,j,j+1]]
                    if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))>1e-11:
                        start=len(vertices);vertices.extend(t);faces.append([start,start+1,start+2])
    return TriangleIndex(np.asarray(vertices),np.asarray(faces,dtype=int)) if faces else None
def geometry_score(mesh,true_boxes,category=(1,2)):
    out_boxes=[b for b in mesh['boxes'] if b['category'] in category]
    truth=[b for b in true_boxes if b['label'] in category]
    # Truth patches are analytic rectangles; output nearest queries use clipped, loaded triangles.
    output_index=exterior_mesh_index(mesh,category)
    op,ow=sample_boxes(out_boxes);tp,tw=sample_boxes(truth)
    if not len(op) or output_index is None:return {'precision':0.,'completeness':0.,'F1':0.,'output_samples':len(op),'truth_samples':len(tp),'output_area':float(ow.sum()),'truth_area':float(tw.sum())}
    od=analytic_distance(op,analytic_patches(truth));td=output_index.nearest(tp)[0]
    precision=float(np.sum(ow*(od<=.05))/ow.sum());completeness=float(np.sum(tw*(td<=.05))/tw.sum())
    return {'precision':precision,'completeness':completeness,'F1':2*precision*completeness/(precision+completeness) if precision+completeness else 0.,
            'output_samples':len(op),'truth_samples':len(tp),'output_area':float(ow.sum()),'truth_area':float(tw.sum()),
            'output_mean_distance':float(np.sum(ow*od)/ow.sum()),'truth_mean_distance':float(np.sum(tw*td)/tw.sum()),
            'threshold_m':.05,'categories':list(category),'scope':'walls_separate' if category==(0,) else 'panel_and_shelf'}
