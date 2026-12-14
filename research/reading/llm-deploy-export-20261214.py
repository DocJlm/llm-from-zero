"""Compare a toy CPU classifier with its exported graph, including a rejected input."""
import ast
from collections import Counter
from io import BytesIO
import inspect
import json
import math
from pathlib import Path
import sys

import systems_detached_media as cache
from systems_mixed_batch import MixedBatch
import systems_media_evidence as sme
from PIL import Image

sys.path.insert(0,str(cache.cache_root()/'.references'/Path(__file__).stem))
import numpy as np
import onnx
import onnxruntime as ort
import onnx_ir
import onnxscript
import safetensors
import safetensors.torch as st
import torch

REPO = 'datawhalechina/llm-deploy'
PRIOR = 'e650c38e0f7cb214b7a91b927133913ca95d9676751260085b97d517f18971bb'


def classifier(src):
    lines = src.splitlines()
    tree = ast.parse('\n'.join(lines[59:82]))
    assert [type(s) for s in tree.body]==[ast.Import]*3+[ast.ClassDef]
    assert tree.body[-1].name=='MyModel'
    assert 'dynamo_export' in lines[91] and 'adapt_torch_inputs_to_onnx' in lines[139]
    ctx = {}
    exec(compile(tree,'chapter5_2','exec'),ctx)
    torch.manual_seed(130)
    model = ctx['MyModel']().eval()
    image = torch.randn(1,1,32,32)
    assert sum(p.numel() for p in model.parameters())==61706
    default = inspect.signature(torch.onnx.export).parameters['dynamo'].default
    assert default is True
    program = torch.onnx.export(model,(image,),dynamo=True,opset_version=18,verbose=False)
    legacy = dict(dynamo_export=hasattr(torch.onnx,'dynamo_export'),
                  adapt_inputs=hasattr(program,'adapt_torch_inputs_to_onnx'),
                  adapt_outputs=hasattr(program,'adapt_torch_outputs_to_onnx'))
    pb = program.model_proto
    onnx.checker.check_model(pb,full_check=True)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(pb.SerializeToString(),sess_options=opts,providers=['CPUExecutionProvider'])
    entry, = session.get_inputs()
    assert entry.shape==[1,1,32,32]
    x = [image,torch.zeros_like(image),torch.linspace(-1,1,1024).reshape_as(image)]
    errors = []
    with torch.no_grad():
        for t in x:
            expected = model(t)
            result, = session.run(None,{entry.name:t.numpy()})
            assert list(expected.shape)==list(result.shape)==[1,10]
            torch.testing.assert_close(torch.tensor(result),expected,atol=1e-6,rtol=1e-5)
            errors.append(float(np.max(np.abs(result-expected.numpy()))))
        two = torch.cat(x[:2])
        assert model(two).shape==(2,10)
        try:
            session.run(None,{entry.name:two.numpy()})
        except ort.capi.onnxruntime_pybind11_state.InvalidArgument as error:
            assert 'dimension' in str(error) or 'indices' in str(error)
            rejected = type(error).__name__
        else:
            raise AssertionError('unexpected dynamic batch')
    return dict(seed=130,params=61706,default_dynamo=default,legacy=legacy,opset=18,
                nodes=Counter(n.op_type for n in pb.graph.node),input=entry.shape,
                max_abs=errors,batch2=rejected)


def header():
    tensors = {'shelf':torch.arange(6,dtype=torch.float32).reshape(2,3),
               'slot':torch.tensor([3,1],dtype=torch.int64)}
    raw = st.save(tensors)
    n = int.from_bytes(raw[:8],'little')
    header = json.loads(raw[8:8+n])
    assert header.keys()==tensors.keys()
    decoded = st.load(raw)
    cursor = 0
    for key in sorted(tensors,key=lambda k:header[k]['data_offsets'][0]):
        item = header[key]
        a,b = item['data_offsets']
        t = tensors[key]
        assert 'offsets' not in item and a==cursor
        assert b-a==t.numel()*t.element_size()
        assert raw[8+n+a:8+n+b]==t.numpy().tobytes()
        assert torch.equal(t,decoded[key])
        cursor = b
    assert len(raw)==8+n+cursor
    return dict(size=len(raw),header_bytes=n,payload=cursor,descriptors=header)


def graph(i,raw):
    durations = []
    with Image.open(BytesIO(raw)) as im:
        assert i==1189 and im.format=='WEBP'
        for j in range(im.n_frames):
            im.seek(j)
            im.load()
            durations.append(im.info['duration'])
        assert durations==[1000]*6+[5000]
    # Use deterministic small nonzero values and compare the chain rule to autograd.
    seq = lambda n: torch.arange(1,n+1,dtype=torch.float64)/n
    wh = (seq(400).view(20,20)*.02).requires_grad_()
    wx = (seq(200).view(20,10)*.01).requires_grad_()
    h,x = seq(20)[None,:],seq(10)[None,:]
    out = torch.tanh(wh@h.T+wx@x.T)
    out.sum().backward()
    grad = 1-out.detach().square()
    for w,t in [(wh,h),(wx,x)]:
        torch.testing.assert_close(w.grad,grad@t,rtol=1e-13,atol=1e-14)
    return dict(format='WEBP',frames=len(durations),durations_ms=durations,
                gradient_shapes=[list(wh.grad.shape),list(wx.grad.shape)],manual_check=True)



