"""Continue a fixed media ledger only from its verified, already recorded predecessor."""
from pathlib import Path
import json
import re

from systems_media_evidence import Corpus, D, MAN, digest, progress, read, rows

SELF = 'datawhalechina/self-llm'


class ImageBatch:
    def __init__(self, script, prior, sha256, expected_rows, repo=SELF):
        self.corpus = Corpus()
        self.script = Path(script)
        self.name = self.script.stem
        self.repo = repo
        self.previous = MAN/(prior+'.json')
        assert digest(self.previous.read_bytes()) == sha256
        self.before = read(self.previous)['progress']
        self.ledgers = list(self.before['notes'])
        assert all(Path(s).name == s and s.endswith('.jsonl') for s in self.ledgers)
        assert progress(self.ledgers, self.corpus.media) == self.before
        self.ledger = self.name+'.jsonl'
        assert self.ledger not in self.ledgers
        self.ids = [entry['row'] for entry in rows(D/self.ledger)]
        assert self.ids == sorted(set(expected_rows)), self.ids
        assert all(self.corpus.media[i]['repository'] == repo for i in self.ids)
        old = {self.corpus.media[r['row']]['blob_sha'] for f in self.ledgers for r in rows(D/f)}
        self.unique = {self.corpus.media[i]['blob_sha'] for i in self.ids}
        assert not self.unique.intersection(old)

    def document(self, pattern):
        path, = [name for repo,name in self.corpus.documents if repo==self.repo and re.fullmatch(pattern,name)]
        raw = self.corpus.document(self.repo,path)
        return raw.decode('utf-8-sig')

    def finish(self, evidence, expected_unique):
        result = self.corpus.review(self.ledger,self.ledgers)
        assert len(result['images']) == len(self.unique) == expected_unique
        assert sorted(loc['row'] for im in result['images'] for loc in im['locations']) == self.ids
        after = result['progress']
        assert not after['remaining_aliases']
        assert after['paths'] == self.before['paths'] + len(self.ids)
        assert after['outside'] == self.before['outside'] - len(self.ids)
        remain = after['by_repository'].get(self.repo,0)
        assert remain == self.before['by_repository'][self.repo] - len(self.ids)
        result.update(script=digest(self.script.read_bytes()),batch_helper=digest(Path(__file__).read_bytes()),
                      previous=dict(file=self.previous.name,sha256=digest(self.previous.read_bytes())),
                      evidence=evidence)
        out = json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
        (MAN/(self.name+'.json')).write_bytes(out.encode('utf8'))
        print(self.name,len(self.ids),len(self.unique),after['paths'],after['outside'],self.repo,remain)
