"""Extract the four crash/recovery examples from a completed Lab94 run."""
import argparse
import json
from pathlib import Path
import sqlite3

LABELS = {'C03':'已预留派发，工具尚未写入','C05':'工具已提交，应用尚未收到回执',
          'C08':'应用已接受回执，进程随后退出','U01':'工具已提交，恢复时查不到回执服务'}


def read_db(path, sql):
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:
        return conn.execute(sql).fetchall()


def traces(run):
    result=[]
    for key,label in LABELS.items():
        folder=run/'scenarios'/key
        info=json.loads((folder/'result.json').read_bytes())
        events=read_db(folder/'state.sqlite3','SELECT seq,kind FROM events ORDER BY seq')
        cards,=read_db(folder/'tool.sqlite3','SELECT COUNT(*) FROM artifacts')
        receipts,=read_db(folder/'tool.sqlite3','SELECT COUNT(*) FROM receipts')
        result.append(dict(case=key,label=label,exit_codes=[p['exit_code'] for p in info['execution']['workers']],
                           events=[kind for _,kind in events],queries=info['runtime_verified_counts']['receipt_queries_reserved'],
                           dispatches=info['runtime_verified_counts']['dispatches_reserved'],cards=cards[0],
                           backend_receipts=receipts[0],accepted=info['runtime_verified_counts']['observations_accepted']))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    print(json.dumps(traces(parser.parse_args().run),ensure_ascii=False,indent=2))
