import importlib.util,json,runpy,sys
names=['reservation_data','reservation_render','reservation_train','reservation_score','reservation_report']
assert all(importlib.util.find_spec(name) is None for name in names)
runpy.run_path('queue_cli.py',run_name='__main__')
assert all(name not in sys.modules for name in names)
print(json.dumps({'generator_renderer_trainer_semantic_scorer_reporter_imported':False}))
