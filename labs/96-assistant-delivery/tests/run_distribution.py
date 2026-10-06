"""New-venv wheel checks, real fresh CLI inputs, and a separate damaged wheel."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback
import zipfile


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def obj(kind, **fields):
    return dict(schema_version='lab96.v1', kind=kind, **fields)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--wheel', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); wheel = args.wheel.resolve(); out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    lab = Path(__file__).resolve().parents[1]; repo = lab.parents[1]
    original = sha(wheel.read_bytes()); commands = []
    report = dict(passed=False, real_models=0, commands=commands, wheel_sha256=original)
    environment = {k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH', 'PYTHONHOME')}
    environment['PYTHONUTF8'] = '1'

    def run(argv, cwd, expected=0):
        result = subprocess.run([str(a) for a in argv], cwd=cwd, env=environment, capture_output=True,
                                text=True, encoding='utf-8', errors='replace', timeout=180,
                                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        commands.append(dict(argv=[str(a) for a in argv], cwd=str(cwd), exit_code=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        write(out / 'commands.json', commands)
        print(Path(str(argv[0])).name, 'exit', result.returncode, flush=True)
        assert result.returncode == expected, result.stderr[-3000:] + result.stdout[-1500:]
        return result

    try:
        with zipfile.ZipFile(wheel) as archive:
            corpus = json.loads(archive.read('llm_study_assistant/data/course-pack.json'))
            app_schema = json.loads(archive.read('llm_study_assistant/schemas/app.schema.json'))
            manifest_raw = archive.read('llm_study_assistant/package-manifest.json')
        with tempfile.TemporaryDirectory(prefix='lab96-install-') as scratch:
            scratch = Path(scratch); cwd = scratch / 'reader'; cwd.mkdir()
            venv = scratch / 'clean-env'
            assert not cwd.is_relative_to(repo) and not repo.is_relative_to(cwd)
            run([sys.executable, '-m', 'venv', str(venv)], cwd)
            bindir = 'Scripts' if sys.platform == 'win32' else 'bin'
            python = venv / bindir / ('python.exe' if sys.platform == 'win32' else 'python')
            console = venv / bindir / ('llm-study.exe' if sys.platform == 'win32' else 'llm-study')
            run([python, '-m', 'pip', 'install', str(wheel)], cwd)
            identity = json.loads(run([python, '-I', '-B', '-c',
                "import json,sys,llm_study_assistant,importlib.metadata as m;print(json.dumps(dict(executable=sys.executable,prefix=sys.prefix,module=llm_study_assistant.__file__,sys_path=sys.path,dependencies={d.metadata['Name']:d.version for d in m.distributions()})))"], cwd).stdout)
            assert Path(identity['module']).is_relative_to(venv)
            assert not any(Path(path).is_relative_to(repo) for path in identity['sys_path'] if path)
            write(out / 'installed-environment.json', identity)
            # This probe lives outside the checkout. Audit hooks reject any
            # runtime file/directory access back into the source checkout.
            guard = cwd / 'guarded_cli.py'
            guard.write_text("import os,sys,runpy\nblocked=" + repr(str(repo.resolve())) + "\n"
                "def guard(event,args):\n"
                " if event in ('open','os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):\n"
                "  path=os.fsdecode(args[0]); absolute=os.path.normcase(os.path.abspath(path)); base=os.path.normcase(blocked)\n"
                "  if absolute==base or absolute.startswith(base+os.sep): raise RuntimeError('source_checkout_access_forbidden')\n"
                "sys.addaudithook(guard)\nrunpy.run_module('llm_study_assistant',run_name='__main__')\n", encoding='utf-8')
            workspace = cwd / 'my-study'

            def cli(*arguments, expected=0, interpreter=python, work=workspace):
                result = run([interpreter, '-I', '-B', guard, *arguments, '--workspace', work, '--json'], cwd, expected)
                return json.loads(result.stdout or result.stderr)

            before = cli('doctor'); assert before['status'] == 'ready' and before['workspace_present'] is False
            assert before['package_manifest_sha256'] == sha(manifest_raw)
            assert not workspace.exists()
            # Also execute the installed console-script entry point itself.
            entry_doctor = json.loads(run([console, 'doctor', '--workspace', workspace, '--json'], cwd).stdout)
            assert entry_doctor == before
            status = cli('init')
            task = cli('task', 'create', '--task-id', 'installed-task', '--title', '独立安装的新问题')
            question = '独立安装验证：记录没有次数这一项，可不可以直接记成零？'
            def all_queries(x):
                if isinstance(x, dict):
                    for key, value in x.items():
                        if key == 'query': yield value
                        yield from all_queries(value)
                elif isinstance(x, list):
                    for value in x: yield from all_queries(value)
            assert question not in {q for f in (lab / 'fixtures/core').glob('*.json') for q in all_queries(json.loads(f.read_bytes()))}
            view = cli('ask', '--task', task['task_id'], '--query', question)
            assert view['draft']['origin'] == 'extract' and view['check']['mechanical_pass']
            docs = {d['doc_id']:d for d in corpus['documents']}
            for evidence in view['packet']['evidence']:
                assert docs[evidence['doc_id']]['text'][evidence['start']:evidence['end']] == evidence['text']
            assert view['packet']['evidence']
            save = obj('save_note', operation_id='installed-save', task_id=task['task_id'], draft_id=view['draft']['draft_id'],
                       note_id='installed-note', expected_revision=0, title='缺记录与零', annotation='独立安装检查输入，不是模型生成评价。')
            save_file = cwd / 'save.json'; write(save_file, save)
            receipt = cli('note', 'save', '--input', save_file)
            assert receipt['outcome'] == 'committed'
            note = cli('note', 'show', '--note', 'installed-note')
            assert note['note']['revision'] == 1 and cli('operation', '--id', 'installed-save') == receipt
            assert cli('note', 'save', '--input', save_file) == receipt
            imported = obj('corpus_import', operation_id='installed-import', expected_index_sha256=status['index_sha256'],
                documents=[dict(doc_id='installed-new-card', collection_id='course', title='本次安装验证的新卡片',
                                text='WHEEL_CARD_OCT06仅为本次独立安装检查新写入的标记；读取旧笔记不重新生成答案。', course_path=None)])
            import_file = cwd / 'import.json'; write(import_file, imported)
            cli('corpus', 'import', '--input', import_file)
            fresh = cli('ask', '--task', task['task_id'], '--query', 'WHEEL_CARD_OCT06')
            assert [e['doc_id'] for e in fresh['packet']['evidence']] == ['installed-new-card']
            after = cli('doctor'); assert after['status'] == 'ready' and after['workspace_present']
            assert cli('operation', '--id', 'installed-save') == receipt
            # Validate reports with the intact archive's schema in this external
            # verifier; the damaged application's doctor never receives it.
            from jsonschema import Draft202012Validator
            checker = Draft202012Validator(dict(app_schema, **{'$ref':'#/$defs/DoctorReport'}))
            for value in [before, after]: checker.validate(value)
            # Regression for the first build's file-vs-canonical digest mismatch.
            # Only a disposable installed copy changes; restore before continuing.
            installed_manifest = Path(identity['module']).parent / 'package-manifest.json'
            assert installed_manifest.is_relative_to(venv)
            installed_bytes = installed_manifest.read_bytes()
            try:
                installed_manifest.write_text(json.dumps(json.loads(installed_bytes), indent=2) + '\n', encoding='utf-8')
                changed_encoding = cli('doctor', expected=1)
                assert 'package_integrity' in [c['code'] for c in changed_encoding['checks']]
                checker.validate(changed_encoding)
            finally:
                installed_manifest.write_bytes(installed_bytes)
            assert cli('doctor')['status'] == 'ready'
            write(out / 'manifest-encoding-control.json', dict(changed_encoding=changed_encoding, canonical_restored=True))
            write(out / 'reader-results.json', dict(question=question, supplied_by='author at acceptance time, not independent reader',
                  original_view=view, save_request=save, receipt=receipt, reopened_note=note, new_import=imported, fresh_view=fresh, doctor=after))

            broken_dir = out / 'missing-schema-copy'; broken_dir.mkdir()
            broken = broken_dir / wheel.name
            missing = 'llm_study_assistant/schemas/app.schema.json'
            with zipfile.ZipFile(wheel) as source, zipfile.ZipFile(broken, 'w', zipfile.ZIP_DEFLATED) as target:
                for item in source.infolist():
                    if item.filename != missing: target.writestr(item, source.read(item.filename))
            assert sha(wheel.read_bytes()) == original
            broken_venv = scratch / 'broken-env'
            run([sys.executable, '-m', 'venv', broken_venv], cwd)
            broken_python = broken_venv / bindir / ('python.exe' if sys.platform == 'win32' else 'python')
            run([broken_python, '-m', 'pip', 'install', broken], cwd)
            broken_work = cwd / 'never-created'
            failed = cli('doctor', expected=1, interpreter=broken_python, work=broken_work)
            assert failed['status'] == 'failed' and 'package_integrity' in [c['code'] for c in failed['checks']]
            checker.validate(failed)
            fail_init = cli('init', expected=1, interpreter=broken_python, work=broken_work)
            assert fail_init['error_code'] == 'package_integrity' and not broken_work.exists()
            assert sha(wheel.read_bytes()) == original
            write(out / 'damaged-copy.json', dict(removed=missing, original_wheel_unchanged=True,
                bad_copy_sha256=sha(broken.read_bytes()), doctor=failed, init=fail_init, source_fallback_allowed=False))
            report.update(passed=True, isolated_new_venvs=2, source_access_denied_by_audit_hook=True,
                P01='installed console/module doctor ready; archive/build checks are in build report',
                P02='actual new author question + save/reopen/receipt/source positions; not independent reader',
                P05='separate missing-schema wheel installed; doctor/init package_integrity; good wheel unchanged',
                package_manifest_sha256=sha(manifest_raw), installed_environment=identity,
                remaining_product_cases=['P03','P04','P06','P07','P08'], browser_run=False)
    except Exception:
        report['error'] = traceback.format_exc()
    write(out / 'report.json', report)
    print('DISTRIBUTION', report['passed'], flush=True)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
