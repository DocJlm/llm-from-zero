"""Analytic controls for evaluating the scorer; no learned output is fabricated."""
import numpy as np
from star3d.geometry import field,normals,materials
from star3d.render import shade,LIGHTS,unit
from .mesh import extract,box_mesh
from .gltf import export

OBJECT={'a':.4,'b':.44,'c':.14,'r':.18,'h':.045,'s':.16,'cx':.02,'cy':-.02,'handle':True,
        'body_color':[.05,.35,.65],'star_color':[.85,.75,.15],'body_metal':0,'star_metal':1,'body_rough':.5,'star_rough':.5}

def geometry(resolution=64):
    axis=np.linspace(-1,1,resolution);p=np.stack(np.meshgrid(axis,axis,axis,indexing='ij'),-1)
    return extract(field(p,OBJECT))

def build(folder,variant,light_index=0,mesh=None):
    obj=OBJECT
    if variant=='thin_slab':
        vertices,faces=box_mesh([obj['a'],obj['b'],.005],[0,0,obj['c']-.005])
        def normal(p):
            q=p-[0,0,obj['c']-.005];a=np.argmax(abs(q)/[obj['a'],obj['b'],.005],axis=-1);out=np.zeros_like(p);out[np.arange(len(p)),a]=np.sign(q[np.arange(len(p)),a]);return out
    else:
        vertices,faces=geometry() if mesh is None else mesh
        def normal(p):return normals(p,obj)
    def material(p):
        color,metal,rough,star=materials(p,obj,copy_back=variant=='copy_back')
        if variant=='gray':color=np.full_like(color,.4);metal=np.zeros_like(metal);rough=np.full_like(rough,.5)
        elif variant=='baked_lighting':
            view=unit(np.broadcast_to([0,np.sin(np.radians(15)),np.cos(np.radians(15))],p.shape))
            hdr=shade(normal(p),view,LIGHTS[light_index],color,metal,rough);color=hdr/(1+hdr);metal=np.zeros_like(metal);rough=np.full_like(rough,.8)
        elif variant not in ['oracle','copy_back','thin_slab']:raise ValueError(variant)
        return np.concatenate([color,metal[:,None],rough[:,None],star[:,None]],axis=-1)
    provenance={'kind':'analytic_control','variant':variant,'reference_light':light_index,'not_a_neural_result':True}
    return export(folder,vertices,faces,material,normal,provenance)
