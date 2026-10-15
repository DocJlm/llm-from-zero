"""Bounded source probes for 1606. No Trainer, model weights, GPU or API calls."""
import ast
import copy
import hashlib
import inspect
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'

import numpy as np
import torch
import transformers
from PIL import Image
from transformers import Qwen2TokenizerFast, Qwen2VLImageProcessor, Qwen2_5_VLProcessor
from transformers.models.qwen2_vl.video_processing_qwen2_vl import Qwen2VLVideoProcessor

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.references/datawhalechina/start-mllm/docs/chapter4/code'
PRIMARY = ROOT / '.references/multimodal-instruction/intake-v1'
OUTPUT = ROOT / 'research/instruction-datawhale-probe-v1'
PAGE = ROOT / 'labs/101-image-resolution/document-inputs-v1/P1.png'
OTHER = PAGE.with_name('P2.png')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def functions(path, names, namespace):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in nodes} == set(names)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), namespace)
    return {name: namespace[name] for name in names}


def main():
    assert not OUTPUT.exists()
    OUTPUT.mkdir()
    manifest = read(ROOT / 'research/manifests/datawhalechina--start-mllm.json')
    for item in manifest['files']:
        if item['path'].startswith('docs/chapter4/'):
            current = identity(ROOT / '.references/datawhalechina/start-mllm' / item['path'])
            assert current['bytes'] == item['bytes'] and current['sha256'] == item['sha256']
    assert transformers.__version__ == '4.57.3'
    installed = Path(inspect.getfile(Qwen2_5_VLProcessor))
    assert installed.read_bytes() == (PRIMARY / 'transformers/processing_qwen2_5_vl.py').read_bytes()
    namespace = dict(Path=Path, Image=Image, Any=Any, DATA_PATH=PAGE.with_name('spec.json'), MAX_SEQ_LEN=512)
    helpers = functions(SOURCE / 'prepare_dataset_manifest.py', ['validate_record', 'validate_sft_format'], namespace)
    helpers.update(functions(SOURCE / 'lora_finetune_minimal.py', ['format_for_qwen25vl', 'collate_fn'], namespace))
    checks, records = [], {}

    def check(name, actual, expected):
        checks.append(dict(name=name, passed=actual == expected, actual=actual, expected=expected))

    def message(role, text, image=None):
        parts = ([dict(type='image', image=str(image))] if image else []) + [dict(type='text', text=text)]
        return dict(role=role, content=parts)

    base = dict(id='authored-probe', image=str(PAGE), messages=[message('user', 'Read A1 VALUE.', PAGE), message('assistant', '18')])
    mismatch = copy.deepcopy(base)
    mismatch['messages'][0]['content'][0]['image'] = str(OTHER)
    middle_system = copy.deepcopy(base)
    middle_system['messages'].insert(1, message('system', 'Only report evidence.'))
    unfinished = copy.deepcopy(base)
    unfinished['messages'].append(message('user', 'What about A2?'))
    for name, fixture in [('V01-path-mismatch', mismatch), ('V02-middle-system', middle_system), ('V03-final-user', unfinished)]:
        result = helpers['validate_sft_format'](fixture, 1)
        records[name] = dict(input=fixture, actual_errors=result)
        check(name + '-accepted-by-source', result, [])

    system = copy.deepcopy(base)
    system['messages'].insert(0, message('system', 'Only report evidence.'))
    formatted = helpers['format_for_qwen25vl'](system)
    records['F01-system'] = dict(input=system, conversations=formatted['conversations'])
    check('F01-system-mapped-to-gpt', formatted['conversations'][0]['from'], 'gpt')
    formatted['image'].close()
    two = copy.deepcopy(base)
    two['messages'][0]['content'].insert(1, dict(type='image', image=str(OTHER)))
    formatted = helpers['format_for_qwen25vl'](two)
    records['F02-two-images'] = dict(input=two, conversations=formatted['conversations'],
                                   emitted_image_size=list(formatted['image'].size),
                                   emitted_pixel_sha256=hashlib.sha256(formatted['image'].tobytes()).hexdigest())
    with Image.open(PAGE) as original:
        check('F02-only-top-level-image-used', formatted['image'].tobytes(), original.convert('RGB').tobytes())
    # Keep large raw pixels out of the report; equality was checked on actual bytes.
    checks[-1]['actual'] = checks[-1]['expected'] = records['F02-two-images']['emitted_pixel_sha256']
    check('F02-image-references-dropped', any('<|image_pad|>' in c['value'] for c in formatted['conversations']), False)
    formatted['image'].close()
    text_only = dict(id='authored-text-only', image='', messages=[message('user', 'What is a label?'), message('assistant', 'A training target.')])
    try:
        helpers['format_for_qwen25vl'](text_only)
    except OSError as error:
        records['F03-text-only'] = dict(input=text_only, exception=type(error).__name__, message=str(error))
        check('F03-empty-image-resolves-to-directory-error', True, True)
    else:
        check('F03-empty-image-resolves-to-directory-error', False, True)

    metadata = PRIMARY / 'qwen25'
    tokenizer = Qwen2TokenizerFast.from_pretrained(metadata, local_files_only=True)
    image_processor = Qwen2VLImageProcessor.from_pretrained(metadata, local_files_only=True, min_pixels=3136, max_pixels=50176)
    template = read(metadata / 'chat_template.json')['chat_template']
    processor = Qwen2_5_VLProcessor(image_processor=image_processor, tokenizer=tokenizer,
                                  video_processor=Qwen2VLVideoProcessor(), chat_template=template)
    loaded = helpers['format_for_qwen25vl'](base)
    loaded['conversations'].extend([dict(**{'from': 'human', 'value': 'FOLLOW_UP_USER_ONLY'}),
                                    dict(**{'from': 'gpt', 'value': '43'})])

    def capture(name, item):
        result = helpers['collate_fn']([item], processor, 'cpu')
        arrays = {k: value.detach().cpu().numpy() for k, value in result.items() if isinstance(value, torch.Tensor)}
        np.savez_compressed(OUTPUT / (name + '.npz'), **arrays)
        ids, labels = result['input_ids'][0], result['labels'][0]
        image_mask = ids == processor.image_token_id
        decoded = tokenizer.decode(labels[labels != -100].tolist(), skip_special_tokens=False)
        row = dict(conversations=item['conversations'], input_ids=ids.tolist(), labels=labels.tolist(),
                   image_tokens=int(image_mask.sum()), grid=result['image_grid_thw'].tolist(),
                   expected_visual_positions=int(result['image_grid_thw'].prod(-1).sum() // image_processor.merge_size**2),
                   supervised_image_tokens=int((image_mask & (labels != -100)).sum()),
                   target_count=int((labels != -100).sum()), decoded_targets=decoded,
                   arrays=identity(OUTPUT / (name + '.npz')))
        records[name] = row
        return row

    plain = capture('C01-plain-prefix', loaded)
    check('C01-no-visual-token-despite-processed-image', [plain['image_tokens'], plain['expected_visual_positions'] > 0], [0, True])
    check('C01-user-followup-in-targets', 'FOLLOW_UP_USER_ONLY' in plain['decoded_targets'], True)
    check('C01-assistant-header-in-targets', 'Assistant:' in plain['decoded_targets'], True)
    with_marker = dict(image=loaded['image'], conversations=copy.deepcopy(loaded['conversations']))
    with_marker['conversations'][0]['value'] = '<|vision_start|><|image_pad|><|vision_end|>\n' + with_marker['conversations'][0]['value']
    marker = capture('C02-marker-only-change', with_marker)
    check('C02-real-placeholder-expanded', marker['image_tokens'], marker['expected_visual_positions'])
    check('C02-pure-tokenizer-prefix-leaks-visual-targets', marker['supervised_image_tokens'] > 0, True)
    long_prompt = dict(image=loaded['image'], conversations=[{'from': 'human', 'value': 'abc ' * 600}, {'from': 'gpt', 'value': '18'}])
    truncated = capture('C03-truncated-answer', long_prompt)
    check('C03-all-ignored-labels-returned-without-rejection', [len(truncated['input_ids']), truncated['target_count']], [512, 0])

    # Positive processor reference: preserve structured roles and insert actual image markers.
    correct_text = processor.apply_chat_template(base['messages'], tokenize=False, add_generation_prompt=False)
    correct = processor(text=[correct_text], images=[loaded['image']], padding=True, return_tensors='pt')
    actual_visual = int((correct['input_ids'] == processor.image_token_id).sum())
    expected_visual = int(correct['image_grid_thw'].prod(-1).sum() // image_processor.merge_size**2)
    records['C04-template-reference'] = dict(rendered=correct_text, input_ids=correct['input_ids'][0].tolist(),
                                           image_tokens=actual_visual, expected_visual_positions=expected_visual)
    check('C04-template-reference-visual-count-agrees', actual_visual, expected_visual)
    check('C04-template-reference-keeps-roles', all(s in correct_text for s in ['<|im_start|>user', '<|im_start|>assistant']), True)
    loaded['image'].close()

    sources = [identity(SOURCE / name) for name in ['prepare_dataset_manifest.py', 'lora_finetune_minimal.py']]
    sources += [identity(PAGE), identity(OTHER), identity(PRIMARY / 'transformers/processing_qwen2_5_vl.py')]
    payload = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='passed' if all(c['passed'] for c in checks) else 'failed',
                   checks=checks, records=records, sources=sources,
                   runtime=dict(torch=torch.__version__, transformers=transformers.__version__, device='cpu',
                                model='Qwen/Qwen2.5-VL-3B-Instruct', revision='66285546d2b821cf421d4f5eb2576359d3770cd3',
                                image_min_pixels=3136, image_max_pixels=50176, max_sequence=512),
                   source_execution='Only four selected functions extracted from the fixed AST; module imports/main/Trainer/PEFT/model-loading never executed.',
                   boundary='Original authored page inputs; real fixed tokenizer/processor. C02 changes only the first user value to expose prefix mismatch. No model forward, training, GPU, dataset benchmark or upstream full-script run.')
    (OUTPUT / 'report.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(status=payload['status'], checks=len(checks), report=identity(OUTPUT / 'report.json'))))
    if payload['status'] != 'passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
