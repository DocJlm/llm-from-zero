from pathlib import Path
import importlib.util,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-integration-v1'
spec=importlib.util.spec_from_file_location('fetcher',R/'research/hunyuan-vision-ocr-primary-v1/acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.D=D;m.C=C
sha='1ef4179e53cf860f7e6fd8276a292e5d05b3e927'
targets=[('ocr/'+n,'https://raw.githubusercontent.com/Tencent-Hunyuan/HunyuanOCR/'+sha+'/'+n) for n in ['train/trainer.py','train_verl/reward_ocr.py','train_verl/ADAPTATION_en.md']]
targets.append(('verl/head.json','https://api.github.com/repos/pspdada/verl-HYOCR/commits/HYOCR'))
rows=m.batch(targets);m.save('acquisition-initial.json',{'OCR_revision':sha,'sources':rows,'download_only_no_reading_credit':True})
assert all(x.get('status')==200 for x in rows)
vsha=m.read(C/'verl/head.json')['sha']
names=['verl/trainer/ppo/core_algos.py','verl/trainer/ppo/rollout_corr_helper.py','verl/workers/config/actor.py']
rows=m.batch([('verl/'+n,'https://raw.githubusercontent.com/pspdada/verl-HYOCR/'+vsha+'/'+n) for n in names])
m.save('acquisition-verl.json',{'repo':'pspdada/verl-HYOCR','sha':vsha,'sources':rows,'scope':'Only needed loss mask/normalization and default actor settings; not entire fork audit','download_not_read':True});assert all(x.get('status')==200 for x in rows)
