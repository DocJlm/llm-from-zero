"""Verify an image ledger plus a separately inspected set of SVGs or clips."""
from pathlib import Path
import json

import systems_media_evidence as media
from systems_image_batch import ImageBatch
import systems_image_batch


class MixedBatch(ImageBatch):
    def __init__(self, script, prior, checksum, stills, other, suffix, repo):
        super().__init__(script, prior, checksum, stills, repo)
        self.extra = self.name+'-'+suffix+'.jsonl'
        self.other = [record['row'] for record in media.rows(media.D/self.extra)]
        assert self.other == sorted(set(other))
        self.groups = {}
        for i in self.other:
            row = self.corpus.media[i]
            assert row['repository'] == self.repo
            media.original(row)
            self.groups.setdefault(row['blob_sha'], []).append(i)
        assert not self.groups.keys() & self.unique

    def finish_mixed(self, inspect, evidence, expected_unique):
        extra = []
        for oid, ids in self.groups.items():
            raw = media.verified(self.corpus.media[ids[0]])
            locations = []
            for i in ids:
                row = self.corpus.media[i]
                assert len(raw) == row['bytes']
                refs = []
                for link in row.get('source_references', []):
                    path = link['path']
                    src = self.corpus.document(self.repo, path)
                    hits = list(media.anchors(src, path, row['path']))
                    assert hits, (path, i)
                    refs.extend(hits)
                locations.append(dict(row=i, refs=refs))
            extra.append(dict(representative=ids[0], blob=oid, sha256=media.digest(raw),
                              bytes=len(raw), locations=locations, details=inspect(ids[0], raw)))
        result = self.corpus.review(self.ledger, self.ledgers+[self.extra])
        assert len(result['images']) == len(self.unique)
        assert len(extra) + len(self.unique) == expected_unique
        after = result['progress']
        added = len(self.ids) + len(self.other)
        assert not after['remaining_aliases']
        assert (after['paths'], after['outside']) == (self.before['paths']+added, self.before['outside']-added)
        remain = after['by_repository'].get(self.repo, 0)
        assert remain == self.before['by_repository'][self.repo] - added
        result.update(extra=extra, script=media.digest(self.script.read_bytes()), evidence=evidence,
                      previous=dict(file=self.previous.name, sha256=media.digest(self.previous.read_bytes())),
                      helpers={p.name:media.digest(p.read_bytes()) for p in
                               map(Path, [__file__, systems_image_batch.__file__])})
        out = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n'
        (media.MAN/(self.name+'.json')).write_bytes(out.encode('utf8'))
        print(self.name, added, expected_unique, after['paths'], after['outside'], self.repo, remain)
