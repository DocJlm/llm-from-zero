from pathlib import Path
D=Path(__file__).parent
s=(D/'check-data.py').read_text('utf8')
s=s.replace("out=L/'data-v1'","out=L/'data-v2'").replace("D/'data-checks.json'","D/'data-checks-v2.json'")
s=s.replace('Members must not renew entry pass {pass_id} within 8 hours, only before the deadline and after identity verification.','Members must not renew the entry pass {pass_id} within 8 hours. This rule applies only before the deadline and after identity verification.')
s=s.replace('在8小时内，禁止会员续期通行证{pass_id}，且仅限截止时间前并在身份核验后。','在8小时内，禁止会员续期通行证{pass_id}。本规则仅在截止时间前并在身份核验后适用。')
assert not (D/'check-data-v2.py').exists()
(D/'check-data-v2.py').write_text(s,encoding='utf8',newline='\n')
print('v2 checker created after failed inline PowerShell quoting attempt')
