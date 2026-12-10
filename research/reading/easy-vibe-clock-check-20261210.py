"""Recheck same-date 15:00 examples with the installed tzdata release, without network."""
from datetime import datetime, timezone
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
from zoneinfo import ZoneInfo
import tzdata
from easy_vibe_server_review import SPECS, align

# Beijing uses the Shanghai rules. Berlin is the example for the German local time.
CITIES = ['Asia/Shanghai','Europe/Berlin','Asia/Shanghai','Europe/Paris','Asia/Tokyo',
          'Asia/Seoul','Asia/Shanghai','Asia/Shanghai','Asia/Taipei']
TOPIC = '5-data/data-tracking'


def calculate():
    zones, digests = {}, {}
    for key in sorted(set(CITIES)|{'America/New_York'}):
        member = files('tzdata.zoneinfo').joinpath(*key.split('/'))
        digests[key] = sha256(member.read_bytes()).hexdigest()
        with member.open('rb') as f:
            zones[key] = ZoneInfo.from_file(f,key)
    checks = {}
    for lang,city in zip(SPECS[TOPIC][2],CITIES,strict=True):
        info,pairs,rows = align(TOPIC,lang)
        n = dict(pairs)[96]
        value = dict(rows)[n]
        given = 6 if city.startswith('Europe') else 13
        assert str(given) in value and 'UTC' in value
        examples = []
        for m in (1,3,7):
            local = datetime(2025,m,15,15)
            a,b = (local.replace(tzinfo=zones[key]).astimezone(timezone.utc)
                   for key in (city,'America/New_York'))
            delta = (b-a).total_seconds()/3600
            examples.append(dict(date=local.date().isoformat(),first_utc=a.isoformat(),
                                 second_utc=b.isoformat(),hours=delta,agrees=delta==given))
        assert any(not t['agrees'] for t in examples) and any(t['agrees'] for t in examples)
        checks[lang] = dict(source=info['sha256'],line=n,zone=city,stated_hours=given,examples=examples)
    return dict(package=tzdata.__version__,iana=tzdata.IANA_VERSION,zone_sha256=digests,
                runner=sha256(Path(__file__).read_bytes()).hexdigest(),checks=checks,
                scope='比较相同公历日期的两个当地下午三点，纽约时刻减第一地时刻。只核指定历史日期，未假定未来规则。')


if __name__=='__main__':
    assert __debug__
    result = calculate()
    print({l:[t['hours'] for t in v['examples']] for l,v in result['checks'].items()})
    Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
