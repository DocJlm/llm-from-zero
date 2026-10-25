"""Adapted from Lab154 star3d_assets/spatial.py (same project license).

Adds finite input checks and deterministic lowest-face ray ties for Lab155.
The parity query is for one closed component, not the union of overlapping boxes.
"""
import numpy as np

class TriangleIndex:
    def __init__(self,vertices,faces):
        vertices=np.asarray(vertices,dtype=np.float64);faces=np.asarray(faces)
        if vertices.ndim!=2 or vertices.shape[1]!=3 or faces.ndim!=2 or faces.shape[1]!=3 or not len(faces):raise ValueError('Nonempty triangular mesh required')
        if not np.isfinite(vertices).all() or faces.dtype.kind not in 'iu' or faces.min()<0 or faces.max()>=len(vertices):raise ValueError('Invalid vertices/indices')
        self.tri=vertices[faces];self.nodes=[]
        if np.any(np.linalg.norm(np.cross(self.tri[:,1]-self.tri[:,0],self.tri[:,2]-self.tri[:,0]),axis=1)<1e-12):raise ValueError('Degenerate triangle')
        centres=self.tri.mean(1)
        def build(ids):
            lo=self.tri[ids].min((0,1));hi=self.tri[ids].max((0,1));index=len(self.nodes);self.nodes.append(None)
            if len(ids)<=12:self.nodes[index]=(lo,hi,ids,None,None)
            else:
                axis=np.ptp(centres[ids],axis=0).argmax();order=ids[np.argsort(centres[ids,axis],kind='stable')];middle=len(order)//2
                left,right=build(order[:middle]),build(order[middle:]);self.nodes[index]=(lo,hi,None,left,right)
            return index
        build(np.arange(len(self.tri)))

    @staticmethod
    def ray_box(o,d,lo,hi,limit):
        parallel=abs(d)<1e-14;safe=np.where(parallel,1,d)
        a=(lo-o)/safe;b=(hi-o)/safe
        near=np.max(np.where(parallel,-np.inf,np.minimum(a,b)),1);far=np.min(np.where(parallel,np.inf,np.maximum(a,b)),1)
        return (~np.any(parallel&((o<lo-1e-10)|(o>hi+1e-10)),1))&(far>=np.maximum(near,1e-8))&(near<=limit)

    def rays(self,o,d,parity=False,cull=False):
        o=np.asarray(o,dtype=np.float64);d=np.asarray(d,dtype=np.float64);length=len(o)
        best=np.full(length,np.inf);faces=np.full(length,-1,dtype=int);bary=np.zeros((length,3));stack=[(0,np.arange(length))];events_r=[];events_t=[]
        while stack:
            node,ids=stack.pop();lo,hi,triids,left,right=self.nodes[node]
            ids=ids[self.ray_box(o[ids],d[ids],lo,hi,np.full(len(ids),np.inf) if parity else best[ids])]
            if not len(ids):continue
            if triids is None:stack.extend([(left,ids),(right,ids)]);continue
            tri=self.tri[triids];e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0]
            h=np.cross(d[ids,None],e2[None]);det=np.sum(e1[None]*h,axis=-1);valid=det>1e-12 if cull else abs(det)>1e-12
            inv=np.divide(1,det,out=np.zeros_like(det),where=valid)
            s=o[ids,None]-tri[None,:,0];u=np.sum(s*h,-1)*inv;q=np.cross(s,e1[None]);v=np.sum(d[ids,None]*q,-1)*inv;t=np.sum(e2[None]*q,-1)*inv
            valid&=(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-8)
            if parity:
                ri,ti=np.where(valid);events_r.append(ids[ri]);events_t.append(t[ri,ti])
            else:
                distances=np.where(valid,t,np.inf);nearest=distances.min(1)
                ties=np.isfinite(distances)&(distances<=nearest[:,None]+1e-10)
                rank=np.where(ties,triids[None],np.iinfo(np.int64).max);chosen=rank.argmin(1)
                nearest=distances[np.arange(len(ids)),chosen]
                delta=np.full(len(ids),np.inf);np.subtract(nearest,best[ids],out=delta,where=np.isfinite(nearest)&np.isfinite(best[ids]))
                keep=np.isfinite(nearest)&((nearest<best[ids]-1e-10)|((np.abs(delta)<=1e-10)&(triids[chosen]<faces[ids])))
                update=ids[keep];which=chosen[keep];rr=np.flatnonzero(keep);best[update]=nearest[keep];faces[update]=triids[which]
                bary[update]=np.stack([1-u[rr,which]-v[rr,which],u[rr,which],v[rr,which]],-1)
        if parity:
            if not events_r:return np.zeros(length,dtype=bool)
            ids=np.concatenate(events_r);times=np.concatenate(events_t);order=np.lexsort((times,ids));ids,times=ids[order],times[order]
            unique=np.ones(len(ids),bool);unique[1:]=(ids[1:]!=ids[:-1])|(abs(times[1:]-times[:-1])>1e-8)
            return np.bincount(ids[unique],minlength=length)%2==1
        return faces>=0,best,faces,bary

    def contains(self,points):
        direction=np.array([1.,.3713906763541037,.529817965714912]);direction/=np.linalg.norm(direction)
        return self.rays(points,np.broadcast_to(direction,np.asarray(points).shape),parity=True)

    def nearest(self,points):
        points=np.asarray(points);best=np.full(len(points),np.inf);face=np.full(len(points),-1,dtype=int);bary=np.zeros((len(points),3));stack=[(0,np.arange(len(points)))]
        while stack:
            node,ids=stack.pop();lo,hi,triids,left,right=self.nodes[node]
            lower=np.sum(np.maximum(np.maximum(lo-points[ids],points[ids]-hi),0)**2,1);ids=ids[lower<=best[ids]+1e-14]
            if not len(ids):continue
            if triids is None:stack.extend([(left,ids),(right,ids)]);continue
            tri=self.tri[triids];a=tri[None,:,0];e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];pa=points[ids,None]-a
            aa=np.sum(e1*e1,1);bb=np.sum(e1*e2,1);cc=np.sum(e2*e2,1);den=aa*cc-bb*bb
            if np.any(den<=1e-24):raise ValueError('Degenerate loaded triangle')
            d1=np.sum(pa*e1[None],2);d2=np.sum(pa*e2[None],2)
            u=(cc*d1-bb*d2)/den;v=(aa*d2-bb*d1)/den;weights=np.stack([1-u-v,u,v],-1)
            projected=a+u[...,None]*e1+v[...,None]*e2
            dist=np.sum((points[ids,None]-projected)**2,-1);dist=np.where((u>=0)&(v>=0)&(u+v<=1),dist,np.inf)
            for i,j in [(0,1),(1,2),(2,0)]:
                start=tri[:,i];delta=tri[:,j]-start;f=np.clip(np.sum((points[ids,None]-start)*delta,2)/np.sum(delta*delta,1),0,1)
                closest=start+f[...,None]*delta;candidate=np.sum((points[ids,None]-closest)**2,-1);better=candidate<dist
                edgeweights=np.zeros_like(weights);edgeweights[...,i]=1-f;edgeweights[...,j]=f
                dist=np.where(better,candidate,dist);weights=np.where(better[...,None],edgeweights,weights)
            choice=dist.argmin(1);nearest=dist[np.arange(len(ids)),choice];keep=nearest<best[ids]
            update=ids[keep];rr=np.flatnonzero(keep);which=choice[keep];best[update]=nearest[keep];face[update]=triids[which];bary[update]=weights[rr,which]
        return np.sqrt(best),face,bary
