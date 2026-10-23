"""Original NumPy RVQ fitting; split selection precedes every training operation."""
import numpy as np
from common import require,encoded,digest,integer,number
SIZES=(16,8,8,8,8,8,8,8)
def validate_books(books):
    require(type(books) is list and len(books)==8,'Expected eight codebooks')
    for k,b in zip(SIZES,books):require(type(b) is list and len(b)==k and all(type(v) is list and len(v)==8 and all(number(x) for x in v) for v in b),'Invalid codebook geometry orvalues')
def nearest(x,centers):
    ids=[];errors=[]
    for start in range(0,len(x),2048):
        dist=((x[start:start+2048,None,:]-centers[None,:,:])**2).sum(axis=-1);j=dist.argmin(axis=1);ids.append(j);errors.append(dist[np.arange(len(j)),j])
    return np.concatenate(ids),np.concatenate(errors)
def fit(worlds):
    train=[w for w in worlds if w['split']=='train'];require(len(train)==128,'Fit requires128training worlds')
    x=np.asarray([f for w in train for f in w['features']],dtype=np.float64);require(x.ndim==2 and x.shape[1]==8 and np.isfinite(x).all(),'Invalid training vectors')
    residual=x.copy();books=[];trace=[]
    for layer,k in enumerate(SIZES):
        centers=residual[np.linspace(0,len(residual)-1,k,dtype=np.int64)].copy()
        for iteration in range(10):
            ids,err=nearest(residual,centers);new=centers.copy();empty=[];reserved=set();worst=np.lexsort((np.arange(len(err)),-err))
            for j in range(k):
                rows=residual[ids==j]
                if len(rows):new[j]=rows.mean(axis=0)
                else:
                    idx=next(int(i) for i in worst if int(i) not in reserved);reserved.add(idx);new[j]=residual[idx];empty.append({'cluster':j,'training_row':idx})
            centers=new;_,after=nearest(residual,centers)
            trace.append({'layer':layer,'iteration':iteration+1,'vectors':len(x),'SSE_before':float(err.sum()),'SSE_after':float(after.sum()),'empty_cluster_replacements':empty})
        ids,err=nearest(residual,centers);residual-=centers[ids];books.append(centers.tolist())
    validate_books(books)
    return {'schema':1,'books':books,'train_world_ids':[w['id'] for w in train],'training_vectors':len(x),'train_input_sha256':digest([{'id':w['id'],'features':w['features']} for w in train]),'iterations_per_layer':10,'initialization':'evenly spaced training rows;no random initializer','empty_policy':'largest current squared error,stable row index;distinct row per empty cluster in one update','trace':trace}
def encode(features,books):
    validate_books(books);x=np.asarray(features,dtype=np.float64);require(x.ndim==2 and x.shape[1]==8 and len(x)>0 and np.isfinite(x).all(),'Invalid feature array')
    residual=x.copy();reconstruction=np.zeros_like(x);codes=[];errors=[]
    for b in books:
        centers=np.asarray(b,dtype=np.float64);ids,err=nearest(residual,centers);codes.append(ids);reconstruction+=centers[ids];residual-=centers[ids];errors.append(float((residual**2).mean()))
    return np.stack(codes,axis=1),reconstruction,residual,errors
def decode(codes,books):
    validate_books(books);require(type(codes) is list and len(codes)>0 and all(type(row) is list and len(row)==8 and all(integer(v,0,SIZES[j]-1) for j,v in enumerate(row)) for row in codes),'Invalid code IDs')
    return sum(np.asarray(b,dtype=np.float64)[np.asarray(codes)[:,j]] for j,b in enumerate(books))
