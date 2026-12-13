"""Exercise negative controls against in-memory copies of the review receipts."""
import importlib

if not __debug__:
    raise RuntimeError("Enable Python assertions")

mod=importlib.import_module("reader-links-offline")
real=mod.get
cases=[
 ('links-transport',lambda q:q['read_back'].__setitem__('files',0)),
 ('links-transport',lambda q:q['reader'].__setitem__('online',True)),
 ('links-transport',lambda q:q['reader']['bytes'].__setitem__('search_part',0)),
 ('links-evidence',lambda q:next(x for x in q["records"] if "intervals" in x)['intervals'][0].__setitem__(1,100000000)),
 ('links-evidence',lambda q:q['totals'].__setitem__('occurrences',1)),
 ('fragments-checked',lambda q:next(x for x in q["results"] if x["attempts"][-1]["kind"]=='pdf')["attempts"][-1].__setitem__('pages',0)),
 ('fragments-checked',lambda q:q['comparison'].__setitem__('urls',0)),
 ('fragments-render',lambda q:q.__setitem__('full_build',True)),
 ('fragments-render',lambda q:q['pages'][1].__setitem__('source','0'*64)),
 ('fragments-render',lambda q:q['pages'][0].__setitem__('links',q['pages'][0]['old_links'])),
 ('fragments-checked',lambda q:q['unmatched'].pop()),
 ('fragments-checked',lambda q:q['proposed']['https://pytorch.org/get-started/previous-versions/'].__setitem__('same_id_count',1)),
]
bad=[]
for i,(name,change) in enumerate(cases):
 def get(item):
  d=real(item)
  if item=='reader-'+name+'.json': change(d)
  return d
 mod.get=get
 try:mod.check()
 except AssertionError:continue
 bad.append(i)
assert not bad,bad
mod.get=real
print('rejected',len(cases),'clean',mod.check())
