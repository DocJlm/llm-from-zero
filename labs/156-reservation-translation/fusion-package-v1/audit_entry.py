import importlib.util,json,runpy,sys
forbidden=['reservation_data','reservation_render','reservation_train','reservation_fusion_train','reservation_score','reservation_report']
assert all(importlib.util.find_spec(name) is None for name in forbidden)
entry=sys.argv.pop(1)
assert entry in {'candidate_cli.py','fusion_infer_cli.py'}
runpy.run_path(entry,run_name='__main__')
assert all(name not in sys.modules for name in forbidden)
print(json.dumps({'generator_trainer_semantic_scorer_imported':False}))
