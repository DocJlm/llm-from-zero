from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
def execute(args):
    process=subprocess.run([sys.executable,'-B','-X','utf8',str(L/'ptq_plan_cli.py'),*args],cwd=R,capture_output=True)
    assert process.returncode==0,process.stderr.decode('utf8','replace');return json.loads(process.stdout)
out=L/'plans/ptq-full-v1';built=execute(['build','--out',str(out)]);plan=json.loads((out/'plan.json').read_text('utf8'))
assert not built['executed'] and len(plan['commands'])==90 and len({r['name'] for r in plan['commands']})==90
assert plan['calibration_rows']==64 and plan['seeds']==[17,29,43] and not plan['GPU_design']['runtime_implemented'] and not plan['GPU_design']['native_low_bit_kernel_implemented']
dry=execute(['run','--plan',str(out/'plan.json'),'--name','calibrate-base-seed17'])
assert not dry['executed'] and not (L/'ptq-full-seed17').exists()
(D/'plan-checks.json').write_text(json.dumps({'passed':True,'commands':90,'registered_calibration_rows':64,'seeds':[17,29,43],
      'building_and_listing_execute_nothing':True,'GPU_native_low_bit_not_claimed':True,'model_forward':0,'updates':0},indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(built))
