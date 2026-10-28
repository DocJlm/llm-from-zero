import json
from pathlib import Path
D=Path(__file__).resolve().parent;p=D/'read-notes.json';n=json.loads(p.read_text('utf8'))
n['new_full_files'].update({
 'mistral-common/src/mistral_common/tokens/tokenizers/image.py':'完整读。透明图补白、OpenCV cubic、CLIP均值标准差；原生缩小时round并保短边至少1，再ceil到patch×merge。图像每行末break、最后end，IDs由注入special_ids取，未从模型params取-1。',
 'mistral-common/src/mistral_common/tokens/tokenizers/multimodal.py':'完整三行读；deprecated兼容重导出image.py，不是独立图像算法。',
 'vllm/vllm/model_executor/layers/mla.py':'完整读。qA/kvA融合后拆分，kv norm与共享k_pe传入MLAAttention，query位置温度在wrapper内施加；decode/pre-fill后端分工只沿入口确认，不给GPUkernel通读/执行信用。稀疏indexer分支读到但不采用。',
 'vllm/vllm/model_executor/layers/rotary_embedding/__init__.py':'完整读。yarn与deepseek_yarn/llama_scaling传参不同，后者不将attention_factor传给构造器；原长度和factor决定缓存，不按max_position再乘两遍。其余模型dispatcher虽读到但不扩展成那些实现已读。',
 'vllm/vllm/model_executor/layers/rotary_embedding/common.py':'完整读。GPTJ输出仍偶奇交错、NeoX两半；YaRN修正区间与ramp独立。静态native可用小tensor比对，不代表flashinfer/ROCm/XPU已测。',
 'vllm/vllm/model_executor/layers/rotary_embedding/deepseek_scaling_rope.py':'完整读。mscale分子/分母各有默认1/0，native静态GPTJ旋转布局与HF interleave输出不同但同置换可保持QK积。V4尾维旋转分支也读到但未采用；不反推Mistral使用V4。',
 'vllm/vllm/model_executor/layers/rotary_embedding/yarn_scaling_rope.py':'完整读。attention_factor显式优先，其次两mscale均truthy才取比值，否则默认1+.1ln factor；Medium原生缺mscale与HF mscale_all_dim0均走该默认，不能只比较同名字段。',
 'vllm/vllm/model_executor/layers/rotary_embedding/base.py':'完整读。原生static可保留未旋转尾维，缓存dtype/device匹配；CPU入口仍调用custom op，不把我们的AST静态执行称vLLM CPU完整运行。',
 'vllm/vllm/v1/spec_decode/eagle.py':'完整读；只是SpecDecodeBaseProposer包装并开启pass_hidden_states，加载和共享须追基类。',
 'vllm/vllm/transformers_utils/processors/pixtral.py':'完整读。图像数与grid通过common encoder，processor从encoder.special_ids获取3标记，不使用vision_config的break/end=-1。fetch_images方法涉及外部加载但我们只传原创内存图，不执行网络下载。'
})
n['new_partial_files'].update({
 'mistral-common/src/mistral_common/tokens/tokenizers/mistral.py':{'ranges':[[1,82],[324,424]],'observation':'imports、load_image_encoder和from_file选择；从Tekkenizer.image与get_special_token取实际图像配置/IDs，选择v15 instruct。未读其余tokenizer/API包装，未运行完整chat编码。'},
 'mistral-common/src/mistral_common/tokens/tokenizers/tekken.py':{'ranges':[[143,253],[268,381],[529,593]],'observation':'构造器建立token_str→rank字典，native JSON图像参数与版本载入、get_special_token已读；没有把13万词条或整文件记全读。tiktoken.Encoding未构造。'},
 'vllm/vllm/model_executor/models/pixtral.py':{'ranges':[[1,351]],'observation':'native tokenizer/MM processor入口与prompt占位核查。5.17起HF vision axial RoPE兼容；图像token已由chat template插入，processor只验证，不重复插入。其余视觉层/加载器未因入口阅读获得信用。'},
 'vllm/vllm/model_executor/models/llama.py':{'ranges':[[125,346]],'observation':'Mistral继承的attention/decoder完整段；TP超过KV头数会复制，缓存不能简单总量除TP；head_dim可显式不等于H/Q。RoPE调用get_rope，原生q/k权重permute后使用NeoX。'},
 'vllm/vllm/model_executor/models/registry.py':{'ranges':[[161,177],[517,534],[663,676]],'observation':'仅核Mistral/Ministral3、HF Mistral3与两Mistral EAGLE注册映射；DeepSeekEAGLE不是这两注册类。未通读整张其他模型注册表。'},
 'vllm/vllm/v1/spec_decode/llm_base_proposer.py':{'ranges':[[1319,1642]],'observation':'load_model、embedding/lm_head共享逻辑与dummy开头实际读。共享有PP=1、own标志、相等/宽度条件；缺own属性走共享分支的日志称MTP，不应据日志名重命名模型。目标图像embedding支持单独判断；未读/验证draft采样接受核。'}
})
n['selected_native_tokenizer']={'path':'hf/Mistral-Medium-3.5-128B/tekken.json','scope':'config、image、顶层键与rank10/12/13三条special_tokens','observation':'实际version v15、词表131072含1000special，image14/1540/merge2；三标记rank10/12/13。130072普通词条未读；下载完整asset仅为核指定字段，没有模型权重或tokenizer执行。'}
n['known_limits']=['No complete pretrained model or serving kernel run','No complete vocabulary reading','No GPU/custom-op validation','HF/native Small4 magnitude discrepancy must retain version and configuration scope; no claim of pretrained-output mismatch without weights','Native image ID data path resolved; full chat/vision model not run']
p.write_text(json.dumps(n,ensure_ascii=False,indent=2)+'\n','utf8')
print('Actual full/scoped reading observations saved.')
