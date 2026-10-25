import importlib.util,json,runpy,sys
assert importlib.util.find_spec('reservation_data') is None
assert importlib.util.find_spec('reservation_render') is None
runpy.run_path('score_cli.py',run_name='__main__')
assert 'reservation_data' not in sys.modules and 'reservation_render' not in sys.modules
assert 'torch' not in sys.modules
print(json.dumps({'generator_imported':False,'renderer_imported':False,'torch_imported':False}))
