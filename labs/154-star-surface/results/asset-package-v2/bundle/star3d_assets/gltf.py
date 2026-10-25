"""External glTF subset: float attributes, uint32 triangles, opaque PBR atlas.

The loader rejects features outside this experiment's explicit subset; it is not
a general glTF validator. It reads only actual exported bytes and texture files.
"""
from pathlib import Path
import numpy as np
from PIL import Image
from star3d.io import write_json,load_json,digest,confined
from star3d.render import to_srgb,from_srgb

def export(folder,vertices,faces,material_query,normal_query,provenance,max_atlas=4096):
    folder=Path(folder)
    if folder.exists():raise FileExistsError(folder)
    vertices=np.asarray(vertices,dtype=np.float64);faces=np.asarray(faces,dtype=np.int64)
    if len(faces)==0 or faces.ndim!=2 or faces.shape[1]!=3:raise ValueError('Nonempty triangles required')
    if not np.isfinite(vertices).all() or faces.min()<0 or faces.max()>=len(vertices):raise ValueError('Invalid geometry')
    if max_atlas not in [64,128,256,512,1024,2048,4096]:raise ValueError('Atlas bound')
    folder.mkdir(parents=True)
    doc={'asset':{'version':'2.0','generator':'Lab154 original asset exporter','extras':{'lab154_schema':1,'provenance':provenance}},
         'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],
         'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':[],'materials':[],
         'samplers':[{'magFilter':9729,'minFilter':9729,'wrapS':33071,'wrapT':33071}]}
    blob=bytearray()
    def accessor(array,typ,component,target):
        a=np.asarray(array,dtype='<f4' if component==5126 else '<u4');blob.extend(b'\0'*((-len(blob))%4));offset=len(blob);raw=a.tobytes();blob.extend(raw)
        vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(raw),'target':target})
        count=len(a);flatten=a.reshape(count,-1);ai=len(doc['accessors'])
        doc['accessors'].append({'bufferView':vi,'componentType':component,'count':count,'type':typ,'min':flatten.min(0).tolist(),'max':flatten.max(0).tolist()})
        return ai
    per_atlas=(max_atlas//8)**2
    for group,start in enumerate(range(0,len(faces),per_atlas)):
        tri=vertices[faces[start:start+per_atlas]];count=len(tri);side=1
        while side<8*int(np.ceil(np.sqrt(count))):side*=2
        across=side//8;tilex=(np.arange(count)%across)*8;tiley=(np.arange(count)//across)*8
        base=np.zeros((side,side,3),dtype='uint8');mr=np.zeros_like(base);mr[:,:,0]=255;labels=np.zeros((side,side),dtype='uint8')
        xx,yy=np.meshgrid(np.arange(8),np.arange(8));b=np.clip((xx-1)/5,0,1);c=np.clip((yy-1)/5,0,1);den=np.maximum(1,b+c);b/=den;c/=den
        bary=np.stack([1-b-c,b,c],-1).reshape(64,3)
        for chunk in range(0,count,512):
            t=tri[chunk:chunk+512];points=np.einsum('pc,fcd->fpd',bary,t);values=np.asarray(material_query(points.reshape(-1,3))).reshape(len(t),8,8,6)
            if not np.isfinite(values).all() or values.min()<-1e-7 or values.max()>1+1e-7:raise ValueError('Material query must return finite [0,1] albedo3/metal/rough/star')
            for j in range(len(t)):
                k=chunk+j;y,x=tiley[k],tilex[k];v=values[j]
                base[y:y+8,x:x+8]=np.round(to_srgb(v[:,:,:3])*255).astype('uint8')
                mr[y:y+8,x:x+8,1]=np.round(v[:,:,4]*255).astype('uint8');mr[y:y+8,x:x+8,2]=np.round(v[:,:,3]*255).astype('uint8')
                labels[y:y+8,x:x+8]=np.round(v[:,:,5]*255).astype('uint8')
        texids=[]
        for suffix,pixels in [('base',base),('mr',mr),('star',labels)]:
            name=f'{suffix}-{group}.png';Image.fromarray(pixels).save(folder/name);ii=len(doc['images']);doc['images'].append({'uri':name})
            ti=len(doc['textures']);doc['textures'].append({'sampler':0,'source':ii});texids.append(ti)
        positions=tri.reshape(-1,3);normals=np.asarray(normal_query(positions),dtype=np.float64);length=np.linalg.norm(normals,axis=-1)
        if not np.isfinite(normals).all() or np.any(length<1e-8):raise ValueError('Undefined shading normals')
        normals=normals/length[:,None]
        uv=np.stack([tilex[:,None]+[1.5,6.5,1.5],tiley[:,None]+[1.5,1.5,6.5]],-1).reshape(-1,2)/side
        pi=accessor(positions*.1,'VEC3',5126,34962);ni=accessor(normals,'VEC3',5126,34962);ui=accessor(uv,'VEC2',5126,34962)
        ii=accessor(np.arange(3*count,dtype='uint32'),'SCALAR',5125,34963);mi=len(doc['materials'])
        doc['materials'].append({'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'metallicFactor':1,'roughnessFactor':1,
            'baseColorTexture':{'index':texids[0]},'metallicRoughnessTexture':{'index':texids[1]}},'alphaMode':'OPAQUE','doubleSided':False,
            'extras':{'lab154_star_texture':texids[2]}})
        doc['meshes'][0]['primitives'].append({'attributes':{'POSITION':pi,'NORMAL':ni,'TEXCOORD_0':ui},'indices':ii,'material':mi,'mode':4})
    (folder/'mesh.bin').write_bytes(blob);doc['buffers']=[{'uri':'mesh.bin','byteLength':len(blob)}];write_json(folder/'asset.gltf',doc)
    write_json(folder/'MANIFEST.json',{'files':{p.name:digest(p) for p in sorted(folder.iterdir()) if p.is_file()},'schema':1,'provenance':provenance})
    return folder/'asset.gltf'

