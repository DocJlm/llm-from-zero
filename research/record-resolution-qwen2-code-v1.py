"""Record explicit human/agent reading evidence; file counts do not infer reading."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'research/manifests/multimodal-resolution-qwen2-vl-code-v1.json'
LEDGER = 'research/reading/multimodal-resolution-qwen2-vl-code-v1-ledger.json'
RUNTIME = 'research/manifests/multimodal-resolution-runtime-v1.json'


def identity(relative):
    path = ROOT / relative
    data = path.read_bytes()
    return dict(path=relative, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def save(relative, data):
    path = ROOT / relative
    assert not path.exists(), f'Preserve existing record: {relative}'
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    manifest = json.loads((ROOT / MANIFEST).read_text(encoding='utf-8'))
    # Explicit annotations from the actual tool reads, not generated from source text.
    specs = {
        ('model_files', 'LICENSE'): ('acquired_not_full_read', [], [],
            'Original license retained; README/header declarations observed, not the entire license.'),
        ('model_files', 'README.md'): ('full_text_and_code_read', [[1, 500]],
            ['26f505:1-260', 'a13d65:261-500'],
            'External images not viewed. OCRBench794/MTVQA20.0 differ from report809/18.1; mixed-batch example repeats messages1; resolution comments are swapped; limitations include no audio.'),
        ('model_files', 'chat_template.json'): ('full_text_read', [[1, 3]], ['efbc24'],
            'Default system and role delimiters; optional Picture numbering; vision boundary markers; no generation blocks. Assistant mask not executed.'),
        ('model_files', 'config.json'): ('full_text_read', [[1, 52]], ['efbc24'],
            '2B text hidden1536/layers28/heads12/KV2; vision hidden1536/embed1280/depth32; mrope sections16,24,24; no weights loaded.'),
        ('model_files', 'generation_config.json'): ('full_text_read', [[1, 15]], ['efbc24'],
            'Sampling=true, top_k1, temperature0.01, top_p0.001; future protocol must explicitly record decoding.'),
        ('model_files', 'preprocessor_config.json'): ('full_text_read', [[1, 19]], ['efbc24'],
            'Saved bounds3136/12845056 differ from empty class; patch14, temporal2, spatialmerge2 and CLIP normalization.'),
        ('model_files', 'tokenizer_config.json'): ('full_text_read', [[1, 129]], ['efbc24'],
            'Special image/video/start/end IDs and template; padding/tokenizer metadata are not training loss labels.'),
        ('model_files', 'merges.txt'): ('machine_consumed_not_full_read', [], [],
            'Loaded by local tokenizer; reading the loader does not count as reading151387 merge-table lines.'),
        ('model_files', 'tokenizer.json'): ('machine_consumed_not_full_read', [], [],
            'Local fast-tokenizer artifact consumed in the probe; no full303192-line reading claim.'),
        ('model_files', 'vocab.json'): ('machine_consumed_not_full_read', [], [],
            'Tokenizer vocabulary data consumed; one very long physical line is not one short readable unit.'),
        ('model_files', 'model.safetensors.index.json'): ('acquired_not_read', [], [],
            'Shard index only; no pretrained tensor shards acquired or executed.'),
        ('code_files', 'src/transformers/models/qwen2_vl/configuration_qwen2_vl.py'):
            ('full_text_read', [[1, 351]], ['same functions.exec as4144cd: separate complete configuration output'],
             'Old flat text config migrates to nested text_config; historical mrope type compatibility retains sections; defaults differ from saved checkpoint.'),
        ('code_files', 'src/transformers/models/qwen2_vl/image_processing_qwen2_vl.py'):
            ('full_text_read', [[1, 518]], ['df30ba:1-150', '3ce941:151-518'],
             'Read exact installed copy. factor=patch*spatialmerge; ties-to-even; size overwritten in constructor; short-side clamp can exceed max; coordinate/temporal duplication and patch order examined.'),
        ('code_files', 'src/transformers/models/qwen2_vl/image_processing_qwen2_vl_fast.py'):
            ('acquired_not_read', [], [],
             'Installed bytes match fixed source but fast image processing not read or executed.'),
        ('code_files', 'src/transformers/models/qwen2_vl/modeling_qwen2_vl.py'):
            ('full_text_read', [[1, 1605]],
             ['4144cd:1-375 visible before combined-output truncation', 'b352cf:376-898 repair',
              '6d7740:899-1244', 'a53679:1245-1605'],
             'PatchMerger normalizes before concatenation; per-image visual attention boundaries; placeholder element-count guard; 3axis positions and padding-aware delta; mrope list repetition; generation/beam paths read but not run.'),
        ('code_files', 'src/transformers/models/qwen2_vl/processing_qwen2_vl.py'):
            ('full_text_read', [[1, 255]], ['500045'],
             'Grid product divided by merge squared; internal placeholder replacement can convert literal placeholder; image type IDs are not labels; token-count check is not image-cardinality check.'),
        ('code_files', 'src/transformers/models/qwen2_vl/video_processing_qwen2_vl.py'):
            ('partial_text_read', [[1, 160]], ['f52faa:1-160'],
             'Constructor/resize setup read; lines161-306 not read. Constructor used, no video sampling, decoding or preprocessing executed.'),
        ('code_files', 'src/transformers/models/qwen2/tokenization_qwen2_fast.py'):
            ('full_text_read', [[1, 137]], ['30eb7d'],
             'Fast-tokenizer wrapper/defaults read, not the Rust tokenizer engine or vocabulary contents. Auto use_fast=False selects slow tokenizer, so fast selected explicitly.'),
        ('code_files', 'docs/source/en/model_doc/qwen2_vl.md'):
            ('partial_text_read', [[189, 209]], ['d7ac0d:189-209'],
             'This fixed documentation attributes factor28 to temporal2; actual implementation uses spatial merge2. Remaining local document not claimed full-read.'),
        ('code_files', 'LICENSE'): ('acquired_not_full_read', [], [],
            'Original library license preserved; code headers observed, whole license not read.'),
    }
    records = []
    for group in ('model_files', 'code_files'):
        for source in manifest[group]:
            status, ranges, evidence, observation = specs[(group, source['name'])]
            current = identity(source['identity']['path'])
            assert current == source['identity']
            line_count = len((ROOT / current['path']).read_text(encoding='utf-8').splitlines())
            record = dict(group=group, name=source['name'], identity=current,
                          url=source['url'], total_lines=line_count, reading_status=status,
                          read_line_ranges=ranges, tool_evidence=evidence, observation=observation)
            if 'installed_identity' in source:
                assert identity(source['installed_identity']['path']) == source['installed_identity']
                record['installed_identity'] = source['installed_identity']
                record['installed_exact_match'] = source['installed_exact_match']
            if status.startswith('full_'):
                assert ranges == [[1, line_count]], (source['name'], line_count, ranges)
            records.append(record)
    helper = '.references/multimodal-connector/source-v1/installed/processing_utils.py'
    helper_upstream = '.references/multimodal-connector/source-v1/upstream/processing_utils.py'
    assert (ROOT / helper).read_bytes() == (ROOT / helper_upstream).read_bytes()
    save(LEDGER, dict(
        created_utc=datetime.now(timezone.utc).isoformat(),
        scope='1605 adopted Qwen2-VL image path; source preparation, not whole-library audit or Lab101 acceptance',
        source_manifest=identity(MANIFEST), acquisition_status_preserved=True,
        model_revision=manifest['model_revision'], transformers_commit=manifest['transformers_commit'],
        records=records,
        reused_partial_helpers=[dict(identity=identity(helper), upstream_identity=identity(helper_upstream),
            parent_manifest=identity('research/manifests/multimodal-connector-source-v1.json'),
            total_lines=len((ROOT / helper).read_text(encoding='utf-8').splitlines()),
            reading_status='partial_text_read', read_line_ranges=[[484, 556], [1760, 1775]],
            tool_evidence=['26f505'],
            observation='Constructor component checks and raw-text versus tokenized special-token count only. Earlier snapshot reused; no new unique full-file reading. Tool attempted beyond1782 and printed empty lines; these are not source lines.')],
        web_reading=[dict(url='https://huggingface.co/docs/transformers/v4.57.3/model_doc/qwen2_vl',
            tool_evidence='web turn688view0', read_tool_lines=[111,322], status='partial_rendered_text_read',
            observation='Versioned documentation excerpt; factor28 explanation conflicts with adopted code; mixed-batch snippet has ipnuts/inputs typo.'),
            dict(url='https://pytorch.org/get-started/previous-versions/',
                 tool_evidence='web turn689search0', status='targeted_version_entry_read',
                 observation='2.9.1 CPU install entry pairs torchvision0.24.1; not the entire page.' )],
        retrieval_note='Context7 targeted query had no matching documentation; fixed official source/versioned docs used instead.',
        probe_report=identity('research/resolution-qwen2-processor-probe-v1/report.json'),
        notes=identity('research/reading/multimodal-resolution-qwen2-vl-code-v1.md'),
        limits=dict(datawhale_new_unique_full_reads=0, pretrained_model_executed=False,
                    random_tiny_visual_model_executed=True, llm_generation_executed=False,
                    video_processed=False, lab101_created=False, independent_review=False)))

    pip_path = '.references/multimodal-resolution/runtime-v1/pip-install.json'
    pip_report = json.loads((ROOT / pip_path).read_text(encoding='utf-8'))
    assert len(pip_report['install']) == 1
    package = pip_report['install'][0]
    assert package['metadata']['name'] == 'torchvision'
    assert package['metadata']['version'] == '0.24.1+cpu'
    report = json.loads((ROOT / 'research/resolution-qwen2-processor-probe-v1/report.json').read_text(encoding='utf-8'))
    dense = ROOT / '.venv-dense/Lib/site-packages'
    assert not (dense / 'torchvision').exists()
    assert not list(dense.glob('torchvision-*.dist-info'))
    save(RUNTIME, dict(
        created_utc=datetime.now(timezone.utc).isoformat(),
        original_failure=dict(tool_evidence=['c43244','56022','bf033a'],
            exception_type='ImportError', message_excerpt='AutoVideoProcessor requires the Torchvision library',
            caught_for_inspection=True, status='not_successful_initialization'),
        environment='.venv-resolution', base_dependencies='.venv-dense/Lib/site-packages',
        environment_policy='New venv uses a .pth to read existing dependencies; only torchvision added locally, parent environment not modified. Recreate rather than copy this absolute-path environment on another machine.',
        creation_evidence=['9647b1','57834','7aa106'],
        successful_initialization_evidence=['a385e1'],
        install_evidence=['e40e18','14850','c9cad1'],
        install_command='.venv-resolution/Scripts/python.exe -m pip install --no-deps --disable-pip-version-check --index-url https://download.pytorch.org/whl/cpu torchvision==0.24.1+cpu --report .references/multimodal-resolution/runtime-v1/pip-install.json',
        installed_package=dict(name=package['metadata']['name'],version=package['metadata']['version'],
            wheel=package['download_info'], hash_provenance='pip archive verification; wheel not retained for separate rehash'),
        pip_report=identity(pip_path),
        environment_files=[identity('.venv-resolution/pyvenv.cfg'),
            identity('.venv-resolution/Lib/site-packages/dense-readonly-dependencies.pth')],
        actual_probe_runtime=report['observations']['runtime'],
        parent_torchvision_absent=True, parent_absence_evidence=['d64ab2','ec399b','this record script'],
        source_exact_matches=[r['installed_identity'] for r in manifest['code_files'] if 'installed_identity' in r],
        scope='CPU preflight only; no GPU wheel, no torch reinstall, no audio package, no pretrained weights',
        recorder=identity('research/record-resolution-qwen2-code-v1.py')))
    print(json.dumps(dict(ledger=identity(LEDGER), runtime=identity(RUNTIME)), ensure_ascii=False))


if __name__ == '__main__':
    main()
