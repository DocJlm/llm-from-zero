"""Bind the 24 reader-facing examples to an actual member and field, without extracting or running them."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
import relocation_inputs as src

SELF=Path(__file__).resolve()
TABLE=src.ROOT/'docs/.vitepress/recorded-paths.json'
LEDGER=SELF.with_name('relocation-20261226.json')


def check():
    rows=json.loads(TABLE.read_bytes())
    coverage=json.loads(LEDGER.read_bytes())['filesByKey']
    by_path={v['path']:k for k,v in coverage.items() if v['path'].endswith('.zip')}
    assert len(rows)==len(by_path)==len(set(row['hash'] for row in rows))==24
    assert set(by_path)=={r['path'] for r in rows}
    records=[]
    for row in rows:
        path,key=row['path'],row['field']
        label=by_path[path]
        blob=src.read_blob(label)
        assert sha256(blob).hexdigest()==row['hash']==coverage[label]['sha256']
        assert key in coverage[label]['fields']
        with ZipFile(BytesIO(blob)) as z:
            assert z.namelist().count(row['member'])==1
            member=z.read(row['member'])
        matches=sum(k==key for k,v in src.fields(json.loads(member)))
        assert matches and src.match(member)
        records.append(dict(archive=path,member=row['member'],field=key,values=matches,
                            content=sha256(member).hexdigest()))
    return dict(program=src.checksum(SELF),helper=src.checksum(Path(src.__file__)),
                labels=src.checksum(TABLE),evidence=src.checksum(LEDGER),checks=records)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    result=check()
    src.save(SELF.with_suffix('.json'),result)
    print(len(result['checks']),sum(row['values'] for row in result['checks']))
