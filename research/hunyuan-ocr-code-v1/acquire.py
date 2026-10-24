from pathlib import Path
import importlib.util,json,urllib.parse
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1'
spec=importlib.util.spec_from_file_location('fetcher',R/'research/hunyuan-vision-ocr-primary-v1/acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.D=D;m.C=C
sha='1ef4179e53cf860f7e6fd8276a292e5d05b3e927';hf='47644ecc4fc854efa4f505155158831f36773ee4'
names=['train/modeling_hunyuan_vl.py','train/data_processor.py','train/data_utils.py','train/argument.py','train/train_hunyuan.py','train/dflash_draft.py','train/dflash_draft_resume.py','train/dflash_utils.py','train/train_draft.py','train/train_draft_from_dflash.py','train/configs/config.json','train/configs/dflash.py','tools/pipeline_count_and_pack.py','tools/pack_utils.py','tools/pack_from_counted.py','inference/utils/tasks.py','inference/utils/output_utils.py','train_verl/reward/ocr_scorer.py','train_verl/reward/ocr_utils.py','train_verl/reward/task_scorers/spotting.py','train_verl/reward/task_scorers/parsing.py','train_verl/reward/task_scorers/text_metrics.py','train_verl/train_grpo.sh','scripts/sft_dflash.sh','scripts/sft_dflash_finetune.sh','scripts/sft_base.sh']
known={x['path'] for x in json.loads((R/'.references/hunyuan-vision-ocr-primary-v1/ocr/tree.json').read_bytes())['tree']};assert set(names)<=known
targets=[('ocr/'+n,'https://raw.githubusercontent.com/Tencent-Hunyuan/HunyuanOCR/'+sha+'/'+urllib.parse.quote(n)) for n in names]+[('hf/dflash/dflash.py','https://huggingface.co/tencent/HunyuanOCR/resolve/'+hf+'/dflash/dflash.py')]
rows=m.batch(targets);m.save('acquisition-v1.json',{'repo':'Tencent-Hunyuan/HunyuanOCR','sha':sha,'HF_revision':hf,'sources':rows,'download_only_no_reading_credit':True,'model_weights_downloaded':False})
assert all(x.get('status')==200 for x in rows)
