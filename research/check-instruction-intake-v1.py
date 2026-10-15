"""Record actual reading ranges and verify saved 1606 intake evidence, without rerunning probes."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/multimodal-instruction/intake-v1'
LEDGER = ROOT / 'research/reading/multimodal-instruction-intake-v1-ledger.json'
REPORT = ROOT / 'research/instruction-intake-acceptance-v1.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not LEDGER.exists() and not REPORT.exists()
    files, checks = {}, []

    def note(path):
        row = identity(path)
        files[row['path']] = row
        return row

    def same(row):
        item = note(ROOT / row['path'])
        assert (item['bytes'], item['sha256']) == (row['bytes'], row['sha256']), row['path']

    def check(name, detail):
        checks.append(dict(name=name, passed=True, detail=detail))

    dw_manifest = read(ROOT / 'research/manifests/datawhalechina--start-mllm.json')
    selected = [row for row in dw_manifest['files'] if row['path'].startswith('docs/chapter4/')]
    assert len(selected) == 7
    for row in selected:
        actual = note(ROOT / '.references/datawhalechina/start-mllm' / row['path'])
        assert (actual['bytes'], actual['sha256']) == (row['bytes'], row['sha256'])
    check('seven_original_tutorial_files_equal_fixed_manifest', 7)

    manifest_path = ROOT / 'research/manifests/multimodal-instruction-intake-v1.json'
    intake = read(manifest_path)
    note(manifest_path)
    for row in intake['records']:
        same(row['identity'])
        assert row['http_status'] == 200
    for row in intake['metadata']:
        same(row)
    same(intake['script'])
    assert len(intake['records']) == 13 and intake['model_weights_downloaded'] == 0 and intake['dataset_rows_downloaded'] == 0
    check('primary_metadata_and_small_files_unchanged', dict(metadata=3, files=13, bytes=11594368))

    entries = []
    dw_specs = [
        ('docs/chapter4/第四章 数据、训练与微调.md', 408, 'article', ['b90a31', 'e64e4c', '7c5fb9'],
         'Full text, JSON/code/tables/details and five exercises; schema consistency is distinct from factual support and split independence.'),
        ('docs/chapter4/code/prepare_dataset_manifest.py', 187, 'code', ['7c5fb9', '3a81b9'],
         'Role/shape validation does not compare top-level and message image paths, and accepts a final user turn.'),
        ('docs/chapter4/code/lora_finetune_minimal.py', 278, 'code', ['3a81b9', '369d16'],
         'One top-level image, system mapped to gpt, hand-made role text, first-answer prefix masking and no zero-target rejection.'),
        ('docs/chapter4/code/create_placeholder_images.py', 41, 'code', ['369d16'],
         'Standard-library PNG writer creates solid rectangles only; those pixels cannot support receipt/chart labels.'),
        ('docs/chapter4/code/sample_multimodal_sft.jsonl', 10, 'data', ['369d16'],
         'Ten formatting examples include history, system and text-only; empty image must not become the dataset directory.'),
        ('docs/chapter4/code/requirements.txt', 6, 'configuration', ['369d16'],
         'Six unpinned packages; not proof of exact library compatibility or a reproducible training environment.'),
        ('docs/chapter4/code/images/README.md', 9, 'support', ['369d16'],
         'Placeholder generation establishes file existence only; support note is not a separate course article.'),
    ]
    for path, lines, kind, evidence, observation in dw_specs:
        file = ROOT / '.references/datawhalechina/start-mllm' / path
        assert len(file.read_text(encoding='utf-8').splitlines()) == lines
        entries.append(dict(repository='datawhalechina/start-mllm', revision=dw_manifest['commit'],
                            identity=note(file), kind=kind, status='reread_full_selected_file', ranges=[[1, lines]],
                            evidence=evidence, observation=observation, new_unique_source=False))
    new_specs = [
        ('cauldron/README.md', [[1105, 1211], [1798, 1815]], 'partial_read', ['8349a4'],
         'Image list precedes turns; per-dataset licensing and limited three-benchmark image decontamination do not prove universal reuse or leak freedom.'),
        ('obelics/README.md', [[1, 53]], 'full_selected_file', ['912406'],
         'Pipeline entrypoints only: DOM extraction, filtering and line deduplication. Paper and linked algorithms remain unread.'),
        ('qwen25/README.md', [[1, 18], [98, 239]], 'partial_read', ['912406', '3b3384'],
         'Single/multiple image examples first apply actual chat template. Video, benchmarks and most of card not read.'),
        ('qwen25/LICENSE', [[1, 54]], 'full_selected_file', ['8349a4'],
         'This 3B material has the Qwen Research License, separate from Transformers source license; no weights redistributed.'),
        ('qwen25/preprocessor_config.json', None, 'full_selected_file', ['968e0e'],
         'Patch14, temporal2, merge2; saved min3136/max12845056 differs from the probe maximum50176.'),
        ('qwen25/chat_template.json', None, 'full_selected_file', ['968e0e'],
         'Image items insert vision/image markers; no generation block. Template alone is not proof of assistant-label correctness.'),
        ('transformers/processing_qwen2_5_vl.py', [[1, 278]], 'full_selected_file', ['968e0e', '9433fd'],
         'Image placeholders expand by grid product/merge squared before tokenization. No placeholder can still leave image arrays in returned BatchFeature.'),
    ]
    for path, ranges, status, evidence, observation in new_specs:
        file = BASE / path
        lines = len(file.read_text(encoding='utf-8').splitlines())
        if ranges is None:
            ranges = [[1, lines]]
        assert all(1 <= first <= last <= lines for first, last in ranges)
        entries.append(dict(identity=note(file), kind='primary_source', status=status, ranges=ranges,
                            total_lines=lines, evidence=evidence, observation=observation))

    probe_path = ROOT / 'research/instruction-datawhale-probe-v1/report.json'
    probe = read(probe_path)
    note(probe_path)
    assert probe['status'] == 'passed' and len(probe['checks']) == 15 and all(row['passed'] for row in probe['checks'])
    assert probe['runtime']['revision'] == intake['qwen25_revision']
    for row in probe['sources']:
        same(row)
    arrays = 0
    for key, row in probe['records'].items():
        if 'arrays' not in row:
            continue
        same(row['arrays'])
        with np.load(ROOT / row['arrays']['path'], allow_pickle=False) as data:
            assert data['input_ids'][0].tolist() == row['input_ids']
            assert data['labels'][0].tolist() == row['labels']
            assert data['image_grid_thw'].tolist() == row['grid']
            assert int((data['labels'] != -100).sum()) == row['target_count']
        arrays += 1
    assert arrays == 3
    assert probe['records']['C01-plain-prefix']['image_tokens'] == 0
    assert probe['records']['C02-marker-only-change']['supervised_image_tokens'] == 52
    assert probe['records']['C03-truncated-answer']['target_count'] == 0
    check('bounded_probe_saved_arrays_and_all_observations', dict(checks=15, arrays=3, meaning='Expected source limitations reproduced, not upstream training validation.'))

    frozen = 0
    for path in ['labs/101-image-resolution/input-freeze.json', 'labs/101-image-resolution/model-inputs-v1/freeze.json',
                 'labs/101-image-resolution/document-inputs-v1/freeze.json']:
        note(ROOT / path)
        for row in read(ROOT / path)['files']:
            same(row)
            frozen += 1
    assert frozen == 30
    check('existing_lab101_frozen_inputs_unchanged', frozen)

    scripts = ['research/acquire-multimodal-instruction-intake-v1.py', 'research/probe-instruction-datawhale-v1.py',
               'research/check-instruction-intake-v1.py']
    for rel in scripts:
        path = ROOT / rel
        ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
        note(path)
    for rel in ['research/reading/multimodal-instruction-datawhale-v1.md',
                'research/reading/multimodal-instruction-primary-v1.md',
                'research/reading/multimodal-instruction-intake-design-v1.md',
                'research/instruction-datawhale-probe-v1.log', 'research/instruction-datawhale-probe-v1-recovery.log']:
        note(ROOT / rel)
    assert not (ROOT / 'labs/102-multimodal-instruction').exists()
    assert not (ROOT / 'docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md').exists()
    check('three_author_scripts_syntax_and_explicit_incomplete_deliverables', dict(scripts=3, lab102_created=False, chapter1606_created=False))

    ledger = dict(created_utc=datetime.now(timezone.utc).isoformat(), reader='root', status='intake_and_bounded_probes_only',
                  entries=entries, new_unique_Datawhale_full_reads=0,
                  reread_Datawhale=dict(article=1, code=3, data_configuration_support=3),
                  prior_records=['research/reading/systems-batch09-mllm01.jsonl', 'research/reading/systems-batch09-mllm-code.jsonl',
                                 'research/reading/systems-batch09-mllm-config.jsonl'],
                  uncompleted=['OBELICS paper and adopted algorithms', 'visual preference source', 'final lab inputs and expected cases',
                               'Lab102 implementation/protocol', '1606 formal chapter and site verification', 'independent review'],
                  execution=dict(processor_only=True, model_weights=False, model_forward=False, GPU=False, upstream_full_script=False),
                  probe=identity(probe_path), scope='No page counts inferred from downloads; ranges record actual reading, not metadata acquisition.')
    LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    note(LEDGER)
    payload = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='passed', checks=checks, files=list(files.values()),
                   reading_entries=len(entries), boundary='Evidence acceptance, not chapter/Lab102/site/whole-book completion. No new source/model execution here.')
    REPORT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(status='passed', checks=len(checks), files=len(files), ledger=identity(LEDGER), report=identity(REPORT))))


if __name__ == '__main__':
    main()
