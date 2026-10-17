"""Read the frozen A evidence. Standard library only; never execute a check."""
import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INDEX = Path(__file__).with_name('a-evidence-v1.json')


def load_evidence():
    index = json.loads(INDEX.read_bytes())
    groups = {}
    for record in index['records']:
        source = record['source']
        path = (ROOT / source['path']).resolve()
        if not path.is_relative_to(ROOT) or path.suffix != '.json':
            raise ValueError(f"Invalid evidence path: {source['path']}")
        data = path.read_bytes()
        if len(data) != source['bytes'] or hashlib.sha256(data).hexdigest() != source['sha256']:
            raise ValueError(f"Evidence identity changed: {source['path']}")
        report = json.loads(data)
        if report['check_count'] != record['check_count'] or len(report['checks']) != record['check_count']:
            raise ValueError(f"Check count changed: {source['path']}")
        if report['passed'] is not True or any(c['passed'] is not True for c in report['checks']):
            raise ValueError(f"Indexed report is not all-passed: {source['path']}")
        name = path.name.removeprefix('latent-image-').removesuffix('-check-v1.json')
        if name in groups:
            raise ValueError(f'Duplicate group: {name}')
        groups[name] = (record, report)
    if sum(r['check_count'] for r, _ in groups.values()) != index['existing_checks']:
        raise ValueError('Index total differs from its records')
    return index, groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--group', help='Show one group and its saved check names')
    parser.add_argument('--case', type=int, help='Show a complete saved case (1-based; requires --group)')
    args = parser.parse_args()
    if args.case is not None and not args.group:
        parser.error('--case requires --group')
    index, groups = load_evidence()
    if args.group and args.group not in groups:
        parser.error('Unknown group. Choose: ' + ', '.join(groups))
    if args.case is not None and not 1 <= args.case <= groups[args.group][0]['check_count']:
        parser.error('--case must be within the selected group (1-based)')
    output = {'mode': 'read_saved_evidence', 'verified_report_files': len(groups),
              'saved_check_count': index['existing_checks'], 'new_numerical_checks': 0,
              'models_run': 0, 'files_written': 0}
    if args.group:
        record, report = groups[args.group]
        output['group'] = args.group
        output['source'] = record['source']
        if args.case is None:
            output['cases'] = [{'case': i, 'name': c['name']} for i, c in enumerate(report['checks'], 1)]
        else:
            output['case_number'] = args.case
            output['saved_case'] = report['checks'][args.case - 1]
    else:
        output['groups'] = [{'group': name, 'saved_checks': record['check_count'], 'source': record['source']}
                            for name, (record, _) in groups.items()]
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
