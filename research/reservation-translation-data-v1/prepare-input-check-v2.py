from pathlib import Path
D=Path(__file__).parent
s=(D/'check-inputs.py').read_text('utf8').replace("L/'prepared-v1'","L/'prepared-v2'").replace("D/'input-checks.json'","D/'input-checks-v2.json'")
s=s.replace("for row in x:v.encode(prompt(row),192)","for row in x:\n            ids=v.encode(prompt(row),192)\n            if 3 not in ids:assert v.decode(ids)==prompt(row)")
s=s.replace("for row in y:v.encode(row['reference'],128,bos=True)","for row in y:\n            ids=v.encode(row['reference'],128,bos=True)\n            if 3 not in ids:assert v.decode(ids)==row['reference']")
s=s.replace("'model_forward':0","'all_known_token_sequences_roundtrip_exact':True,'model_forward':0")
(D/'check-inputs-v2.py').write_text(s,encoding='utf8',newline='\n')
print('lossless tokenization checker prepared')
