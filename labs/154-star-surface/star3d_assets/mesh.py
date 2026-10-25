import numpy as np

TETS=((0,1,3,7),(0,3,2,7),(0,2,6,7),(0,6,4,7),(0,4,5,7),(0,5,1,7))
CORNERS=np.array([[0,0,0],[0,0,1],[0,1,0],[0,1,1],[1,0,0],[1,0,1],[1,1,0],[1,1,1]])
EDGES=((0,1),(0,2),(0,3),(1,2),(1,3),(2,3))

def sample_grid(values,points):
    n=values.shape[0];q=np.clip((np.asarray(points)+1)*(n-1)/2,0,n-1)
    lo=np.minimum(np.floor(q).astype(int),n-2);fraction=q-lo
    result=np.zeros(points.shape[:-1]+values.shape[3:],dtype=np.float64)
    for delta in CORNERS:
        ijk=lo+delta;weight=np.prod(np.where(delta,fraction,1-fraction),axis=-1)
        if values.ndim>3:weight=weight[...,None]
        result+=weight*values[ijk[...,0],ijk[...,1],ijk[...,2]]
    return result

def grid_normals(values,points):
    eps=1e-4;v=np.stack([sample_grid(values,points+e)-sample_grid(values,points-e) for e in np.eye(3)*eps],-1)
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)

def extract(values):
    values=np.asarray(values,dtype=np.float64)
    if values.ndim!=3 or len(set(values.shape))!=1 or not np.isfinite(values).all():raise ValueError('Expected finite cubic scalar grid')
    n=values.shape[0]
    if not 4<=n<=96:raise ValueError('Supported grid size is 4..96')
    if not values.min()<0<values.max():raise ValueError('No zero crossing; no mesh can be claimed')
    corners=np.stack([values[x:x+n-1,y:y+n-1,z:z+n-1] for x,y,z in CORNERS],-1)
    cells=np.argwhere((corners.min(-1)<0)&(corners.max(-1)>=0))
    axis=np.linspace(-1,1,n);vertices=[];faces=[];cache={};face_keys=set()
    for cell in cells:
        xyzindex=cell+CORNERS;ids=xyzindex[:,0]*n*n+xyzindex[:,1]*n+xyzindex[:,2]
        points=axis[xyzindex];scalars=values[xyzindex[:,0],xyzindex[:,1],xyzindex[:,2]]
        for tet in TETS:
            t=np.array(tet);ts=scalars[t];negative=ts<0
            if negative.all() or not negative.any():continue
            grad=np.linalg.solve(points[t[1:]]-points[t[0]],ts[1:]-ts[0])
            normal=grad/np.linalg.norm(grad);polygon=[]
            for i,j in EDGES:
                if negative[i]==negative[j]:continue
                a,b=t[i],t[j]
                if scalars[a]==0:key=(-1,int(ids[a]));p=points[a]
                elif scalars[b]==0:key=(-1,int(ids[b]));p=points[b]
                else:
                    key=tuple(sorted((int(ids[a]),int(ids[b]))));fraction=scalars[a]/(scalars[a]-scalars[b]);p=points[a]+fraction*(points[b]-points[a])
                if key not in cache:cache[key]=len(vertices);vertices.append(p)
                if cache[key] not in polygon:polygon.append(cache[key])
            if len(polygon)<3:continue
            pts=np.array([vertices[x] for x in polygon]);centre=pts.mean(0);u=pts[0]-centre;u/=np.linalg.norm(u);v=np.cross(normal,u)
            order=np.argsort(np.arctan2((pts-centre)@v,(pts-centre)@u));polygon=[polygon[i] for i in order]
            for i in range(1,len(polygon)-1):
                f=[polygon[0],polygon[i],polygon[i+1]];p=np.array([vertices[x] for x in f]);cross=np.cross(p[1]-p[0],p[2]-p[0])
                if np.linalg.norm(cross)<1e-13:continue
                if cross@normal<0:f[1],f[2]=f[2],f[1]
                key=tuple(sorted(f))
                if key not in face_keys:faces.append(f);face_keys.add(key)
    if not faces:raise ValueError('No nondegenerate surface')
    vertices=np.array(vertices);faces=np.array(faces,dtype=np.int64)
    used,inverse=np.unique(faces,return_inverse=True)
    return vertices[used],inverse.reshape(-1,3)

def topology(vertices,faces):
    vertices=np.asarray(vertices);faces=np.asarray(faces)
    # Exact welding is appropriate after an exporter duplicates vertices solely for UVs.
    unique,inverse=np.unique(vertices,axis=0,return_inverse=True);welded=inverse[faces]
    edges=np.sort(np.concatenate([welded[:,[0,1]],welded[:,[1,2]],welded[:,[2,0]]]),axis=1)
    edges,counts=np.unique(edges,axis=0,return_counts=True)
    parent=np.arange(len(unique))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for a,b in edges:parent[root(int(a))]=root(int(b))
    triangles=vertices[faces];cross=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]);areas=np.linalg.norm(cross,axis=1)/2
    oriented=np.concatenate([welded[:,[0,1]],welded[:,[1,2]],welded[:,[2,0]]])
    balance={}
    for a,b in oriented:
        key=(min(a,b),max(a,b));balance[key]=balance.get(key,0)+(1 if a<b else -1)
    return {'vertices_after_exact_weld':len(unique),'faces':len(faces),'components':len({root(i) for i in range(len(unique))}),
      'boundary_edges':int((counts==1).sum()),'nonmanifold_edges':int((counts>2).sum()),
      'orientation_conflicts':sum(v!=0 for v in balance.values()),'degenerate_faces':int((areas<1e-12).sum()),
      'signed_volume':float(np.sum(triangles[:,0]*np.cross(triangles[:,1],triangles[:,2]))/6),'area':float(areas.sum())}

def box_mesh(half,centre=(0,0,0)):
    vertices=(CORNERS*2-1)*np.array(half)+np.array(centre)
    faces=np.array([[0,2,3],[0,3,1],[4,5,7],[4,7,6],[0,1,5],[0,5,4],
                    [2,6,7],[2,7,3],[0,4,6],[0,6,2],[1,3,7],[1,7,5]])
    return vertices,faces