def load(path,verify_manifest=True):
    path=Path(path);folder=path.parent;doc=load_json(path)
    if verify_manifest:
        manifest=load_json(folder/'MANIFEST.json')
        for rel,sha in manifest['files'].items():
            if digest(confined(folder,rel))!=sha:raise ValueError('Asset checksum mismatch: '+rel)
    if doc['asset']['version']!='2.0' or doc.get('extensionsUsed') or doc.get('extensionsRequired'):raise ValueError('Unsupported glTF version or extensions')
    if doc.get('scene')!=0 or doc['scenes']!=[{'nodes':[0]}] or doc['nodes']!=[{'mesh':0}] or len(doc['meshes'])!=1:raise ValueError('Only identity single-node scene supported')
    if len(doc['buffers'])!=1:raise ValueError('Single external buffer required')
    bufdoc=doc['buffers'][0];raw=confined(folder,bufdoc['uri']).read_bytes()
    if len(raw)!=bufdoc['byteLength'] or len(raw)>128*1024*1024:raise ValueError('Unexpected buffer length')
    def get(array,index):
        if type(index) is not int or not 0<=index<len(array):raise ValueError('Invalid JSON array index')
        return array[index]
    def acc(index,typ,component,target):
        a=get(doc['accessors'],index);v=get(doc['bufferViews'],a['bufferView'])
        if a['type']!=typ or a['componentType']!=component or a.get('normalized',False) or 'sparse' in a:raise ValueError('Accessor type unsupported')
        if v['buffer']!=0 or v.get('target')!=target or 'byteStride' in v:raise ValueError('Only separate tightly packed views supported')
        dim={'SCALAR':1,'VEC2':2,'VEC3':3}[typ];count=a['count'];offset=a.get('byteOffset',0);base=v.get('byteOffset',0);length=count*4*dim
        if type(count) is not int or count<=0 or count>3000000 or any(type(x) is not int for x in [offset,base,v['byteLength']]) or min(offset,base)<0 or offset%4 or base%4 or offset+length>v['byteLength'] or base+v['byteLength']>len(raw):raise ValueError('Accessor bounds or alignment')
        arr=np.frombuffer(raw,dtype='<f4' if component==5126 else '<u4',count=count*dim,offset=base+offset).copy().reshape(count,dim)
        if not np.isfinite(arr).all():raise ValueError('Nonfinite accessor')
        if typ=='VEC3' and target==34962 and ('min' not in a or 'max' not in a):raise ValueError('Bounds missing')
        for k,func in [('min',np.min),('max',np.max)]:
            if k in a and not np.array_equal(np.asarray(a[k],dtype=arr.dtype),func(arr,axis=0)):raise ValueError('Accessor bound mismatch')
        return arr
    textures={}
    def texture(index,color=False):
        key=(index,color)
        if key not in textures:
            t=get(doc['textures'],index);sampler=get(doc['samplers'],t['sampler'])
            if sampler!={'magFilter':9729,'minFilter':9729,'wrapS':33071,'wrapT':33071}:raise ValueError('Unsupported sampler')
            image=get(doc['images'],t['source'])
            with Image.open(confined(folder,image['uri'])) as im:
                if im.format!='PNG' or im.width>4096 or im.height>4096:raise ValueError('Expected bounded PNG')
                pix=np.asarray(im.convert('RGB'),dtype=np.float64)/255
            textures[key]=from_srgb(pix) if color else pix
        return textures[key]
    vertices=[];normals=[];uvs=[];faces=[];face_material=[];materials=[]
    for primitive in doc['meshes'][0]['primitives']:
        if primitive.get('mode',4)!=4 or set(primitive['attributes'])!={'POSITION','NORMAL','TEXCOORD_0'}:raise ValueError('Only required triangle attributes supported')
        a=primitive['attributes'];p=acc(a['POSITION'],'VEC3',5126,34962);n=acc(a['NORMAL'],'VEC3',5126,34962);uv=acc(a['TEXCOORD_0'],'VEC2',5126,34962)
        idx=acc(primitive['indices'],'SCALAR',5125,34963).reshape(-1)
        if len(p)!=len(n) or len(p)!=len(uv) or len(idx)%3 or idx.max()>=len(p) or np.any(idx==4294967295):raise ValueError('Invalid triangle indices')
        if not np.allclose(np.linalg.norm(n,axis=-1),1,atol=1e-5) or uv.min()<0 or uv.max()>1:raise ValueError('Normals or UV range')
        mat=get(doc['materials'],primitive['material']);pbr=mat['pbrMetallicRoughness']
        if set(mat)-{'name','pbrMetallicRoughness','alphaMode','doubleSided','extras'}:raise ValueError('Unsupported additional material fields')
        if set(pbr)-{'baseColorFactor','metallicFactor','roughnessFactor','baseColorTexture','metallicRoughnessTexture'}:raise ValueError('Unsupported PBR fields')
        for key in ['baseColorTexture','metallicRoughnessTexture']:
            info=pbr[key]
            if set(info)-{'index','texCoord'} or info.get('texCoord',0)!=0:raise ValueError('Only TEXCOORD_0 without texture transforms is supported')
        if mat.get('alphaMode','OPAQUE')!='OPAQUE' or mat.get('doubleSided',False):raise ValueError('Unexpected coverage mode')
        if pbr.get('baseColorFactor')!=[1,1,1,1] or pbr.get('metallicFactor')!=1 or pbr.get('roughnessFactor')!=1:raise ValueError('Unexpected material factors')
        materials.append({'base':texture(pbr['baseColorTexture']['index'],True),'mr':texture(pbr['metallicRoughnessTexture']['index']),
                          'star':texture(mat['extras']['lab154_star_texture'])})
        faces.append(idx.reshape(-1,3).astype(np.int64)+sum(len(v) for v in vertices));face_material.extend([len(materials)-1]*(len(idx)//3))
        vertices.append(p.astype(np.float64)/.1);normals.append(n);uvs.append(uv)
    if not vertices:raise ValueError('Empty asset')
    return {'vertices':np.concatenate(vertices),'faces':np.concatenate(faces),'normals':np.concatenate(normals),'uv':np.concatenate(uvs),
            'face_material':np.array(face_material),'materials':materials,'path':str(path)}

def bilinear(pixels,uv):
    h,w=pixels.shape[:2];xy=np.clip(uv*[w,h]-.5,[0,0],[w-1,h-1]);low=np.floor(xy).astype(int);fraction=xy-low;high=np.minimum(low+1,[w-1,h-1])
    x,y=low.T;xx,yy=high.T;fx,fy=fraction.T
    return ((1-fy)[:,None]*((1-fx)[:,None]*pixels[y,x]+fx[:,None]*pixels[y,xx])+
            fy[:,None]*((1-fx)[:,None]*pixels[yy,x]+fx[:,None]*pixels[yy,xx]))

def query(asset,face_ids,barycentric):
    faces=asset['faces'][face_ids];uv=np.einsum('ni,nij->nj',barycentric,asset['uv'][faces]);norm=np.einsum('ni,nij->nj',barycentric,asset['normals'][faces]);norm/=np.maximum(np.linalg.norm(norm,axis=-1,keepdims=True),1e-12)
    values=np.zeros((len(face_ids),6));groups=asset['face_material'][face_ids]
    for group in np.unique(groups):
        sel=groups==group;mat=asset['materials'][group];base=bilinear(mat['base'],uv[sel]);mr=bilinear(mat['mr'],uv[sel]);star=bilinear(mat['star'],uv[sel])
        values[sel]=np.concatenate([base,mr[:,2:3],mr[:,1:2],star[:,:1]],-1)
    return values,norm
