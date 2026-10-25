import importlib.util,json,runpy,sys
forbidden=['reservation_quant_pack','reservation_ptq_calibrate','reservation_train','reservation_fusion_train','reservation_data','reservation_render','reservation_score','reservation_report','reservation_backend_report']
assert all(importlib.util.find_spec(name) is None for name in forbidden)
runpy.run_path('backend_queue_cli.py',run_name='__main__')
assert all(name not in sys.modules for name in forbidden)
print(json.dumps({'writer_calibration_training_generator_scorer_imported':False}))
