"""Compare default sheet selection with a complete reader. Keep private rows out of reports."""
import ast
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
import sys

from systems_attachment_evidence import Attachments,cache,media

IDS = [931,3348,4153,4685]
PREVIOUS = media.MAN/"all-in-rag-clip-window-20261214.json"
PIN = "107fba53f6253ef32ac97349bf0b5d1d30c8433b11792176f38308ad409f4cbc"


def check(b):
    sys.path.insert(0,str(cache.cache_root()/'previews'/'workbook-reading-20261214'))
    import openpyxl
    import pandas as pd
    import xlrd

    def shape_only(i):
        book = openpyxl.load_workbook(BytesIO(b.raw(i)),read_only=True,keep_links=False)
        try:
            s, = book.worksheets
            entries = iter(s.values)
            header = next(entries)
            assert len(header)==len(set(header))
            missing = total = 0
            for row in entries:
                assert len(row)==len(header) and any(row)
                missing+=row.count(None)
                total+=1
            return [total,len(header),missing]
        finally:
            book.close()

    limited = {n:shape_only(n) for n in [931,4685]}
    assert limited=={931:[246,2,0],4685:[1070,31,944]}

    # Apply the single loader definition to an unrelated, non-sensitive exercise file.
    code = b.raw(4694)
    assert b.used[4694]['sha256']=='0d65cfe7756c73f81a9c070855d1a57a99c8903c8644eaed5deb8c1d2f5904ac'
    tree = ast.parse(code)
    tree.body = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_read_dataframe']
    assert len(tree.body)==1
    scope = dict(pd=pd,Path=Path)
    exec(compile(tree,'fixed-loader','exec'),scope)
    data = b.raw(3348)
    first = scope['_read_dataframe'](media.local(b.rows[3348]))
    all_tables = pd.read_excel(BytesIO(data),sheet_name=None)
    assert len(all_tables)==27 and first.shape==(5,8)
    pd.testing.assert_frame_equal(first,all_tables['年份_1988'])
    book = openpyxl.load_workbook(BytesIO(data),read_only=True,keep_links=False)
    counts = {}
    try:
        assert book.sheetnames==list(all_tables)
        for sheet in book.worksheets:
            assert sheet.sheet_state=='visible'
            columns,*rows = sheet.values
            df = all_tables[sheet.title]
            assert columns==tuple(df.columns)==tuple(first.columns)
            assert rows==list(df.itertuples(name=None,index=False))
            year = int(sheet.title.split('_')[1])
            assert all(row[4]==year for row in rows)
            counts[year]=len(rows)
    finally:
        book.close()
    union = pd.concat(all_tables,names=['来源表','表内位置'])
    assert len(union)==sum(counts.values())==211
    assert union['编号'].is_unique and union['电影名称'].is_unique
    ids = set(union['编号'])
    assert (min(ids),max(ids))==(1,250) and len(set(range(1,251))-ids)==39
    old = b.raw(4153)
    legacy = xlrd.open_workbook(file_contents=old)
    only, = legacy.sheets()
    assert (only.nrows,only.ncols)==(14,6)
    assert all(only.cell_type(i,j)==xlrd.XL_CELL_NUMBER for i in range(1,14) for j in range(1,6))
    months = only.row_values(0)[1:]
    assert months==[f'2025年{k}月' for k in range(10,5,-1)]
    df = pd.read_excel(BytesIO(old))
    assert df.shape==(13,6) and df['指标'].is_unique
    assert list(df.columns)[1:]==months and all(only.row_values(i)==df.iloc[i-1].tolist() for i in range(1,14))
    ordered = sorted(months,key=lambda m:int(m[5:-1]))
    assert ordered==months[::-1] and sorted(months)!=ordered
    return dict(limited_dimensions=limited,movies=dict(first=5,rows=len(union),per_year=counts,
                id_holes=39),legacy=dict(months=months,ascending=ordered,numeric_cells=65),
                versions={p:version(p) for p in ['openpyxl','xlrd','pandas','et_xmlfile','defusedxml']})


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
