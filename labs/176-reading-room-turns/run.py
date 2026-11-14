"""Render a harmless reading room conversation with either pinned IBM 3B tokenizer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE/'sources.json').read_bytes())


def load_tokenizer(folder, revision):
    from transformers import AutoTokenizer
    for name, expected in SOURCES[revision]['files'].items():
        raw = (folder/name).read_bytes()
        if sha256(raw).hexdigest()!=expected:
            raise ValueError(f'Unexpected {revision} source file: {name}')
    return AutoTokenizer.from_pretrained(folder,local_files_only=True,trust_remote_code=False)


def conversation(stage):
    user = {'role':'user','content':'请查阅览室三号桌。'}
    reply = {'role':'assistant','content':'桌号是三号。','reasoning_content':'CARD-OLD'}
    later = {'role':'user','content':'这张桌子今天空闲吗？'}
    call = {'role':'assistant','content':'','reasoning_content':'CARD-NEW',
            'tool_calls':[{'type':'function','function':{'name':'desk_status','arguments':{'desk':3}}}]}
    tool = {'role':'tool','content':'三号桌空闲。'}
    return [user,reply,later] if stage=='question' else [user,reply,later,call,tool]


def render(tok,stage,mode,keep,generation):
    settings = dict(enable_thinking=mode!='direct', reasoning_effort='low' if mode=='low' else None,
                    truncate_history_thinking=not keep,add_generation_prompt=generation)
    messages = conversation(stage)
    text = tok.apply_chat_template(messages,tokenize=False,**settings)
    ids = tok.apply_chat_template(messages,tokenize=True,**settings)
    assert ids==tok(text,add_special_tokens=False).input_ids
    return dict(text=text,token_ids=ids,token_count=len(ids),
                old_marker='CARD-OLD' in text,new_marker='CARD-NEW' in text,
                final_answer=messages[1]['content'] in text,tool_return='三号桌空闲。' in text)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sources',required=True,type=Path,help='Parent of verified 4.1 and 4.2 tokenizer directories')
    ap.add_argument('--version',choices=SOURCES,default='4.2')
    ap.add_argument('--stage',choices=['question','after-tool'],default='question')
    ap.add_argument('--mode',choices=['default','low','direct'],default='default')
    ap.add_argument('--keep-old',action='store_true')
    ap.add_argument('--without-prefix',action='store_true')
    a=ap.parse_args()
    tok=load_tokenizer(a.sources/a.version,a.version)
    print(json.dumps(render(tok,a.stage,a.mode,a.keep_old,not a.without_prefix),ensure_ascii=False,indent=2))
