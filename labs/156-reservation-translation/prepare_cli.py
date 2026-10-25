"""Build vocabulary from training files, then audit all split lengths separately."""
import argparse
import hashlib
import json
from pathlib import Path
from reservation_io import Vocabulary, read_jsonl, length_report


def prepare(data, out):
    data, out = Path(data), Path(out)
    inputs = read_jsonl(data / 'train/inputs.jsonl')
    targets = read_jsonl(data / 'train/targets.jsonl')
    vocab = Vocabulary.from_training(inputs, targets)
    report = {}
    for split in ['train', 'validation', 'test', 'ood']:
        x = read_jsonl(data / split / 'inputs.jsonl')
        y = read_jsonl(data / split / 'truth.jsonl')
        report[split] = length_report(vocab, x, y)
        if report[split]['max_input_with_EOS'] > 192 or report[split]['max_target_with_BOS_EOS'] > 128:
            raise ValueError(f'{split} exceeds declared sequence limits; no truncation')
    out.mkdir(parents=True, exist_ok=False)
    hashes = {p: hashlib.sha256((data / p).read_bytes()).hexdigest() for p in ['train/inputs.jsonl', 'train/targets.jsonl']}
    vocab.save(out / 'vocabulary.json', hashes)
    (out / 'lengths.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.data, args.out), ensure_ascii=False))
