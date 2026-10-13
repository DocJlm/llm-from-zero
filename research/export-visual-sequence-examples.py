"""Export selected, identity-checked Lab98 records for the reader UI; no model run."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/98-visual-sequence'
RUN = LAB / 'results/reference-v1'
OUT = ROOT / 'docs/.vitepress/theme/data/visual-sequence-examples.json'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    report = json.loads((RUN / 'report.json').read_text(encoding='utf-8'))
    assert report['status'] == 'passed' and report['cases_passed'] == 63
    artifacts = {x['path']: x for x in report['artifacts']}
    cases = {x['case_id']: x for x in json.loads((LAB / 'cases.json').read_text(encoding='utf-8'))}
    groups = {'patch': ['P01', 'P05', 'P06', 'P07'],
              'position': ['R01', 'R02', 'R03', 'R04', 'R05', 'R06'],
              'attention': ['E02', 'E04', 'E05', 'E07', 'E08', 'E13', 'E15']}
    exported = dict(origin='Lab98 reference-v1 actual fixed untrained CPU outputs', report=identity(RUN/'report.json'))
    for group, names in groups.items():
        entries = []
        for name in names:
            path = RUN / f'cases/{name}/trace.json'
            actual = identity(path)
            expected = artifacts[path.relative_to(RUN).as_posix()]
            assert actual['sha256'] == expected['sha256'] and actual['bytes'] == expected['bytes']
            trace = json.loads(path.read_text(encoding='utf-8'))
            assert trace['status'] == 'completed'
            entry = dict(id=name, label=cases[name]['description'], params=cases[name]['params'], source=actual)
            if group == 'position':
                entry.update({k: trace[k] for k in ['grid_size', 'grid', 'cls']})
            else:
                fields = ['source_size', 'canvas_size', 'grid_size', 'patch_boxes', 'coverage', 'patch_valid']
                if group == 'patch':
                    fields += ['canvas_pixels', 'canvas_to_source_yx', 'discarded_source_boxes_xyxy', 'patches', 'projection']
                else:
                    fields += ['content', 'positions', 'sequence', 'sequence_valid', 'sequence_patch_indices', 'encoded', 'pooled', 'logits']
                entry['images'] = []
                for source in trace['images']:
                    obj = {k: source[k] for k in fields}
                    if group == 'attention':
                        obj['layers'] = [[{k: head[k] for k in ['scores', 'allowed', 'probabilities']} for head in layer['heads']] for layer in source['encoder']]
                    entry['images'].append(obj)
            entries.append(entry)
        exported[group] = entries
    with OUT.open('x', encoding='utf-8') as stream:
        json.dump(exported, stream, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        stream.write('\n')
    record = dict(status='actual_records_exported',source_report=identity(RUN/'report.json'),output=identity(OUT),
                  case_counts={k:len(v) for k,v in groups.items()},model_executed=False,
                  scope='selected fields copied without numeric changes; no claim of new independent review')
    with (ROOT/'research/visual-sequence-example-export-v1.json').open('x',encoding='utf-8') as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2); stream.write('\n')
    print(json.dumps(record,ensure_ascii=False))


if __name__ == '__main__':
    main()
