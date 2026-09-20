"""Run Lab51 checks; write artifacts only to a new explicit output directory."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import torch
from check_examples import check_all

HERE = Path(__file__).resolve().parent


def write_new(path, value):
    with path.open('x',encoding='utf-8') as handle:
        json.dump(value,handle,ensure_ascii=False,indent=2,allow_nan=False)
        handle.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,help='New directory; existing paths are rejected.')
    args = parser.parse_args()
    if args.output_dir is not None and args.output_dir.exists():
        parser.error('output directory already exists; refusing to overwrite')
    fixture_bytes = (HERE/'fixture.json').read_bytes()
    fixture = json.loads(fixture_bytes)
    report = check_all(fixture)
    payload = report['details'].pop('checkpoint_payload')
    report['runtime'] = {'python':platform.python_version(),'torch':torch.__version__,
                         'device':'cpu','dtype':'float64','threads':torch.get_num_threads()}
    report['fixture_file_sha256'] = hashlib.sha256(fixture_bytes).hexdigest()
    report['source_sha256'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob('*.py'))}
    report['checkpoint_filename'] = 'checkpoint.json'
    if args.output_dir is not None:
        args.output_dir.mkdir(parents=True,exist_ok=False)
        (args.output_dir/'fixture.json').write_bytes(fixture_bytes)
        write_new(args.output_dir/'checkpoint.json',payload)
        write_new(args.output_dir/'report.json',report)
        hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.output_dir.iterdir()) if p.is_file()}
        write_new(args.output_dir/'sha256.json',hashes)
    print(json.dumps({'checks':report['check_count'],'all_passed':report['all_passed'],
                      'gradient_coordinates':report['details']['gradient_coordinates'],
                      'scalar_fd_max_errors':report['details']['scalar_fd_max_errors'],
                      'output_directory':str(args.output_dir.resolve()) if args.output_dir is not None else None,
                      'scope':report['scope']},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
