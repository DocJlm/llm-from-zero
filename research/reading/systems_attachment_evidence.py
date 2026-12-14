"""Keep scoped attachment checks independent of both text credit and the media ledger."""
from pathlib import Path
import json

import systems_detached_media as cache
import systems_media_evidence as media

FIRST = media.MAN/'systems-media-reconciliation-20261214.json'
PIN = '0096f8fca2a298d99e11d947178e67fca5d389a24f73909334deb0d6b7ab9a2d'


def digest_file(path):
    return media.digest(Path(path).read_bytes())


class Attachments:
    def __init__(self,script,ids,prior=FIRST,checksum=PIN):
        self.script = Path(script)
        self.name = self.script.stem
        self.prior = prior
        assert digest_file(FIRST)==PIN and digest_file(prior)==checksum
        base = media.read(FIRST)
        assert digest_file(media.COVERAGE)==base['coverage_sha256']
        self.rows = dict(enumerate(media.rows(media.COVERAGE),1))
        self.todo = {i for group in base['nonmedia_original_gaps'].values() for i in group['rows_in_coverage']}
        assert len(self.todo)==372
        self.files = {} if prior==FIRST else media.read(prior)['supplements']
        self.log = self.name+'.jsonl'
        assert self.log not in self.files
        self.files[self.log] = digest_file(media.D/self.log)
        seen = set()
        for name,sha in self.files.items():
            assert Path(name).name==name and digest_file(media.D/name)==sha
            items = media.rows(media.D/name)
            if name==self.log:
                assert [x['row'] for x in items]==sorted(set(ids))
            for x in items:
                i = x['row']
                assert i in self.todo and i not in seen
                seen.add(i)
                r = self.rows[i]
                assert r['reading_status']=='unrecorded' and r['path']==x['path']
                assert x['scope'].strip() and x['note'].strip()
        self.pending = sorted(self.todo-seen)
        self.ids = set(ids)
        self.used = {}
        self.corpus = media.Corpus()

    def raw(self,i):
        r = self.rows[i]
        if i in self.ids:
            data = media.verified(r)
        else:
            assert i not in self.todo
            data = self.corpus.document(r['repository'],r['path'])
        self.used[i] = dict(row=i,repository=r['repository'],path=r['path'],bytes=len(data),
                            git=r['blob_sha'],sha256=media.digest(data))
        return data

    def finish(self,evidence):
        assert self.ids<=self.used.keys()
        report = dict(script=digest_file(self.script),
                      helper={Path(f).name:digest_file(f) for f in [__file__,media.__file__,cache.__file__]},
                      previous=dict(file=self.prior.name,sha256=digest_file(self.prior)),
                      supplements=self.files,pending=self.pending,
                      inputs={repo:media.tree(repo)[0] for repo in sorted({r['repository'] for r in self.used.values()})},
                      checked=[self.used[k] for k in sorted(self.used)],sources=list(self.corpus.used.values()),
                      evidence=evidence)
        dest = media.MAN/(self.name+'.json')
        dest.write_bytes((json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
        print(self.name,len(self.ids),len(self.pending),digest_file(dest))
