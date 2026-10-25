from fetch_primary import batch,save
ids={'romantex-v1':'2503.19011v1','materialmvp-v2':'2503.10289v2','flashvdm-v2':'2503.16302v2'}
targets=[]
for name,ident in ids.items():
    targets.extend([(f'papers/{name}.pdf',f'https://arxiv.org/pdf/{ident}'),(f'papers/{name}.html',f'https://arxiv.org/abs/{ident}')])
rows=batch(targets)
save('acquisition.json',rows)
assert all('error' not in x for x in rows)
