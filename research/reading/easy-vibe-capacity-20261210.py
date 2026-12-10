"""Check the arithmetic of two fixed examples. Source rows are pinned, not evaluated."""
from hashlib import sha256
import json
from pathlib import Path
import re
from easy_vibe_server_review import SPECS, align, ledger

BASE = '6-architecture-and-system-design/'


def evidence(topic, ids):
    name = BASE+topic
    refs = {}
    records = [json.loads(line) for line in ledger(name).read_text('utf8').splitlines()]
    for lang,record in zip(SPECS[name][2],records,strict=True):
        info,pairs,rows = align(name,lang)
        sample = {i:dict(pairs)[i] for i in ids}
        assert info['path']==record['path'] and set(ids)<=set(record['selection']['cn_sample'])
        # Cross-check the printed results. The units and words for millions were read manually.
        nums = {i:re.findall(r'[0-9]+',dict(rows)[j]) for i,j in sample.items()}
        if topic=='high-availability':
            assert '30' in nums[33] and '43' in nums[33]
            assert nums[37][-5:]==['99','7','3','3','65']
            assert nums[38][-5:]==['99','9','43','8','76']
            assert nums[39][-6:]==['99','99','4','3','52','6']
            assert nums[40][-5:]==['99','999','26','5','26']
        else:
            assert nums[157]==['100','1'] and nums[165][-1]=='12'
            assert nums[166][-2:]==['1','200'] and nums[167]==['1','200','3','3','600']
            assert nums[168][-4:]==['365','5','100','18'] and nums[169]==['20','18','20','3','6']
        refs[lang] = dict(source=info['sha256'],cn_to_target=sample)
    return refs


def calculate():
    window = 30*24*60
    # Compare exact milliseconds before converting to display units.
    budget = {n:window*60_000//10**n for n in range(2,6)}
    assert all(ms*10**n==window*60_000 for n,ms in budget.items())
    assert budget=={2:25_920_000,3:2_592_000,4:259_200,5:25_920}
    reads = 100_000_000
    writes,remainder = divmod(reads,100)
    assert remainder==0 and writes==1_000_000
    five_years = writes*365*5*100
    assert five_years==182_500_000_000 and five_years//5==36_500_000_000
    return dict(runner=sha256(Path(__file__).read_bytes()).hexdigest(),
        availability=dict(minutes=window,percent_up_if_43_minutes_down=100*(window-43)/window,
                          allowed_seconds_by_nines={n:ms/1000 for n,ms in budget.items()},
                          rows=evidence('high-availability',[33,37,38,39,40])),
        capacity=dict(daily_reads=reads,daily_writes=writes,read_qps=reads/86400,write_qps=writes/86400,
                      triple_mean=reads*3/86400,triple_rounded_mean=1200*3,
                      raw_bytes=five_years,cache_bytes_if_one_fifth=five_years//5,
                      rows=evidence('system-design-methodology',[157,158,165,166,167,168,169])),
        scope='逐版人工核单位，程序核给定行的若干数字串，按共同假设重算。只含原始字节，未测负载、可用性、缓存命中率或开销。')


if __name__=='__main__':
    assert __debug__
    result=calculate()
    Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    for section in ('availability','capacity'):
        print(section,{k:v for k,v in result[section].items() if k!='rows'})
