"""Reconcile seven URL fields to the original private evidence, without printing or requesting URLs."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import argparse
import json
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write
sys.path.insert(0, str(ROOT/'research'))
from reference_url_evidence import url_fields, filtered_reference

PIN = 'b91c3d243c8011ea18e53a41a1b1bc22861225b5'
INPUTS = (
    'research/hunyuan-turbos-primary-v1/acquisition-followup.json',
    'research/hunyuan-turbos-primary-v1/acquisition-blog-discovery.json',
    'research/hunyuan-hy3-primary-v1/acquisition-primary.json',
    'research/manifests/hunyuan-turbos-primary-v1.json',
    'research/manifests/hunyuan-hy3-primary-v1.json',
    'research/reading/systems-corpus-media-textual-references.jsonl',
)
GENERATORS = (
    'research/hunyuan-turbos-primary-v1/acquire.py',
    'research/hunyuan-hy3-primary-v1/acquire.py',
    'research/hunyuan-hy3-primary-v1/acquire-images.py',
    'research/reading/systems-corpus-audit.py',
    'research/reference_url_evidence.py',
)


def git_data(path, rev=PIN):
    return subprocess.check_output(['git', '--no-optional-locks', 'show', rev+':'+path], cwd=ROOT)


def info(data):
    return dict(bytes=len(data), sha256=sha256(data).hexdigest())


def records(raw, lines):
    if lines:
        return [json.loads(line) for line in raw.splitlines()]
    rows = json.loads(raw)
    return rows if isinstance(rows, list) else rows.get('sources', rows.get('source_records'))


def edit(source, old, new, lines):
    def quoted(v):
        return json.dumps(v, ensure_ascii=False).encode()
    name, = old
    chunk = quoted(old)[1:-1]
    assert source.count(chunk) == 1
    sep = b', '
    if not lines:
        start = source.index(chunk)
        indent = source[source.rindex(b'\n', 0, start)+1:start]
        assert not indent.strip()
        sep = (b',\r\n' if b'\r\n' in source else b',\n')+indent
    assert new[name] == filtered_reference(old[name]) and new[name] != old[name]
    return source.replace(chunk, sep.join(quoted(k)+b': '+quoted(v) for k,v in new.items()))


def run(apply=False):
    counts, affected, bodies = Counter(), [], {}
    queue, paired, pins = [], Counter(), []
    for name in INPUTS:
        path = ROOT/name
        raw = after = git_data(name)
        lines = name.endswith('.jsonl')
        rows = records(raw, lines)
        changed = 0
        for row in rows:
            key = 'target' if lines else 'final_url'
            url = row.get(key)
            if not url or filtered_reference(url) == url:
                continue
            clean = url_fields(**{key:url})
            assert filtered_reference(clean[key]) == clean[key]
            if lines:
                assert row['repository'] == 'datawhalechina/start-mllm'
                local = ROOT/'.references'/row['repository']/row['source_path']
                assert url in local.read_text(encoding='utf-8-sig')
                params = parse_qs(urlsplit(clean[key]).query)
                assert set(params) == {'repos','type','legend'}
                counts['chart'] += 1
            else:
                body = ROOT/row['path']
                assert body.resolve().is_relative_to((ROOT/'.references').resolve())
                expected = dict(bytes=row['bytes'], sha256=row['sha256'])
                assert info(body.read_bytes()) == expected
                assert row['status'] == 200 and row['url'] == filtered_reference(row['url'])
                assert bodies.setdefault(row['path'], expected) == expected
                paired[(row['path'], row['url'], row['sha256'], url)] += 1
                params = parse_qs(urlsplit(url).query)
                if 'X-Amz-Signature' in params:
                    start = datetime.strptime(params['X-Amz-Date'][0], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
                    end = start+timedelta(seconds=int(params['X-Amz-Expires'][0]))
                    assert end == datetime(2026,10,23,18,50,29,tzinfo=timezone.utc)
                    counts['signed'] += 1
                else:
                    assert 'poc_token' in params and urlsplit(url).hostname == 'mp.weixin.qq.com'
                    counts['redirect'] += 1
                assert not urlsplit(clean[key]).query
            after = edit(after, {key:url}, clean, lines)
            row.update(clean)
            changed += 1
        assert rows == records(after, lines) and changed
        assert not any(mark in after.lower() for mark in (b'x-amz-', b'poc_token=', b'sealed_token='))
        assert path.read_bytes() in (raw, after) if apply else path.read_bytes() == after
        affected.append(dict(path=name, fields=changed, before=info(raw), after=info(after)))
        queue.append((path, raw, after))
        if name.startswith('research/manifests/'):
            formal = name.replace('-primary-', '-formal-')
            doc = json.loads(git_data(formal))
            revision = doc['parent_commit']
            rec, = [r for r in doc['fixed_prior_manifests'] if r['path'] == name]
            assert rec == dict(path=name, **info(raw))
            assert git_data(name, revision) == raw
            pins.append(dict(formal=formal, original_revision=revision, matches=True))
    assert len(bodies) == len(paired) == 3 and set(paired.values()) == {2}
    assert counts == {'signed':2, 'redirect':4, 'chart':1} and len(pins) == 2
    for path, before, after in queue:
        if apply and path.read_bytes() == before:
            path.write_bytes(after)
        assert path.read_bytes() == after
    proof = dict(revision=PIN, files=affected, changed_fields=counts, preserved_response_bodies=len(bodies),
                 prior_manifests=pins, upstream_chart_target_checked=True, network=False, history_rewritten=False,
                 scripts={name:digest(ROOT/name) for name in GENERATORS}, check=digest(Path(__file__)))
    output = Path(__file__).with_suffix('.json')
    if apply:
        write(output, proof)
    assert read(output) == proof
    print('Verified', len(affected), 'files', counts, 'original bodies', len(bodies), 'prior pins', len(pins))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    run(parser.parse_args().apply)
