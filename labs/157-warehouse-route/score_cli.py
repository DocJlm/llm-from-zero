"""Portable score-only entrypoint; task and response files are the only inputs."""
import argparse
from independent_score import score
from route_io import read_jsonl, write_json

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--inputs', required=True); p.add_argument('--responses', required=True); p.add_argument('--out', required=True)
    a = p.parse_args()
    result = score(read_jsonl(a.inputs), read_jsonl(a.responses))
    write_json(a.out, result)
    print({k: result[k] for k in ['denominator', 'successes', 'submission_valid']})
