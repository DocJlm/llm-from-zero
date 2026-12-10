"""Fit four small unigram tokenizers and compare access to validation-only characters."""
import ast
from hashlib import sha1, sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT/'.references/leedl-spm-fit-20261210'
MATERIAL = ROOT/'.references/datawhalechina/leedl-tutorial/Homework/HW5_seq2seq'
FILE = Path(__file__)

TRAIN_EN = ['we read', 'we write', 'read it', 'we read it']
TRAIN_ZH = ['我们读书', '我们写字', '读这本书', '我们读这本书']
VALID_EN = ['zoo', 'we read']
VALID_ZH = ['砚', '读砚']
PROBES = ['z','砚','鹭','读']


def identity(file):
    raw = file.read_bytes()
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),
                blob=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())


def notebook(file,position):
    cells=json.loads(file.read_bytes())['cells']
    source=''.join(cells[position]['source'])
    tree=ast.parse(source)
    call,=[n for n in ast.walk(tree) if isinstance(n,ast.Call)
           and ast.unparse(n.func)=='spm.SentencePieceTrainer.train']
    keywords={arg.arg:arg.value for arg in call.keywords}
    inputs=keywords['input']
    assert isinstance(inputs,ast.Call) and len(inputs.args[0].elts)==4
    templates=[ast.unparse(arg) for arg in inputs.args[0].elts]
    assert all(word in expr for word,expr in zip(
        ['train.clean.{src_lang}','valid.clean.{src_lang}','train.clean.{tgt_lang}','valid.clean.{tgt_lang}'],
        templates,strict=True))
    assert ast.literal_eval(keywords['model_type'])=='unigram'
    return dict(**identity(file),cells=len(cells),cell=position,source_sha256=sha256(source.encode()).hexdigest(),
                input_templates=templates,normalization=ast.literal_eval(keywords['normalization_rule_name']))


def fit_probe():
    sys.path.insert(0,str(REFERENCE/'package'))
    import sentencepiece as spm
    assert spm.__version__=='0.2.1'
    # The native Windows reader accepts this ASCII relative path to the wheel's own maps.
    os.chdir(ROOT)
    maps = Path(spm.__file__).resolve().parent/'package_data'
    spm.SetDataDir(maps.relative_to(ROOT).as_posix() if maps.is_relative_to(ROOT) else str(maps))
    options=dict(model_type='unigram',vocab_size=64,hard_vocab_limit=False,character_coverage=1.0,
                 normalization_rule_name='nmt_nfkc_cf',shuffle_input_sentence=False,num_threads=1,
                 byte_fallback=False,minloglevel=2)
    models=[]
    for include_en,include_zh in [(False,False),(True,False),(False,True),(True,True)]:
        corpus=TRAIN_EN+(VALID_EN if include_en else [])+TRAIN_ZH+(VALID_ZH if include_zh else [])
        buffer=BytesIO()
        spm.SentencePieceTrainer.train(sentence_iterator=iter(corpus),model_writer=buffer,**options)
        raw=buffer.getvalue()
        processor=spm.SentencePieceProcessor(model_proto=raw)
        encodings={}
        for probe in PROBES:
            ids=processor.encode(probe,out_type=int)
            encodings[probe]=dict(ids=ids,unknown_count=ids.count(processor.unk_id()))
        assert [encodings[p]['unknown_count'] for p in PROBES]==[int(not include_en),int(not include_zh),1,0]
        models.append(dict(include_valid_en=include_en,include_valid_zh=include_zh,lines=len(corpus),
                           model_sha256=sha256(raw).hexdigest(),pieces=processor.get_piece_size(),
                           unknown_id=processor.unk_id(),encodings=encodings))
    return dict(package=spm.__version__,
                normalizer_sha256=identity(maps/'nmt_nfkc_cf.bin')['sha256'],
                train_english=TRAIN_EN,train_chinese=TRAIN_ZH,valid_english=VALID_EN,valid_chinese=VALID_ZH,
                params=options,runs=models,
                scope='本书小语料 CPU 分词器拟合。比较四组训练输入对验证字符和保留字符的未知编号影响。机器翻译模型、原语料训练和 BLEU 均在本次范围以外。')


def make_report():
    local=notebook(MATERIAL/'HW05_seq2seq.ipynb',21)
    official=notebook(REFERENCE/'course-notebook.response',22)
    assert local['blob']=='cc7a159313197f1d0054eac80423139e242cadfb'
    assert official['sha256']=='3e7b39055992a58b8b8ab7fa638837b8ddb68f54abf9ffafffd6270e4ace000a'
    assert local['input_templates']==official['input_templates'] and local['cells']==96 and official['cells']==111
    slides=identity(REFERENCE/'HW05.pdf')
    assert slides==identity(MATERIAL/'HW05.pdf') and slides['blob']=='d56a3fafb491bc9a78df99596e41bbc59abe5e43'
    course=(REFERENCE/'course.html').read_text('utf8')
    row,=[row for row in re.findall(r'<tr\b[^>]*>.*?</tr>',course,re.I|re.S)
          if re.search(r'HW\s*5\b',row) and 'Transformer' in row]
    sources=re.findall(r'href="([^"]+)"',row)
    assert any('1Tlyk2vCBQ8ZCuDQcCSEWTLzr1_xYF9CL' in url for url in sources)
    assert any(url.endswith('/HW05.pdf') for url in sources)
    return dict(local=local,official=official,course_urls=sources,slides=slides,**fit_probe())


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['--probe']:
        for row in fit_probe()['runs']:
            print(row['include_valid_en'],row['include_valid_zh'],row['encodings'])
        sys.exit(0)
    result=make_report()
    path=FILE.with_suffix('.json')
    if sys.argv[1:]==['--write']:
        path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert not sys.argv[1:] and result==json.loads(path.read_bytes())
    print([(r['lines'],r['pieces'],[r['encodings'][p]['unknown_count'] for p in PROBES]) for r in result['runs']])
