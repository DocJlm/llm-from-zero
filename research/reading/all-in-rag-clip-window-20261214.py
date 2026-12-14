"""Use the pinned tokenizer definitions, gzip rules and eight configuration files on CPU."""
import ast
from functools import lru_cache
import gzip
import html
from importlib.metadata import version
import json
import os
import sys
from typing import List,Union

import regex
import torch

from systems_attachment_evidence import Attachments,cache,media

IDS = [3254]
PREVIOUS = media.MAN/"llm-universe-index-ids-20261214.json"
PIN = "016e4563e60cfb5c72355c612267753ccdce617bc5b1178deda7993c25655efd"


def check(b):
    sys.path.insert(0,str(cache.cache_root()/'previews'/'bpe-audit-20261214'))
    import ftfy
    rules = b.raw(3254)
    head,*pairs = gzip.decompress(rules).decode().splitlines()
    assert '#version: 0.2' in head and len(set(pairs))==len(pairs)==262144
    assert all(len(v.split())==2 for v in pairs)
    program = b.raw(3275)
    assert media.digest(program)=='24491e9d26eb970d697463a56e260f5f4c2e7e8f6789ff663f2da54febb21ebe'
    names = {'default_bpe','bytes_to_unicode','get_pairs','basic_clean','whitespace_clean',
             'SimpleTokenizer','tokenize'}
    code = ast.parse(program)
    code.body = [node for node in code.body if isinstance(node,(ast.ClassDef,ast.FunctionDef))
                 and node.name in names]
    assert {n.name for n in code.body}==names
    ns = dict(__file__=str(media.local(b.rows[3275])),os=os,lru_cache=lru_cache,gzip=gzip,
              ftfy=ftfy,html=html,re=regex,torch=torch,Union=Union,List=List)
    exec(compile(code,'fixed-tokenizer','exec'),ns)
    assert ns['default_bpe']()==str(media.local(b.rows[3254]))
    tok = ns['_tokenizer'] = ns['SimpleTokenizer']()
    assert list(tok.bpe_ranks)==[tuple(v.split()) for v in pairs[:48894]]
    assert tok.vocab_size==len(tok.decoder)==49408
    assert tok.all_special_ids==[49406,49407]
    assert len(tok.byte_encoder)==len(tok.byte_decoder)==256
    configs = []
    for i in range(3262,3270):
        cfg = json.loads(b.raw(i))['text_cfg']
        assert (cfg['context_length'],cfg['vocab_size'])==(77,49408)
        configs.append(i)

    assert tok.encode('CAMERA')==tok.encode('camera')==[3934]
    assert tok.encode('A1')==tok.encode('a 1')==tok.encode('Ａ１')==[320,272]
    assert tok.encode('相机')==[163,249,116,19277,374]
    assert tok.encode('📷')==[5551]
    cases = ['a '*k+'相机' for k in range(70,77)]
    inputs = cases+['相机','camera','']
    matrix = ns['tokenize'](inputs)
    assert matrix.device.type=='cpu' and list(matrix.shape)==[10,77]
    outcomes = []
    for phrase,row in zip(inputs,matrix.tolist(),strict=True):
        ids = tok.encode(phrase)
        limit = min(75,len(ids))
        content = row[1:limit+1]
        assert row==[49406]+ids[:75]+[49407]+[0]*(75-limit)
        assert row[limit+1]==49407
        emitted = tok.decode(content)
        if len(outcomes)<len(cases):
            prefix = 70+len(outcomes)
            assert ids==[320]*prefix+tok.encode('相机')
            assert emitted.startswith('a '*min(75,prefix))
            suffix = emitted[2*min(75,prefix):]
            outcomes.append(dict(prefix=prefix,length=len(ids),lost=len(ids)-limit,decoded_suffix=suffix))
    assert [r['decoded_suffix'] for r in outcomes]==['相机 ','相�','相','�','�','','']
    return dict(merge_pairs=len(pairs),applied=len(tok.bpe_ranks),vocabulary=tok.vocab_size,
                configs=configs,context=77,rows=len(inputs),special=tok.all_special_ids,
                camera=tok.encode('相机'),windows=outcomes,weights_loaded=False,
                versions={p:version(p) for p in ['regex','ftfy','wcwidth','torch']})


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
