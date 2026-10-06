"""Build in a new isolated staging directory, inspect the actual archives.

No upload, model request, or reader workspace modification. npm ci uses the
stage's own lock and node_modules. build's default flow creates wheel from sdist.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import traceback
import zipfile

LAB = Path(__file__).resolve().parents[1]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True, type=Path)
    args = p.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    commands = []
    environment = {k: v for k, v in os.environ.items() if k.upper() not in ('PYTHONPATH', 'PYTHONHOME')}
    report = dict(passed=False, uploaded=False, model_calls=0, commands=commands)

    def run(argv, cwd):
        result = subprocess.run(argv, cwd=cwd, env=environment, capture_output=True, text=True,
                                encoding='utf-8', errors='replace', timeout=240,
                                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        record = dict(argv=[str(a) for a in argv], cwd=str(cwd), exit_code=result.returncode,
                      stdout=result.stdout, stderr=result.stderr)
        commands.append(record); write(out / 'commands.json', commands)
        print(Path(str(argv[0])).name, 'exit', result.returncode, flush=True)
        assert result.returncode == 0, result.stderr[-4000:] + result.stdout[-2000:]
        return result

    try:
        with tempfile.TemporaryDirectory(prefix='lab96-release-') as scratch:
            stage = Path(scratch, 'source'); stage.mkdir()
            for source in LAB.iterdir():
                if source.name in ('src', 'ui', 'tests', 'scripts', 'fixtures'):
                    shutil.copytree(source, stage / source.name,
                                    ignore=shutil.ignore_patterns('node_modules', '__pycache__', '*.pyc'))
                elif source.is_file() and (source.suffix in ('.md', '.json', '.toml') or source.name == 'MANIFEST.in'):
                    shutil.copy2(source, stage / source.name)
            assert not (stage / 'ui/node_modules').exists()
            npm = ['cmd', '/d', '/c', 'npm'] if sys.platform == 'win32' else ['npm']
            run(['node', '--version'], stage)
            run([*npm, '--version'], stage)
            run([*npm, 'ci', '--no-audit', '--no-fund'], stage / 'ui')
            run([*npm, 'run', 'build'], stage / 'ui')
            package = stage / 'src/llm_study_assistant'
            entries = [dict(path=f.relative_to(package).as_posix(), bytes=f.stat().st_size, sha256=sha(f.read_bytes()))
                       for f in sorted(package.rglob('*')) if f.is_file() and f.name != 'package-manifest.json']
            version = tomllib.loads((stage / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
            manifest = dict(schema_version='lab96.package.v1', kind='package_manifest', package_version=version, files=entries)
            manifest_bytes = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
            (package / 'package-manifest.json').write_bytes(manifest_bytes)
            (out / 'package-manifest.json').write_bytes(manifest_bytes)
            # Default python-build creates sdist and then builds wheel FROM it.
            run([sys.executable, '-X', 'utf8', '-m', 'build', '--outdir', str(out)], stage)
            wheels, sources = list(out.glob('*.whl')), list(out.glob('*.tar.gz'))
            assert len(wheels) == len(sources) == 1
            expected = {e['path']: e for e in entries}
            archive_reports = []
            for archive in [sources[0], wheels[0]]:
                if archive.suffix == '.whl':
                    with zipfile.ZipFile(archive) as z:
                        members = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
                    prefix = 'llm_study_assistant/'
                    assert not any(n.startswith(('ui/', 'fixtures/', 'tests/')) for n in members)
                    metadata = next(raw.decode('utf-8') for name, raw in members.items() if name.endswith('.dist-info/METADATA'))
                    assert 'Requires-Python: >=3.12' in metadata and 'Requires-Dist: jsonschema==4.26.0' in metadata
                    report['wheel_metadata'] = metadata
                    entry_points = next(raw.decode('utf-8') for name, raw in members.items() if name.endswith('.dist-info/entry_points.txt'))
                    assert 'llm-study = llm_study_assistant.cli:main' in entry_points
                else:
                    with tarfile.open(archive, 'r:gz') as t:
                        members = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
                    top = next(iter(members)).split('/')[0] + '/'
                    prefix = top + 'src/llm_study_assistant/'
                    for name in ('ui/package-lock.json', 'ui/src/StudyAssistant.vue', 'scripts/build_release.py', 'pyproject.toml', 'MANIFEST.in', 'fixtures/product/p01.json'):
                        assert top + name in members, name
                bundled = {name[len(prefix):]: raw for name, raw in members.items() if name.startswith(prefix)}
                assert set(bundled) == set(expected) | {'package-manifest.json'}
                assert bundled['package-manifest.json'] == (package / 'package-manifest.json').read_bytes()
                for name, entry in expected.items():
                    assert len(bundled[name]) == entry['bytes'] and sha(bundled[name]) == entry['sha256']
                assert not any(any(part in name.split('/') for part in ('node_modules', '.references', '.venv', 'results', '__pycache__')) or name.endswith(('.sqlite3', '.pyc')) for name in members)
                archive_reports.append(dict(filename=archive.name, bytes=archive.stat().st_size, sha256=sha(archive.read_bytes()),
                    members=[dict(path=n, bytes=len(raw), sha256=sha(raw)) for n, raw in sorted(members.items())]))
            write(out / 'archives.json', archive_reports)
            report.update(passed=True, package_version=version, package_members=len(entries),
                          manifest_sha256=sha((package / 'package-manifest.json').read_bytes()), archives=[{k:v for k,v in a.items() if k!='members'} for a in archive_reports],
                          isolated_stage=True, wheel_built_from_sdist=True, installed=False)
    except Exception:
        report['error'] = traceback.format_exc()
    write(out / 'report.json', report)
    print('BUILD', report['passed'], flush=True)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
