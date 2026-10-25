import importlib.util,json,runpy,sys
for name in ['reservation_data','reservation_render','reservation_train','reservation_score']:
    assert importlib.util.find_spec(name) is None,name
runpy.run_path('infer_cli.py',run_name='__main__')
assert all(name not in sys.modules for name in ['reservation_data','reservation_render','reservation_train','reservation_score'])
print(json.dumps({'generator':False,'renderer':False,'trainer':False,'semantic_scorer':False}))
