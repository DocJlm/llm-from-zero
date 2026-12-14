"""Pass synthetic turns through fixed example code using only in-memory stand-ins."""
import ast
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

from systems_image_batch import ImageBatch
import systems_detached_media as cache
from systems_media_evidence import digest

REPO = 'datawhalechina/llm-universe'
PRIOR = '95c345842e8418cf0422411a129bd1dbefdc95ab5739fddea3394271602cacb4'


def dialogue(source):
    tree = ast.parse('\n'.join(source.splitlines()[751:838]))
    cls, = tree.body
    assert cls.name=='Chat_QA_chain_self'
    assert [f.name for f in cls.body if isinstance(f,ast.FunctionDef)]==[
        '__init__','clear_history','change_history_length','answer']
    events = []
    def search(**settings):
        events.append(settings['search_kwargs']['k'])
        return None
    def construct(**opts):
        assert opts['llm'] is placeholder
        return lambda payload:{'answer':'模拟'+payload['question']}
    placeholder = object()
    scope = dict(get_vectordb=lambda *a:SimpleNamespace(as_retriever=search),model_to_llm=lambda *a:placeholder,
                 ConversationalRetrievalChain=SimpleNamespace(from_llm=construct))
    exec(compile(tree,'frozen-example','exec'),scope)
    model = scope[cls.name]
    a,b = model('demo',top_k=1),model('demo')
    assert a.chat_history is b.chat_history
    assert a.answer('')==('',[])
    assert a.answer('甲')==[('甲','模拟甲')]
    assert events==[4] and len(b.chat_history)==1
    b.clear_history()
    assert not a.chat_history
    a,b = model('demo',chat_history=[]),model('demo',chat_history=[])
    for prompt in ['甲','乙','丙']:
        a.answer(prompt,top_k=2)
    assert not b.chat_history and events==[4,2,2,2]
    counts = {str(k):len(a.change_history_length(k)) for k in [0,1,2,3,4,5,6]}
    assert list(counts.values())==[0,1,2,3,1,2,3] and len(a.chat_history)==3
    return dict(default_shared=True,explicit_lists_independent=True,requested_lengths=counts,
                constructor_k=1,search_k=events,model_calls=0)


class LocalState(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


def stream(src, snapshot):
    lines = src.splitlines()
    assert 'not x.get("chat_history", False)' in lines[40]
    for start in [36,56]:
        assert 'placeholder' in lines[start-1] and '{input}' in lines[start]
    if snapshot:
        assert lines[104].strip()=='chat_history=st.session_state.messages'
        # The user message was appended at line 98. Pass only completed turns.
        lines[104] += '[:-1]'
    code = ast.parse('\n'.join(lines[71:109]))
    assert [f.name for f in code.body]==['gen_response','main']
    records = []
    def replies(payload):
        question = payload['input']
        history = list(payload['chat_history'])
        seen = history+[('human',question)]
        records.append(dict(history=len(history),direct=not history,
                            same_turn=sum(m==('human',question) for m in seen)))
        yield {'context':['未传给显示区']}
        yield {'answer':'模拟'}
        yield {'answer':question}
    state = LocalState()
    messages = SimpleNamespace(chat_message=lambda role:nullcontext())
    turns = iter(['甲','乙'])
    app = SimpleNamespace(session_state=state,container=lambda **kw:messages,
                          write=lambda text:None,markdown=lambda s:None,
                          chat_input=lambda prompt:next(turns),write_stream=lambda chunks:''.join(chunks))
    env = dict(st=app,get_qa_history_chain=lambda:SimpleNamespace(stream=replies))
    exec(compile(code,'local-display','exec'),env)
    for _ in range(2):
        env['main']()
    assert state.messages==[('human','甲'),('ai','模拟甲'),('human','乙'),('ai','模拟乙')]
    assert [e['history'] for e in records]==([0,2] if snapshot else [1,3])
    assert [e['same_turn'] for e in records]==([1,1] if snapshot else [2,2])
    assert [e['direct'] for e in records]==[snapshot,False]
    return records


if __name__=='__main__':
    with cache.detached():
        batch = ImageBatch(__file__,'llm-universe-evaluation-20261214',PRIOR,
                           [*range(1421,1439),1556,1557,1558],repo=REPO)
        src = batch.document(r'notebook/C4 .*/streamlit_app\.py')
        first = batch.document(r'docs/C6/案例1.*\.md')
        second = batch.document(r'docs/C6/案例2.*\.md').splitlines()
        assert '请客.png' in second[86] and '请客' in second[89]
        proof = dict(chapter6=dialogue(first),chapter4_as_written=stream(src,False),
                     chapter4_previous_only=stream(src,True),network_calls=0,
                     cache=digest(Path(cache.__file__).read_bytes()))
        batch.finish(proof,expected_unique=18)
