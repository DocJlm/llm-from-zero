"""Extract only authorized current paragraph texts, the fixed order of hits and separate scoring keys."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from part17_reader_zip import ROOT, read, digest

LAB = Path('labs/123-assistant-research')
ARCHIVE = ROOT/'docs/public'/LAB/'assistant-research-v1.zip'
OUT = ROOT/LAB/'paragraphs.json'
V1 = '6726fab79ad57686a0f66bbcfbcb73cd93a6f9922748a01462e4f5f304b33c48'


def extract(archive):
    assert __debug__ and digest(archive) == V1
    with ZipFile(archive) as z:
        manifest = {r['path']:r['sha256'] for r in json.loads(z.read('MANIFEST.json'))['files']}

        def data(name):
            path = (LAB/name).as_posix()
            raw = z.read(path)
            assert sha256(raw).hexdigest() == manifest[path]
            return [json.loads(s) for s in raw.splitlines()] if name.endswith('jsonl') else json.loads(raw)

        config = data('prepared-v2/sources/study-v1.json')['retrieval']
        heads = data('prepared-v2/current-heads.json')
        acl = data('prepared-v2/policy.json')
        allowed = {d['doc_id']:d for d in data('prepared-v2/documents.jsonl')
                   if heads[d['doc_id']] == d['revision'] and d['collection_id'] == 'course'
                   and 'course' in acl['allowed_collections'] and d['doc_id'] not in acl['denied_documents']}
        docs = {}
        for layout in data('prepared-v2/layout.json'):
            doc, rev = layout['doc_id'],layout['revision']
            if doc not in allowed or heads[doc] != rev:
                continue
            source = allowed[doc]['text']
            ids = []
            for i,row in enumerate(layout['paragraphs']):
                assert row['text'] == source[row['start']:row['end']]
                assert row['evidence_id'] == f'{doc}:r{rev}:c{i}'
                ids.append([row['evidence_id'], row['text']])
            docs[doc] = ids
        assert len(allowed) == len(docs) == 12 and sum(map(len, docs.values())) == 60
        chunks = dict(item for rows in docs.values() for item in rows)
        questions = {}
        for q in data('prepared-v2/questions.jsonl'):
            key = q['question_id']
            order = data('results/retrieval-v1/retrieval/'+key+'.json')['top_hits']
            assert len(order) == config['top_k'] == 6
            for i,hit in enumerate(order,1):
                assert hit['rank'] == i
                e = hit['evidence']
                assert chunks[e['evidence_id']] == e['text']
            questions[key] = dict(text=q['query'],hits=[hit['evidence']['evidence_id'] for hit in order])
        refs = {r['question_id']:dict(required=r['required_paragraph_ids'],limitation=r['limitation_paragraph_id'],
                                      answerable=r['answerable'],split=r['split'])
                for r in data('prepared-v2/evaluation/references.jsonl')}
        assert set(questions) == set(refs) and len(refs) == 24
        return (json.dumps(dict(archive=V1,documents=docs,questions=questions,
                                budget={k:config['budget'][k] for k in ('max_items','max_text_utf8')},
                                evaluation=refs),ensure_ascii=False,indent=2)+'\n').encode()


if __name__=='__main__':
    raw = extract(ARCHIVE)
    if OUT.exists():
        assert OUT.read_bytes() == raw
    else:
        OUT.write_bytes(raw)
    print(len(raw),digest(OUT))
