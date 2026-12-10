"""Small arithmetic checks from the inspected sample. No provider requests or execution of examples."""
from decimal import Decimal
import json
import re
from easy_vibe_server_review import LANGS, MANIFEST, align, source, sha256
from pathlib import Path


def compare_cache(lang):
    # On this snapshot the only '//' delimiters in JS outside trailing notes
    # are on comment-only lines. This is a narrow textual comparison, not a parser.
    def statements(locale):
        for a,b,label,rows in source('caching',locale)[2]:
            if label!='javascript':
                continue
            for n,text in rows:
                line = text.partition('//')[0].strip()
                if line:
                    yield n,line
    changed = []
    for (i,s),(j,t) in zip(statements('zh-cn'),statements(lang),strict=True):
        if s!=t:
            if i==785:
                assert s.startswith('name: ') and t.startswith('name: ')
            else:
                assert s.startswith('console.log(') and t.startswith('console.log(')
                assert re.findall(r'\$\{[^}]+\}',s)==re.findall(r'\$\{[^}]+\}',t)
            changed.append(j)
    assert len(changed)==20
    return changed


def example(lang):
    topic='web-frameworks'
    _,pairs,rows = align(topic,lang)
    first,second = [dict(pairs)[i] for i in (392,398)]
    for n in (first,second):
        assert re.search(r'0[.,]0002',dict(rows)[n])
    # The multipliers are transcribed from the language-specific readings,
    # including million, Mio., 万, 억 and their equivalents. No price lookup.
    assert re.search(r'=\s*\$?20(?:\D|$)',dict(rows)[first])
    assert re.search(r'=\s*\$?20[., ]000',dict(rows)[second])
    ttl = [(n,t.partition('//')[0].strip()) for n,t in source('caching',lang)[1]
           if 'const ttl = 1800 + Math.floor(Math.random() * 600)' in t]
    assert len(ttl)==2 and ttl[0][1]+' - 300'==ttl[1][1]
    return dict(fee_rows=[first,second],ttl_rows=[i for i,t in ttl],cache_log_or_label=compare_cache(lang))


if __name__=='__main__':
    assert __debug__
    rate=Decimal('0.0002')
    fees=[int(rate*n) for n in (100_000,1_000_000,100_000_000)]
    assert fees==[20,200,20000]
    ttl=[[min(s),max(s)] for s in (range(1800,2400),range(1500,2100))]
    def queue(admitted):
        remaining=admitted-1000
        return dict(admitted=admitted,remaining_after_one_second=remaining,seconds_to_drain=remaining/1000)
    result=dict(commit=MANIFEST['commit'],runner=sha256(Path(__file__).read_bytes()).hexdigest(),
                editions={lang:example(lang) for lang in LANGS},fees=fees,ttl=ttl,
                one_second=[queue(100_000),queue(5000)],two_level_hits_percent=[70+30*0.25,70+25],
                scope='计费乘数由阅读取得。按示例单价、每秒完成一千条及整数偏移 0 到 599 作条件算术。八版只核两行的单位费率和表内结果标记、两处 TTL 表达式和去行尾注释后的差异类型。未运行云服务、数据库、队列或上游脚本。')
    path=Path(__file__).with_suffix('.json')
    path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result['fees'],result['ttl'],result['one_second'],result['two_level_hits_percent'])
