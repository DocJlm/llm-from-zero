"""Reconstruct the second public digest using its actual header and the first payload."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def tensors(header):
    length = int.from_bytes(header[:8], 'little')
    assert length == len(header) - 8
    metadata = json.loads(header[8:])
    metadata.pop('__metadata__', None)
    return metadata


def main():
    manifest = json.loads((ROOT / 'research/manifests/pairrm-20261114.json').read_bytes())
    snapshot = ROOT / manifest['snapshot']
    hf = manifest['hf_weight_metadata']
    original = next(row for row in manifest['files'] if row['path'] == 'model/model.safetensors')
    # hf/model.header contains bytes 0 through 52727 inclusive from the fixed HF file.
    hf_header = (snapshot / 'hf/model.header').read_bytes()
    weights = snapshot / original['path']
    with weights.open('rb') as source:
        size = source.read(8)
        header = size + source.read(int.from_bytes(size, 'little'))
        definitions = tensors(header)
        assert definitions == tensors(hf_header)
        original_hash = hashlib.sha256(header)
        hf_hash = hashlib.sha256(hf_header)
        for block in iter(lambda: source.read(4 * 1024 * 1024), b''):
            original_hash.update(block)
            hf_hash.update(block)
    assert weights.stat().st_size == original['bytes']
    assert original['bytes'] - len(header) + len(hf_header) == hf['bytes']
    assert original_hash.hexdigest() == original['sha256']
    assert hf_hash.hexdigest() == hf['sha256']
    report = dict(source=manifest['model_revision'], hf=hf['revision'],
                  original_header_bytes=len(header), hf_header_bytes=len(hf_header),
                  tensors=len(definitions), hf_header_sha256=hashlib.sha256(hf_header).hexdigest(),
                  reconstructed_hf_file_sha256=hf_hash.hexdigest(), matched_repository_digest=True)
    (HERE / 'checkpoint-equivalence.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(report)


if __name__ == '__main__':
    main()
