"""Read saved Lab110 A evidence, including the original failed attempt; never rerun it."""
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
        if len(report['checks']) != record['completed_checks']:
            raise ValueError(f"Check count changed: {source['path']}")
        if report['passed'] is not record['saved_report_passed']:
            raise ValueError(f"Report outcome changed: {source['path']}")
        if any(case['passed'] is not True for case in report['checks']):
            raise ValueError(f"Completed-case status changed: {source['path']}")
        if len(report.get('failures', [])) != record['saved_failures']:
            raise ValueError(f"Failure count changed: {source['path']}")
        if record['group'] in groups:
            raise ValueError(f"Duplicate group: {record['group']}")
        groups[record['group']] = (record, report)
    if sum(r['completed_checks'] for r, _ in groups.values()) != index['saved_completed_checks']:
        raise ValueError('Index check total differs from its records')
    if sum(r['saved_failures'] for r, _ in groups.values()) != index['saved_failures']:
        raise ValueError('Index failure total differs from its records')
    return index, groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--group', help='Show one group, saved outcomes and case names')
    parser.add_argument('--case', type=int, help='Show one complete saved case (1-based; requires --group)')
    args = parser.parse_args()
    if args.case is not None and not args.group:
        parser.error('--case requires --group')
    index, groups = load_evidence()
    if args.group and args.group not in groups:
        parser.error('Unknown group. Choose: ' + ', '.join(groups))
    if args.case is not None and not 1 <= args.case <= groups[args.group][0]['completed_checks']:
        parser.error('--case must be within the selected group (1-based)')
    output = {'mode': 'read_saved_evidence', 'verified_report_files': len(groups),
              'saved_completed_checks': index['saved_completed_checks'],
              'saved_failures': index['saved_failures'],
              'all_saved_reports_passed': all(report['passed'] for _, report in groups.values()),
              'new_numerical_checks': 0, 'models_run': 0, 'files_written': 0}
    if args.group:
        record, report = groups[args.group]
        output.update(group=args.group, source=record['source'], saved_scope=report['scope'],
                      saved_report_passed=report['passed'], saved_failures_detail=report.get('failures', []))
        if 'previous_failure' in report:
            output['previous_failure'] = report['previous_failure']
        if args.case is None:
            output['cases'] = [{'case': i, 'name': c['name'], 'passed': c['passed']}
                               for i, c in enumerate(report['checks'], 1)]
        else:
            output['case_number'] = args.case
            output['saved_case'] = report['checks'][args.case - 1]
    else:
        output['groups'] = [{'group': name, 'completed_checks': record['completed_checks'],
                             'saved_report_passed': report['passed'], 'saved_failures_detail': report.get('failures', []),
                             'source': record['source']} for name, (record, report) in groups.items()]
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
