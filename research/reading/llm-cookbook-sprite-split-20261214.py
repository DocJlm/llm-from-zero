"""Compare row and group holdouts on byte-identical sprites. No training or pickle load."""
from collections import Counter
from io import BytesIO
import json
import pickletools
from zipfile import ZipFile

import numpy as np

from systems_attachment_evidence import Attachments,cache,media

IDS = [2943,2944,2945]
PREVIOUS = media.MAN/"systems-sidecars-20261214.json"
PIN = "887801cd8d3ef08b35041ec4e543684a122ecf8919cc6bf0f024a661e7ed7f66"


def split_check(images,labels):
    assert images.shape==(89400,16,16,3) and images.dtype==np.uint8
    assert labels.shape==(89400,5) and labels.dtype==np.dtype('<f8')
    assert np.isin(labels,[0,1]).all() and (labels.sum(axis=1)==1).all()
    y = labels.argmax(axis=1)
    # Use the exact RGB bytes as the dictionary key. Hash collisions still require equality.
    mapping = {}
    keys = np.array([mapping.setdefault(image.tobytes(),len(mapping)) for image in images])
    unique,first,n = np.unique(keys,return_index=True,return_counts=True)
    cls = y[first]
    assert np.array_equal(cls[keys],y)
    assert np.array_equal(unique,np.arange(1722))
    assert Counter(n)=={50:1656,100:66}
    assert np.array_equal(keys[:44700],keys[44700:])
    def hist(vals):
        return np.bincount(vals,minlength=5).tolist()
    assert hist(y)==[8000,32400,6000,35000,8000]
    assert hist(cls)==[120,642,120,680,160]
    assert hist(cls[n==100])==[40,6,0,20,0]

    def assess(holdout):
        train,valid = keys[~holdout],keys[holdout]
        a,c = set(train),set(valid)
        # Illustrative exact-match lookup only. Abstain for all unseen byte strings.
        found = np.isin(valid,train)
        assert len(train)+len(valid)==len(keys)
        return dict(rows=len(valid),train_groups=len(a),valid_groups=len(c),shared_groups=len(a&c),
                    seen_rows=int(found.sum()),class_rows=hist(y[holdout]),
                    mask_sha256=media.digest(holdout.tobytes()))

    trials = {}
    for seed in (7,42,2026):
        # Stratify by class AND number of copies. Select whole groups at once.
        rng = np.random.Generator(np.random.PCG64(seed))
        held = []
        for label in range(5):
            for size in (50,100):
                pool = unique[(cls==label)&(n==size)]
                held.extend(rng.permutation(pool)[:round(len(pool)/5)])
        grouped = assess(np.isin(keys,held))
        assert grouped['rows']==17850 and grouped['valid_groups']==344
        assert grouped['shared_groups']==grouped['seen_rows']==0
        order = np.random.Generator(np.random.PCG64(seed)).permutation(len(keys))
        def random_rows(size):
            mask = np.zeros(len(keys),dtype=bool)
            mask[order[-size:]]=True
            detail = assess(mask)
            assert detail['seen_rows']==size and detail['shared_groups']==1722
            return detail
        trials[seed]=dict(row_20pct=random_rows(17880),row_equal_size=random_rows(grouped['rows']),
                          grouped=grouped)
    prefix = assess(np.arange(len(y))>=71520)
    assert prefix['shared_groups']==1722 and prefix['seen_rows']==17880
    return dict(rows=hist(y),groups=hist(cls),copies100=hist(cls[n==100]),
                repeated_halves=True,sequential=prefix,random=trials)


def inspect(data):
    with ZipFile(BytesIO(data)) as z:
        names = set(z.namelist())
        assert len(names)==len(z.infolist())==158 and z.testzip() is None
        assert names=={'context_model/data.pkl','context_model/version',
                       *['context_model/data/'+str(i) for i in range(156)]}
        assert z.read('context_model/version')==b'3\n'
        ops = list(pickletools.genops(z.read('context_model/data.pkl')))
        literals = {v for op,v,_ in ops if op.name=='BINUNICODE'}
        assert all(f'contextembed{i}.model.{j}.weight' in literals for i in (1,2) for j in (0,2))
        return dict(data_members=156,crc_ok=True,version=3,pickle_opcodes=len(ops),
                    global_names=sorted({v for op,v,_ in ops if op.name=='GLOBAL'}),unpickled=False)


def check(b):
    assert 'by-nc-sa/4.0' in b.raw(2715).decode()
    for i in (2947,2948):
        s = b.raw(i).decode()
        for p in (2943,2944):
            assert b.rows[p]['path'].split('/')[-1] in s
        assert 'torch.utils.data.random_split' in s and 'argmax=True' in s
    code = [''.join(''.join(c['source']) for c in json.loads(b.raw(i))['cells'] if c['cell_type']=='code')
            for i in (2938,2939)]
    assert 'CustomDataset.from_np(path=DATA_DIR)' in code[0] and 'shuffle=True' in code[0]
    assert 'artifact.download()' in code[1] and 'context_model.pth' in code[1]
    assert all('get_dataloaders(' not in s for s in code)
    info = inspect(b.raw(2945))
    y = np.load(BytesIO(b.raw(2943)),allow_pickle=False)
    x = np.load(BytesIO(b.raw(2944)),allow_pickle=False)
    return dict(numpy=np.__version__,weights=info,analysis=split_check(x,y),
                model_training=False,framework_split=False)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
