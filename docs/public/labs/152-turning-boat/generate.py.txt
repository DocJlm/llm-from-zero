from pathlib import Path
import argparse, re, time
from protocol import write_json, write_jsonl
from runtime_data import Data
import checkpoint as ck
import generation

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--condition', choices=['correct', 'mirror'], default='correct')
    parser.add_argument('--selection', choices=['full', 'diagnostic'], default='full')
    parser.add_argument('--seed', type=int)
    parser.add_argument('--threads', type=int, default=2)
    parser.add_argument('--stop-after', type=int)
    parser.add_argument('--pause-boundary', choices=['after_begin', 'before_next'], default='after_begin')
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--resume-root', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    ck.setup(152 if args.seed is None else args.seed, args.threads)
    teacher = ck.load(args.checkpoint, 'training152-v1')
    seed = teacher['settings']['seed'] if args.seed is None else args.seed
    ck.setup(seed, args.threads)
    s = generation.settings(seed, args.condition, args.selection, args.threads)
    data = Data(args.data, 'generate')
    resume = ck.load(args.resume, 'generation152-v1') if args.resume else None
    previous_root = None
    if args.resume:
        previous_root = args.resume_root or (args.resume.parent.parent if args.resume.parent.name == 'checkpoints' and
                         re.fullmatch(r'step-\d{6}\.pt', args.resume.name) else args.resume.parent)
    saved = []
    def save_commit(state):
        name = f"checkpoints/step-{state['total_steps']:06d}.pt"
        sha = ck.save(args.out/name, state)
        saved.append({'total_steps': state['total_steps'], 'file': name, 'payload_sha256': sha})
    started = time.perf_counter()
    state, physical = generation.run(data, teacher, s, args.out, args.stop_after, args.pause_boundary,
                                     resume, previous_root, save_commit)
    generation.validate_state(state, data, teacher, s, args.out)
    seal = ck.save(args.out/'state.pt', state)
    write_json(args.out/'state-tree.json', ck.tree(state))
    write_jsonl(args.out/'predictions.jsonl', state['completed'])
    manifest = {'schema': 'turning-boat-predictions-v1', 'dataset_sha256': data.identity,
                'settings': s, 'arm': state['arm'], 'expected': state['requests'],
                'teacher_payload_sha256': teacher['payload_sha256'], 'model_sha256': state['model_sha256'],
                'complete': state['request_index'] == len(state['requests']), 'total_steps': state['total_steps']}
    write_json(args.out/'run-manifest.json', manifest)
    write_json(args.out/'read-audit.json', data.audit.events)
    summary = {'kind': 'generation152-v1', 'settings': s, 'arm': state['arm'],
               'completed': state['request_index'], 'expected': len(state['requests']),
               'total_steps': state['total_steps'], 'payload_sha256': seal,
               'logical_counters': state['counters'], 'physical_counters': physical,
               'resume_validation_model_forwards': 0, 'best_metrics': teacher['best']['metrics'],
               'saved_request_boundaries': saved, 'seconds': time.perf_counter()-started,
               'neural_generated_clips': len(state['completed']),
               'generated_clip_count_scope': 'logical completed outputs, including validated copies on resume',
               'physical_new_clips': physical['requests_completed'], 'quality_scored': False}
    write_json(args.out/'summary.json', summary)
    print({k: summary[k] for k in ['arm', 'completed', 'total_steps', 'physical_counters', 'seconds', 'quality_scored']})

if __name__ == '__main__':
    main()
