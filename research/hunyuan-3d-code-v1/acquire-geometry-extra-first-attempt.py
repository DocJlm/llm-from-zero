from fetch_primary import batch, save, read, C, R
import hashlib

selected = {
    'Hunyuan3D-1': ['svrm/ldm/modules/encoders/dinov2/layers/block_mod.py'],
    'Hunyuan3D-2.1': ['hy3dshape/hy3dshape/schedulers.py', 'hy3dshape/hy3dshape/models/autoencoders/volume_decoders.py'],
}
pins = {p['repo']: p['commit'] for p in read(R/'research/hunyuan-3d-primary-v1/repository-pins.json')}
targets, ids = [], []
for repo, names in selected.items():
    tree = {x['path']: x for x in read(R/'.references/hunyuan-3d-primary-v1'/repo/'tree.json')['tree']}
    for name in names:
        t = tree[name]
        targets.append((repo+'/'+name, f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{pins[repo]}/{name}'))
        ids.append({'path': (C/repo/name).relative_to(R).as_posix(), 'repo': repo, 'commit': pins[repo], 'source_path': name, 'git_blob': t['sha'], 'bytes': t['size']})
rows = batch(targets)
save('acquisition-geometry-extra-v1.json', rows)
save('geometry-extra-identities.json', ids)
assert all('error' not in r for r in rows)
for x in ids:
    b = (R/x['path']).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() == x['git_blob']
