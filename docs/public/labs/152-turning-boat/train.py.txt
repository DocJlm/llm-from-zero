from pathlib import Path
import argparse, time
from protocol import write_json
from runtime_data import Data
import checkpoint as ck
import training

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--arm', choices=['text', 'replace', 'concat'], required=True)
    parser.add_argument('--mode', choices=['full', 'diagnostic'], default='full')
    parser.add_argument('--seed', type=int, default=152)
    parser.add_argument('--threads', type=int, default=2)
    parser.add_argument('--stop-after', type=int)
    parser.add_argument('--resume', type=Path)
    args = parser.parse_args()
    s = training.settings(args.arm, args.seed, args.mode, args.threads)
    args.out.mkdir(parents=True, exist_ok=False)
    ck.setup(s['seed'], s['threads'])
    data, val = Data(args.data, 'train'), Data(args.data, 'val')
    resume = ck.load(args.resume, 'training152-v1') if args.resume else None
    saved = []

    def save_validation_state(state):
        name = f"checkpoints/step-{state['step']:06d}.pt"
        sha = ck.save(args.out/name, state)
        saved.append({'step': state['step'], 'file': name, 'payload_sha256': sha})

    start = time.perf_counter()
    state, physical = training.run(data, val, s, args.stop_after, resume, save_validation_state)
    seconds = time.perf_counter()-start
    seal = ck.save(args.out/'checkpoint.pt', state)
    write_json(args.out/'state-tree.json', ck.tree(state))
    write_json(args.out/'training-log.json', state['training_log'])
    write_json(args.out/'validation-history.json', state['validation_history'])
    write_json(args.out/'read-audit.json', {'train': data.audit.events, 'val': val.audit.events})
    summary = {'kind': 'training152-v1', 'settings': s, 'step': state['step'],
               'payload_sha256': seal, 'model_sha256': state['model_sha256'],
               'best_metrics': state['best']['metrics'], 'logical_counters': state['counters'],
               'physical_counters': physical, 'physical_update_range': [0 if resume is None else resume['step'], state['step']],
               'optimizer_parameter_tensors': len(state['optimizer']['state']), 'saved_validation_states': saved,
               'seconds': seconds, 'full_learning_completed': s['mode'] == 'full' and state['step'] == 2000}
    write_json(args.out/'summary.json', summary)
    print({k: summary[k] for k in ['step', 'physical_counters', 'optimizer_parameter_tensors', 'seconds', 'full_learning_completed']})

if __name__ == '__main__':
    main()
