"""Review known rule matches offline, including past-only blobs. Never print matched text."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import json
import re
import sys

from part17_reader_zip import ROOT, HERE, read, write, digest
scan = import_module('publication-content-20261214')
linked = import_module('lab-linked-outputs-20261215')
git = scan.inv.git
PIN = 'bdc488b12006181cda3a0b2d6ffdd6098bd3b05e'
RULES = {key:rule for key, _, rule in scan.CHECKS}


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def incremental(home, work):
    previous = read(home/'inventory.json')
    prior = read(home/'summary.json')
    assert previous['revision'] == prior['revision'] == scan.REV
    assert prior == read(HERE/'publication-content-20261214.json')
    assert prior['script'] == digest(Path(scan.__file__))
    old = rows(home/'locations.jsonl')
    assert Counter((r['scope'], r['rule']) for r in old) == {
        (scope, key): n for scope, hits in prior['hits'].items() for key, n in hits.items()}
    interval = scan.REV+'..'+PIN
    commits = git('rev-list', '--reverse', interval).decode().splitlines()
    assert git('merge-base', scan.REV, PIN).decode().strip() == scan.REV
    assert len(commits) == 22 and commits[-1] == PIN
    changes = git('log', interval, '--raw', '-z', '--full-history', '-m', '--format=',
                  '--no-abbrev', '--no-renames', '--reverse').rstrip(b'\0').split(b'\0')
    active = previous['active'].copy()
    seen = defaultdict(set)
    assert not git('rev-list', '--merges', interval)
    for meta, name in zip(changes[::2], changes[1::2], strict=True):
        a, b, orig, new, flag = meta.decode().strip().split()
        name = name.decode()
        assert active.get(name, '0'*40) == orig
        if flag == 'D':
            del active[name]
        else:
            assert flag in ('A','M') and b in ('100644','100755')
            active[name] = new
            seen[name].add(new)
    assert active == {p.decode():h.split()[-1].decode() for row in
                      git('ls-tree', '-rz', PIN).rstrip(b'\0').split(b'\0') for h, p in [row.split(b'\t',1)]}
    ids = git('rev-list', '--objects', '--no-object-names', interval)
    info = git('cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)', data=ids)
    blobs = {}
    found = set()
    for line in info.decode().splitlines():
        h, kind, length = line.split()
        if kind == 'blob':
            blobs[h] = int(length)
        elif kind == 'commit':
            found.add(h)
        else:
            assert kind == 'tree'
    assert found == set(commits)
    assert set(blobs) == {h for group in seen.values() for h in group} - previous['blobs'].keys()
    assert not (blobs.keys() & previous['blobs'].keys())
    assert not any(scan.inv.classify(n) for n in seen)
    listing = dict(commits=commits, active=active, seen=seen, blobs=blobs)
    review = scan.Review(work, listing)
    try:
        for oid, kind, body in scan.batch(work, listing):
            review.visit(oid, kind, body)
    finally:
        review.events.close()
    additions = rows(work/'locations.jsonl')
    alerts = dict(Counter(r['rule'] for r in additions))
    summary = dict(prior=scan.REV, commits=len(commits), blobs=len(blobs), bytes=sum(blobs.values()),
                   changed_paths=len(seen), active_paths=len(active), delta_hits=alerts,
                   total_blobs=len(blobs)+len(previous['blobs']), total_commits=len(previous['commits'])+len(commits))
    write(work/'increment.json', summary)
    write(work/'active.json', active)
    print(summary, flush=True)
    return previous, old+additions, active, summary


def identify(rule, name, body, m, source):
    # Inspect only local bytes and surrounding fields. No value is sent for authentication.
    if source:
        assert rule in ('literal_assignment', 'provider_shape')
        return 'former_source_parameter'
    prefix = body[max(m.start()-90,0):m.start()].lower()
    suffix = body[m.end():m.end()+60].lower()
    leaf = Path(name).name
    if rule == 'url_userinfo':
        if leaf == 'test_publication_content_20261214.py':
            assert b'example.invalid/' in suffix and b'example' in m.group()
            return 'scanner_test'
        if leaf == 'intro-sources.test.mjs':
            assert suffix.startswith(b'test.com')
            return 'url_test'
        assert leaf.endswith('-browser.json')
        assert b'--proxy' in prefix and suffix.startswith(b'127.0.0.1:')
        return 'browser_help'
    if rule == 'bearer_literal':
        assert leaf == 'prepare-application-delivery-system-inputs.py'
        assert b'f03' in prefix and b'401,"unauthorized"' in suffix
        return 'negative_fixture'
    assert rule == 'literal_assignment'
    assignment = re.fullmatch(rb'token["\x27]?\s*[:=]\s*["\x27]?(.+)', m.group())
    assert assignment, leaf
    value = assignment.group(1)
    if re.fullmatch(rb'-?\d+\.\d+(?:e[-+]\d+)?', value):
        assert leaf in ('field-evidence.json', 'report.json', 'pythia-steps-audit.json',
                        'browser-interactions.json', 'browser-interactions.log')
        return 'decimal'
    if re.fullmatch(rb'[a-f0-9]{64}', value):
        assert leaf == 'part01-exit-tasks.json' and prefix.endswith(b'/text-and-next-')
        assert b'"served_html"' in body and value.decode() == json.loads(body)['served_html'][
            'course/01-understanding-models/text-and-next-token']
        return 'html_digest'
    if value == b'deterministic_eos':
        assert prefix.endswith(b'last_')
        return 'end_of_sequence'
    if value in (b'gpu-samples.stderr', b'fresh_results_subdirectory_required'):
        assert leaf in ('part13-copy.py', 'check-visual-sequence-adoption.py')
        return 'selector_or_error'
    if value == b'service.capability':
        assert leaf == 'run_http_lifecycle.py' and prefix.endswith(b'old_')
        return 'variable_access'
    assert value in (b'base64.b64decode', b'tok.convert_ids_to_tokens', b'tokenizer.convert_ids_to_tokens',
                     b'tokenizer.eos_token', b'selected_indices.shape', b'saving_per_token', b'result.keys.includes'), leaf
    return 'code_expression'


def member_bytes(raw, path, names):
    for item in path:
        fmt = scan.archive_type(names, raw)
        assert fmt
        raw, = [data for name, size, data in scan.entries(fmt, raw) if name == item]
        names = [item]
    return raw


class GitReader:
    @staticmethod
    def git(*args, raw):
        return git(*args, data=raw)


def check(home, previous, events, active, summary):
    archive = read(HERE/'reference-queries-20261214.json')
    source = {r['path']:r for r in archive['files']}
    assert len(source) == 6
    marked = [r for r in events if r['rule'] in RULES]
    names = defaultdict(set)
    for n, h in active.items():
        names[h].add(n)
    active_ids = set(names)
    wanted = {r['object'] for r in marked}
    for n, keys in previous['seen'].items():
        for h in wanted.intersection(keys):
            names[h].add(n)
    assert all(names[h] for h in wanted)
    objects = linked.get_bytes(GitReader, wanted | {active[n] for n in source})
    def identity(data):
        return dict(sha256=sha256(data).hexdigest(), bytes=len(data))
    for n in source:
        assert identity(objects[active[n]]) == source[n]['after']
    tally = {k:Counter() for k in ('current','past_only')}
    rules = {k:Counter() for k in tally}
    all_files = {k:set() for k in tally}
    queries = Counter()
    seen = set()
    for row in marked:
        h, chain, key = row['object'], row['member'], row['rule']
        match_id = (h, tuple(chain), key)
        assert match_id not in seen
        seen.add(match_id)
        group = 'current' if h in active_ids else 'past_only'
        outer = sorted(names[h])[0]
        path = chain[-1] if chain else outer
        data = member_bytes(objects[h], chain, names[h])
        is_source = path in source and not chain
        if is_source:
            assert identity(data) == source[path]['before'] and group == 'past_only'
            queries[path] += 1
        assert data.decode('utf8').encode('utf8') == data
        matches = list(RULES[key].finditer(data.lower()))
        assert matches and row['line'] == data.count(b'\n',0,matches[0].start()) + 1
        rules[group][key] += 1
        all_files[group].add(h)
        for match in matches:
            category = identify(key, path, data, match, is_source)
            tally[group][category] += 1
    assert set(queries) == set(source)
    assert all(queries[n] == item['fields'] for n,item in source.items())
    local = Counter()
    for row in events:
        if row['rule'] == 'local_profile':
            scope = 'current' if row['object'] in active_ids else 'past_only'
            local[scope + ('_member' if row['member'] else '')] += 1
    classified = {}
    for group in tally:
        classified[group] = dict(outer_objects=len(all_files[group]), recorded=len([r for r in marked
                                 if (r['object'] in active_ids) == (group == 'current')]),
                                 rules=rules[group], occurrences=sum(tally[group].values()), categories=tally[group])
    proof = dict(revision=PIN, program=digest(Path(__file__)), original_inventory=digest(home/'inventory.json'),
                 original_positions=digest(home/'locations.jsonl'), incremental=summary,
                 query_files=len(queries), historical_query_records=sum(queries.values()),
                 inspected=classified, local_path_text_records=local, public=False, history_changed=False)
    write(Path(__file__).with_suffix('.json'), proof)
    print(classified)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    base = Path(sys.argv[1]).resolve(strict=True)
    assert not base.is_relative_to(ROOT)
    work = Path(mkdtemp(prefix='fields-', dir=base))
    check(base, *incremental(base, work))
