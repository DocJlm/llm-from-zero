"""Update only reader status documentation; preserve the original scientific bundle."""
from pathlib import Path, PurePosixPath
import hashlib, json, os, shutil, subprocess, tempfile, traceback, zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/part17-projects-review-v1/package-v2'
OUT.mkdir(exist_ok=False)
(OUT / Path(__file__).name).write_bytes(Path(__file__).read_bytes())
PUBLIC = ROOT / 'docs/public/labs/121-small-lm-project'
OLD = PUBLIC / 'small-lm-project-v1.zip'
NEW = PUBLIC / 'small-lm-project-v2.zip'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
original = OLD.read_bytes()
with zipfile.ZipFile(OLD) as z:
    payload = {name: z.read(name) for name in z.namelist()}
assert len(payload) == 239
old_payload = payload.copy()
manifest = json.loads(payload['MANIFEST.json'])
for row in manifest['files']:
    assert len(payload[row['path']]) == row['bytes'] and sha(payload[row['path']]) == row['sha256']
assert set(payload) == {r['path'] for r in manifest['files']} | {'MANIFEST.json'}
readme = 'labs/121-small-lm-project/README.md'
payload[readme] = (ROOT / readme).read_bytes()
payload['START.txt'] = ('v2只更新README的当前交付状态及本说明/清单。原v1中的程序、材料、检查点、运行结果、报告和许可文件逐字节保留；不表示重新训练或扩展科学结论。v1包继续保留作历史快照。\n\n'.encode() + payload['START.txt'])
manifest['schema'] = 'lab121-reader-package-v2'
manifest['previous_archive'] = {'name': OLD.name, 'bytes': len(original), 'sha256': sha(original)}
manifest['change_scope'] = 'README status and START; all scientific files and licenses retain v1 bytes'
for row in manifest['files']:
    b = payload[row['path']]
    row['bytes'], row['sha256'] = len(b), sha(b)
payload['MANIFEST.json'] = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode()
changed = [name for name in payload if payload[name] != old_payload[name]]
assert set(changed) == {readme, 'START.txt', 'MANIFEST.json'}
with zipfile.ZipFile(NEW, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name, b in sorted(payload.items()):
        z.writestr(name, b)
assert OLD.read_bytes() == original
checksum = PUBLIC / 'SHA256SUMS.txt'
before_checksum = checksum.read_bytes()
assert NEW.name.encode() not in before_checksum
checksum.write_bytes(before_checksum + (sha(NEW.read_bytes()) + '  ' + NEW.name + '\n').encode())

temp_parent = Path(tempfile.gettempdir()).resolve()
work = Path(tempfile.mkdtemp(prefix='lab121-status-v2-')).resolve()
assert work.parent == temp_parent and work != ROOT and not ROOT.is_relative_to(work)
commands = []
try:
    with zipfile.ZipFile(NEW) as z:
        for name in z.namelist():
            p = PurePosixPath(name)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name
            assert (work / name).resolve().is_relative_to(work)
            assert ((z.getinfo(name).external_attr >> 16) & 0o170000) != 0o120000
        z.extractall(work)
    for name, b in payload.items():
        assert (work / name).read_bytes() == b
    lab = work / 'labs/121-small-lm-project'
    py = ROOT / '.venv-resolution/Scripts/python.exe'
    for key, arguments in [
        ('prepare', [lab/'prepare_v1.py', '--index', lab/'data/author-v1/records.jsonl', '--output', lab/'results/reader-status-v2-data']),
        ('independent', [lab/'verify_prepared_v1.py', '--index', lab/'data/author-v1/records.jsonl', '--prepared', lab/'results/reader-status-v2-data', '--output', lab/'results/reader-status-v2-audit.json'])
    ]:
        args = [str(py), '-I', '-B', '-X', 'utf8', *map(str, arguments)]
        env = os.environ.copy(); env.pop('PYTHONPATH', None)
        r = subprocess.run(args, cwd=work, env=env, capture_output=True)
        (OUT / (key + '.stdout')).write_bytes(r.stdout)
        (OUT / (key + '.stderr')).write_bytes(r.stderr)
        commands.append(dict(name=key, argv=args, cwd=str(work), exit_code=r.returncode))
        assert r.returncode == 0, (key, r.stderr[-2000:])
    reference = lab / 'results/data-stage-v2/prepared'
    fresh = lab / 'results/reader-status-v2-data'
    refs = {p.name: p.read_bytes() for p in reference.iterdir() if p.is_file()}
    assert len(refs) == 15
    assert refs == {p.name: p.read_bytes() for p in fresh.iterdir() if p.is_file()}
    assert all((work / name).read_bytes() == b for name, b in payload.items())
    assert OLD.read_bytes() == original
except Exception:
    (OUT/'failure.json').write_text(json.dumps(dict(traceback=traceback.format_exc(), retained_temp=str(work), commands=commands), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    raise
else:
    assert work.resolve() == work and work.parent == temp_parent and work.name.startswith('lab121-status-v2-')
    assert work != temp_parent and not ROOT.is_relative_to(work)
    shutil.rmtree(work)
    assert not work.exists()
    result = dict(passed=True, archive=NEW.relative_to(ROOT).as_posix(), bytes=NEW.stat().st_size,
        sha256=sha(NEW.read_bytes()), members=len(payload), changed_members=changed, unchanged_members=len(payload)-len(changed),
        previous_archive_unchanged=True, previous_sha256=sha(original), commands=commands,
        reference_prepared_files_reconstructed=15, original_bundle_files_unchanged_after_cli=True,
        temp_cleaned=True, model_calls=0, training_updates=0, generation_replay=False,
        scope='fresh external extraction, byte comparison to v1, two standard-library data CLIs; not new browser or full training acceptance')
    (OUT/'validation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['passed','members','bytes','sha256','unchanged_members','model_calls']}))
