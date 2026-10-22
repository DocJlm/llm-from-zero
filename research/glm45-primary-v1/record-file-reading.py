"""Record scopes actually read in this session; SHA deduplication adds no full-read credit."""
from pathlib import Path
import hashlib, json
R = Path(__file__).resolve().parents[2]
C = R / '.references/glm45-primary-v1'
rows = []
def add(path, note, ranges=None, duplicate=None):
    p=C/path; b=p.read_bytes(); lines=b.decode('utf-8').splitlines()
    row={'date':'2026-10-22','cache':p.relative_to(R).as_posix(),
         'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'lines':len(lines),
         'status':'duplicate' if duplicate else ('selected_ranges_read' if ranges else 'full_text_read'),
         'line_ranges':ranges or [[1,len(lines)]], 'note':note,'upstream_code_executed':False}
    if duplicate:
        assert b==(C/duplicate).read_bytes()
        row['baseline']=duplicate; row['new_full_reading_credit']=0
    rows.append(row)
add('GLM-4.5/README.md','242行文字、表格、命令及引用作者全文；当前仓库已讲4.7/4.6，不是2025报告快照。FP8上下文、BF16表与不卸载条件不能混合；MTP/并发≤8/主存条件保留。3个嵌入图未看，链接目标未因链接授阅读信用。')
add('GLM-4.5/LICENSE','完整Apache2.0条款与2025 ZhipuAI声明已读；这是代码仓库许可，不能覆盖模型卡另外声明的MIT或论文CC-BY4.0。')
add('GLM-4.5/requirements.txt','9行全部；当前依赖面向GLM4.7Flash，Transformers下限为5，与4.5模型配置声明4.54.0并非同一个运行锁；没有执行安装。')
add('GLM-4.5/inference/trans_infer_cli.py','22行完整；实际加载的是GLM4.7，确定性生成至多128新token，不把目录名当作4.5执行证据；没有下载或调用模型。')
add('GLM-4.5/inference/api_request.py','92行完整；首请求未传tools却直接索引tool_calls[0]，固定tool_call_id未由回复取值，天气为硬编码结果。第二请求传tools并不补足首轮条件；未执行天气或外部操作。')
add('hf/GLM-4.5/config.json','43行全部；92主层/3稠密/160路由选8加1共享，d5120但Q宽12288，QK norm真；128头维、8KV、半RoPE、1M theta、131072位置。MTP字段1不保证这个运行实现使用MTP。')
add('hf/GLM-4.5-Air/config.json','43行全部；46主层/1稠密/128路由选8加1共享，d4096，QK norm假，路由scale1而非大版2.5。不能把一般性QK norm概述套到两个发布物。')
add('hf/GLM-4.5-Base/config.json','基座与混合版配置字节同一；版本分别锁定，重复计数不重复全文信用。相同结构配置不等于相同权重、数据阶段或任务能力。',duplicate='hf/GLM-4.5/config.json')
add('hf/GLM-4.5-Air-Base/config.json','Air基座配置与混合版字节同一，只做重复映射；不从配置同一推断权重相同，也不把基座叫作推理助手。',duplicate='hf/GLM-4.5-Air/config.json')
add('hf/GLM-4.5/README.md','186行全文，包括H100/H200表、部署命令、参考文献作者；MIT来自卡片声明，文件清单无独立LICENSE。表的不卸载条件与另一CPU offload示例不同；logo及bench两幅远程图未看。')
add('hf/GLM-4.5-Air/README.md','44行全文；Air106B/激活12B与混合思考定位、MIT声明及服务入口已读；两幅远程图片未看，不沿链接授正文信用。')
add('hf/GLM-4.5/generation_config.json','完整10行；eos为151329/151336/151338，pad151329，temperature1/top_p.95/top_k0。发布默认值与论文各任务采样条件不同。')
add('hf/GLM-4.5-Air/generation_config.json','与大版generation_config逐字节一致，仅去重；不能把旧教程151643/151645移植成这个固定发布物的停止规则。',duplicate='hf/GLM-4.5/generation_config.json')
add('hf/GLM-4.5/chat_template.jinja','103行完整；文本筛选忽略非文本映射，关闭思考追加/nothink，最后用户前的assistant思考被清除。工具参数期望mapping，字符串参数原样嵌入，连续tool共享observation头；不是任意API字符串参数或权限解析器。')
add('hf/GLM-4.5-Air/chat_template.jinja','与大版模板SHA一致，仅重复映射；不能把4.7 preserved thinking文案反套这个4.5模板，也未实际运行Jinja。',duplicate='hf/GLM-4.5/chat_template.jinja')
add('hf/GLM-4.5/tokenizer_config.json','325行全文；model_max_length128000与模型131072不同。think/tool_call/arg标签special=false而/nothink=true；多模态token存在不证明此语言模型有图像编码器或音频前端。未下载tokenizer.json或执行分词。')
add('hf/GLM-4.5-Air/tokenizer_config.json','7307字节与大版SHA同一，Air未另外全文展示，按已读基线去重；不因两个路径重复授全文信用。',duplicate='hf/GLM-4.5/tokenizer_config.json')
add('transformers-v4.54.0/configuration_glm4_moe.py','242行全文，固定3fd456b2对应4.54.0声明版本。配置类默认d4096/96头但未显式head_dim，实际发布json通过kwargs给128；默认rope_theta10000不同于发布1M；不能只实例化默认类冒充公开模型。代码Apache2.0。')
add('transformers-v4.54.0/modeling_glm4_moe.py','读指定区段：Q宽=heads*head_dim、QKV有bias但O无bias；先QK norm再部分RoPE。router用sigmoid，选择加correction_bias，混合权重取未加偏置分数再归一化缩放；共享专家每次参与。主模型只建num_hidden_layers，显式忽略layers.92/46额外键，普通前向未调用MTP；不能据此判所有权重异常都无害。未读44–88/396–453/549–556与外部helpers，未运行上游。',ranges=[[1,43],[89,205],[207,395],[454,548],[557,616]])
out=R/'research/reading/glm45-primary-files-v1.jsonl'
assert not out.exists()
out.write_bytes(('\n'.join(json.dumps(x,ensure_ascii=False) for x in rows)+'\n').encode('utf-8'))
print(json.dumps({'records':len(rows),'status_counts':{s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})}},ensure_ascii=False))
