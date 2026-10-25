"""Public CLI. No train/evaluate-model commands are claimed at this stage."""
import argparse
from pathlib import Path
from route_io import content_hash, read_jsonl, unique_tasks, write_json, write_jsonl


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('data'); p.add_argument('--out', required=True); p.add_argument('--seed', type=int, default=17)
    p = sub.add_parser('score'); p.add_argument('--inputs', required=True); p.add_argument('--responses', required=True); p.add_argument('--out', required=True)
    p = sub.add_parser('baseline'); p.add_argument('--inputs', required=True); p.add_argument('--out', required=True)
    args = parser.parse_args()
    if Path(args.out).exists():
        parser.error('--out must not exist (never silently overwrite evidence)')
    if args.command == 'data':
        from route_data import generate
        result = generate(args.out, args.seed)
        print({k: v['count'] for k, v in result.items()})
    elif args.command == 'score':
        from independent_score import score
        result = score(read_jsonl(args.inputs), read_jsonl(args.responses))
        write_json(args.out, result)
        print({k: result[k] for k in ['denominator', 'successes', 'submission_valid']})
    else:
        from finite_routes import shortest_route, uniform_success
        inputs = read_jsonl(args.inputs); unique_tasks(inputs)
        rows, values = [], []
        for task in inputs:
            route = shortest_route(task)
            rows.append({'id': task['id'], 'input_hash': content_hash(task), 'status': 'ok' if route else 'no_route', 'actions': route or []})
            val = uniform_success(task)
            values.append({'id': task['id'], 'uniform_success_fraction': str(val), 'uniform_success': float(val)})
        write_jsonl(Path(args.out) / 'planner-responses.jsonl', rows)
        write_jsonl(Path(args.out) / 'uniform-values.jsonl', values)
        write_json(Path(args.out) / 'metadata.json', {'kind': 'exact analytical planner and finite uniform-policy expectation',
                   'model_calls': 0, 'tasks': len(inputs), 'truth_access': False,
                   'uniform_policy': 'uniform over present nodes plus STOP; illegal action terminates with zero'})
        print({'analytical_tasks': len(inputs), 'model_calls': 0})


if __name__ == '__main__':
    main()