def fixed_graph():
    path = 'docs/chapter5/experiments/yolov5s.onnx'
    record, = [r for r in sme.rows(sme.COVERAGE) if r['repository']==REPO and r['path']==path]
    assert record['reading_status']=='unrecorded'
    raw = sme.verified(record)
    assert sme.digest(raw)=='5e88a8c8a91ce633fb40035e111ef20802d2f3239ea422d0dea876536730a485'
    pb = onnx.load_model_from_string(raw)
    g = pb.graph
    assert not pb.functions and not g.sparse_initializer
    assert all(n.domain=='' for n in g.node)
    assert not any(w.data_location==onnx.TensorProto.EXTERNAL for w in g.initializer)
    onnx.checker.check_model(pb,full_check=True)
    def shape(value):
        return [d.dim_value for d in value.type.tensor_type.shape.dim]
    src, = g.input
    dest, = g.output
    assert shape(src)==[1,3,384,640] and shape(dest)==[1,15120,85]
    assert len(g.node)==313 and len(g.initializer)==131
    detailed = onnx.shape_inference.infer_shapes(pb,strict_mode=True)
    shapes = {v.name:shape(v) for v in detailed.graph.value_info}
    branches = [shapes[n.output[0]] for n in g.node if n.op_type=='Transpose']
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(raw,sess_options=opts,providers=['CPUExecutionProvider'])
    cases = []
    for value in [0,1]:
        x = np.full(shape(src),value,dtype=np.float32)
        y, = session.run(None,{src.name:x})
        assert list(y.shape)==shape(dest) and np.isfinite(y).all()
        cases.append(dict(input_constant=value,finite=int(np.isfinite(y).sum()),shape=list(y.shape)))
    # Ask for intermediate outputs only in a second, in-memory graph.
    transposed = [n.output[0] for n in g.node if n.op_type=='Transpose']
    for name in transposed:
        g.output.append(onnx.helper.make_tensor_value_info(name,onnx.TensorProto.FLOAT,[None]*5))
    onnx.checker.check_model(pb)
    traced = ort.InferenceSession(pb.SerializeToString(),sess_options=opts,providers=['CPUExecutionProvider'])
    final,*heads = traced.run(None,{src.name:x})
    np.testing.assert_allclose(y,final,atol=1e-5,rtol=1e-5)
    dims = [list(v.shape) for v in heads]
    assert dims==[[1,3,h,w,85] for h,w in [(48,80),(24,40),(12,20)]]
    assert sum(math.prod(d[1:4]) for d in dims)==15120
    return dict(file=path,sha256=sme.digest(raw),blob=record['blob_sha'],size=len(raw),
                ir=pb.ir_version,opset=pb.opset_import[0].version,initializers=len(g.initializer),
                input=shape(src),output=shape(dest),nodes=Counter(n.op_type for n in g.node),
                shape_inference=branches,intermediate=dims,run=cases)


def companions(batch):
    from zipfile import ZipFile
    import pickletools
    items = {path:r for (repo,path),r in batch.corpus.documents.items()
             if repo==REPO and r['reading_status']=='unrecorded'}
    known = {v['path'] for v in batch.corpus.media.values() if v['repository']==REPO}
    other = {path:sme.verified(r) for path,r in items.items() if path not in known}
    assert len(other)==4 and other['docs/.nojekyll']==b'\n'
    ignore = other['.gitignore'].decode().splitlines()
    assert len(ignore)==169 and '*.zip' in ignore and 'data/' in ignore
    pt = other['docs/chapter5/experiments/yolov5s.pt']
    assert sme.digest(pt)=='8b3b748c1e592ddd8868022e8732fde20025197328490623cc16c6f24d0782ee'
    with ZipFile(BytesIO(pt)) as archive:
        assert len(archive.namelist())==360 and archive.testzip() is None
        assert archive.read('archive/version')==b'3\n'
        entries = [i for i in archive.infolist() if i.filename.startswith('archive/data/')]
        assert len(entries)==358
        data = archive.read('archive/data.pkl')
        ops = list(pickletools.genops(data))
        assert ops[0][1]==2 and ops[-1][0].name=='STOP' and ops[-1][2]+1==len(data)
        assert len(ops)==34297
        globals_ = {arg.split(' ')[0] for op,arg,pos in ops if op.name=='GLOBAL'}
        assert {'models.common','models.yolo'} <= globals_
    return dict(files={name:dict(size=len(raw),sha256=sme.digest(raw),blob=items[name]['blob_sha'])
                       for name,raw in sorted(other.items())},
                ignore_lines=len(ignore),data_entries=len(entries),pickle_protocol=2,
                operations=len(ops),pickle_loaded=False,media_counted=False)


if __name__=='__main__':
    with cache.detached():
        torch.set_num_threads(1)
        batch = MixedBatch(__file__,'llm-deploy-pruning-20261214',PRIOR,
                           [*range(1185,1189),*range(1190,1201)],[1189],'webp',REPO)
        env = {m.__name__:str(m.__version__) for m in
               [np,torch,ort,onnx,onnx_ir,onnxscript,safetensors]}
        observed = dict(cache=sme.digest(Path(cache.__file__).read_bytes()),packages=env,
                        classifier=classifier(batch.document(r'docs/chapter5/chapter5_2\.md')),
                        header=header(),fixed=fixed_graph(),nonmedia=companions(batch))
        batch.finish_mixed(graph,observed,16)
