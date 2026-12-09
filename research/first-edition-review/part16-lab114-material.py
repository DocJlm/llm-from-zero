"""Check prior full-clip review bindings. Never infer a timed transcript from an asset hash."""
from hashlib import sha256
from pathlib import Path
import json
import wave

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'labs/114-multimodal-evidence'
MAT = LAB/'material-b-v1'
BUNDLE = LAB/'results/material-b-bundle-v1'


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def pcm(path, ref):
    with wave.open(str(path),'rb') as f:
        check((f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getcomptype()) ==
              (16000,1,2,'NONE'), 'format')
        n = f.getnframes()
        raw = f.readframes(n)
    check(n == ref['frames'] and len(raw) == 2*n == ref['payload_bytes']
          and sha256(raw).hexdigest() == ref['payload_sha256'], 'PCM digest')
    return raw


def main():
    review = read(MAT/'material-review-v2.json')
    refs = read(MAT/'questions-reference-v2.json')
    catalog = read(BUNDLE/'catalog.json')
    spec = read(MAT/'import-request.json')
    catalog_hash = digest(BUNDLE/'catalog.json')
    check(catalog_hash == refs['material_catalog_sha256'] == read(BUNDLE/'build.json')['catalog_sha256'], 'catalog')
    for row in [refs['listening_evidence'], refs['previous_reference'], review['previous_review'],
                review['scripts'], *review['files']]:
        p = ROOT/row['path']
        check(p.parent == MAT and p.stat().st_size == row['bytes'] and digest(p) == row['sha256'], 'review chain')
    check(refs['listening_evidence']['sha256'] == digest(MAT/'material-review-v2.json') and
          review['scripts']['sha256'] == digest(MAT/'speech-scripts.json'), 'review binding')
    scripts = {s['id']:s for s in read(MAT/'speech-scripts.json')['items']}
    by_filename = {scripts[r['id']]['file']:r for r in review['files']}
    check(len(scripts) == len(by_filename) == 2 and
          all(r['user_checked_text'] == scripts[r['id']]['intended_text'] for r in review['files']), 'text')
    files = {r['asset_id']:r for r in spec['assets']}
    original = {}
    media = {}
    for asset in catalog['assets']:
        key = asset['asset_id']
        source = MAT/files[key]['path']
        identity = asset['identity']
        check(digest(source) == identity['sha256'] == files[key]['expected_sha256'] ==
              digest(BUNDLE/asset['path']), 'adopted original')
        if key in ('B5','B6'):
            row = by_filename[source.name]
            check(ROOT/row['path'] == source and row['sha256'] == identity['sha256'], 'voice source')
            original[key] = pcm(source,identity['decoded'])
            media[key] = dict(file=source.name, sha256=digest(source), frames=len(original[key])//2,
                              pcm_sha256=sha256(original[key]).hexdigest(), scope=row['scope'])
    views = {v['view_id']:v for v in catalog['views']}
    check(len(files) == len(catalog['assets']) == 6 and len(views) == len(spec['views']) == 8, 'counts')
    for r in spec['views']:
        v = views[r['view_id']]
        key = r['source_id']
        check(v['source_id'] == key and v['source_sha256'] == files[key]['expected_sha256'], 'parent ID')
        path = BUNDLE/v['path']
        check(digest(path) == v['identity']['sha256'], 'view bytes')
        if key in original:
            actual = pcm(path,v['identity']['decoded'])
            if r['view_id'] == 'B5-first-second':
                check(key == 'B5' and r['selector']['interval'] == [0,16000] and
                      v['transform'] == dict(start_frame=0,end_frame=16000,resample=False), 'short view')
                check(actual == original['B5'][:32000] and actual != original['B6'][:32000], 'wrong clip')
            else:
                check(actual == original[key], 'full PCM changed')
    q = {r['id']:r for r in refs['questions']}
    check(q['B05']['views'] == ['B5-full'] and q['B06']['views'] == ['B6-full','B5-first-second']
          and refs['reference_not_for_model_input'], 'question views')
    check(review['auditory_review'] == 'user_confirmed_complete_clear_and_matches_script' and
          not review['assistant_listened'] and review['word_time_alignment'] is None and
          review['first_second_window_listening'] == 'not_provided', 'listening scope')
    author = read(MAT/'author-reference.json')
    rows = {v['question_id']: v for v in author['v1_rows']}
    change = author['v2_change']
    totals = []
    for revision in [1,2]:
        if revision == 2:
            check(change['question_id'] == 'Q08' and rows['Q08']['state'] == change['before'], 'Q08')
            rows['Q08']['state'] = change['after']
        counts = [len(rows),sum(v['answered'] for v in rows.values()),
                  sum(v['state'] == '有充分依据' for v in rows.values())]
        check(counts == [12,9,5+revision], 'teaching counts')
        totals.append(counts)
    result = dict(audit_sha256=digest(Path(__file__)), catalog_sha256=catalog_hash, assets=6, views=8,
                  material_hashes={f:digest(MAT/f) for f in ['import-request.json','material-review-v2.json',
                    'speech-scripts.json','questions-reference-v2.json','author-reference.json']},
                  prior_user_review_bound_to=media, b05=q['B05']['reference_status'], b06=q['B06']['reference_status'],
                  b5_first_second=dict(parent='B5', frames=[0,16000], same_as_parent_slice=True,
                                       is_correction_source=False, listening_verified=False),
                  teaching_counts_total_answered_supported=totals, assistant_listened=False,
                  word_times=None, new_asr_runs=0, new_model_runs=0,
                  public_TTS_redistribution_review=review['public_TTS_redistribution_review'])
    (HERE/'part16-lab114-material.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(catalog_hash,totals)


if __name__ == '__main__':
    main()
