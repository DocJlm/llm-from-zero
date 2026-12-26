"""Check declared original and current files. Static evidence only, no upstream code execution."""
from hashlib import sha1,sha256
import json
from pathlib import Path

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
SOURCE=ROOT/'.references/datawhalechina/easy-vibe'
MAN=ROOT/'research/manifests/datawhalechina--easy-vibe.json'
IMPORT=ROOT/'research/easy-vibe-import.json'
NOTICE=ROOT/'THIRD_PARTY_NOTICES.md'
TARGET='docs/.vitepress/theme/Layout.vue'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def run():
    m=json.loads(MAN.read_bytes())
    declared=json.loads(IMPORT.read_bytes())
    assert m['repository']=='datawhalechina/easy-vibe'
    assert declared['repository']=='https://github.com/'+m['repository']
    assert declared['commit']==m['commit']=='130e9b75b28b524e8cc74e615fd9733a4e2b330d'
    rows={a['path']:a for a in m['files']}
    def check(name):
        assert '..' not in Path(name).parts and not Path(name).is_absolute()
        p=SOURCE/name
        raw=p.read_bytes()
        record=rows[name]
        assert record['bytes']==len(raw)
        assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==record['blob_sha']
        assert digest(p)==record['sha256']
        return raw.decode('utf-8-sig')
    license_id=json.loads(check('package.json'))['license']
    assert license_id==declared['license']=='CC-BY-NC-SA-4.0'
    assert 'creativecommons.org/licenses/by-nc-sa/4.0' in check('README.md')
    assert digest(ROOT/'docs/public/notices/THIRD_PARTY_NOTICES.txt')==digest(NOTICE)
    notice=NOTICE.read_text('utf8')
    assert declared['commit'] in notice and 'research/easy-vibe-import.json' in notice
    results=[]
    for rec in declared['files']:
        src,dst=rec['source'],rec['destination']
        text=check(src)
        assert rows[src]['sha256']==rec['original_sha256']
        assert dst.startswith('docs/.vitepress/theme/') and '..' not in Path(dst).parts
        f=ROOT/dst
        assert f.is_file()
        results.append(dict(source=src,sourceLines=len(text.splitlines()),original=rows[src]['sha256'],
                            destination=dst,current=digest(f)))
        if src==TARGET:
            assert dst==src and len(text.splitlines())==1054
            assert ROOT/rec['reading']==SELF.with_suffix('.md')
            target=f.read_text('utf8')
            for var in ('--ev-doc-font-size','--ev-doc-line-height'):
                assert var in text and var in target
            assert "from 'vitepress/theme'" in text and "from 'vitepress/theme'" in target
            assert 'llm0-reading-prefs' in target and 'llm0-reading-prefs' not in text
            assert 'easy-vibe Layout.vue (CC BY-NC-SA 4.0)' in target
            for old in ['easyVibePaths','openWelcomeFromWordmark','initOutlineAutoScroll','handleLocaleMenuClick',
                        'ev-sidebar-collapsed','ev-sidebar-width','el-popover','el-slider']:
                assert old in text and old not in target
    assert len(results)==len({v['source'] for v in results})==9
    assert len({v['destination'] for v in results})==8
    assert TARGET in {v['source'] for v in results}
    return dict(source=declared['repository'],commit=m['commit'],license=license_id,manifest=digest(MAN),
                imports=digest(IMPORT),notice=digest(NOTICE),program=digest(SELF),checked=results,
                fullSourceReviewThisPass=[TARGET],upstreamExecuted=False)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    data=run()
    out=SELF.with_suffix('.json')
    if out.exists():
        assert json.loads(out.read_bytes())==data
    else:
        out.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
    print(len(data['checked']),data['commit'])
