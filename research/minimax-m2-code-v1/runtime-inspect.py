from pathlib import Path
import hashlib,importlib.metadata,json,os
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-code-v1'
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1';os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
import transformers.utils.chat_template_utils as utils
import inspect
text=inspect.getsource(utils._compile_jinja_template);(C/'installed-compile-jinja-template.py').write_text(text,encoding='utf8')
report={'versions':{p:importlib.metadata.version(p) for p in ['torch','transformers','jinja2','tokenizers']},'template_compiler_file':str(Path(inspect.getfile(utils)).resolve()),'template_compiler_slice_sha256':hashlib.sha256((C/'installed-compile-jinja-template.py').read_bytes()).hexdigest(),'source_line_counts':{name:len((R/'.references/minimax-m2-primary-v1'/name).read_text(encoding='utf8').splitlines()) for name in ['hf/modeling_minimax_m2.py','hf/configuration_minimax_m2.py','hf/chat_template.jinja','hf/tokenizer_config.json','github/docs/tool_calling_guide.md','hf/docs/transformers_deploy_guide.md','github/docs/sglang_deploy_guide.md','github/docs/vllm_deploy_guide.md','github/docs/mlx_deploy_guide.md']}}
(D/'runtime.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
