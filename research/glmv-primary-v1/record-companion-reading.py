"""Record actual text/JSON/template readings and explicitly mapped duplicates."""
from pathlib import Path
import collections
import hashlib
import json

R = Path(__file__).resolve().parents[2]
O = Path(__file__).resolve().parent
M = R/'research/manifests/glmv-primary-v1.json'
m = json.loads(M.read_bytes())
hf_notes = {
 'config.json': {
  'GLM-4.1V-9B-Thinking': '40层4096宽32Q/2KV，64K，vision24层patch14/merge2/temporal2；图像ID151343，思考版vision model_type为glm4v_vision。',
  'GLM-4.1V-9B-Base': '同思考版主体数值但vision model_type为glm4v；不能把两配置字节相同处理。未加载架构验证。',
  'GLM-4.5V': '46层96Q/8KV、head128、128路由专家取8另1共享，64K；图像ID换151363，rope_theta10000；vision中间宽10944非9B的13696。',
  'GLM-4.6V': '131072上下文、rope_parameters theta500000，版本5.0.0rc0；与4.5V配置字段布局不同，不能只改model_id复用所有读取器。',
  'GLM-4.6V-Flash': '40层32Q/2KV密集语言路径，131072、theta500000；image151363；text_config EOS不含151348但generation文件含，静态不一致。'},
 'preprocessor_config.json': { 'default': 'patch14/temporal2/merge2、均值方差、size两值12544/9633792完整核；shortest_edge名不直接说明单位，处理器源码尚未读，不把其解释成线性像素。4.1/4.5类Glm4v，4.6类Glm46V；数值相同不证明实现相同。'},
 'generation_config.json': {
  'GLM-4.1V-9B-Thinking': '采样p.6/k2/T.8，四EOS含151348即旧answer结束；版本4.57.1。',
  'GLM-4.5V': 'do_sample真但k1/p.0001/T1，不能把纸面RL top_p1当该发布生成默认。三EOS无151348。',
  'GLM-4.6V': 'p.6/k2/T.8三EOS，版本5.0.0rc0。',
  'GLM-4.6V-Flash': '与4.1V旧文件字节相同；当前tokenizer中151348已是code_middle，静态错配值得在推理前检查；不声称实际触发截断。'},
 'chat_template.jinja': {
  'GLM-4.1V-9B-Thinking': '33行全部：只system/user/assistant分支；user图视频占位与metadata，生成前缀assistant；没有tool分支或enable_thinking开关。',
  'GLM-4.5V': '118行全读；nothink追加user与空think前缀；最后user之前旧reasoning清空，最后之后可保留；XML工具参数要求mapping，工具非字符串分支无多媒体类型识别。模板文字仅资料。',
  'GLM-4.6V': '141行全读；工具返回迭代列表新增text/image/image_url/video/video_url占位，仍需processor提供实际像素；相邻tool共享observation头。工具调用存在4.5模板不等于4.5具4.6原生多媒体工具能力。',
  'GLM-4.6V-Flash': '与完整已读4.6模板逐行diff覆盖全文件，仅少一条中文注释；静态语义相同，不声称渲染或tokenize。'},
 'tokenizer_config.json': {
  'GLM-4.1V-9B-Thinking': '218行JSON全部值以无损紧凑序列化阅读；think/answer/box有专用added ID但special假，不能期待skip_special_tokens自动清理。',
  'GLM-4.1V-9B-Base': '全diff只把151347即answer开头的special置真，其余与思考版相同；独立记录而非完全重复。',
  'GLM-4.5V': '327行JSON全部值已读；think/tool XML/box为special假，nothink真；image/video decoder假但additional_special_tokens列有同名，实际加载行为需运行核。model_max_length128000与配置65536不同，不能按一个字段许诺128K能力。'},
 'README.md': {
  'GLM-4.1V-9B-Thinking': '110行文字/代码全读；MIT元数据、64K/4K声明、28表23与18旧口径；pip下界无引号需注意shell，decode保special；外链logo/rl/bench未看，示例图未下载，代码未运行。',
  'GLM-4.1V-9B-Base': '60行文字全读；Base卡大段仍介绍Thinking和其分数，不能把Thinking成绩给Base。三个外链图未看。',
  'GLM-4.5V': '265行全读含引用作者表；42大表与28小表分开，0..1000框，训练示例JSON含未转义换行并非合法JSON。思考不存数据的笼统说法与样例/模板最后user后保留需区分；4外链图未看。',
  'GLM-4.6V': '157行全读；106B/9B两路、128K、原生视觉工具与检索插图不等于像素生成；榜单推荐16K输出而正文实验8192不同。MIT元数据；两外链图和博客未读。',
  'GLM-4.6V-Flash': '以已读4.6卡加全部diff阅读：模型类改密集、model路径换Flash、标题仍4.6V，共159行含末行EOL差异；外链媒体仍未看。'}
}
repo_notes = {
 'README.md': '全18412B文字/表/代码/引用读；2026-09-02停止维护声明与10-17head分别保留；当前5.3Flash入口未读；v0.5.13+与requirements5.13.0对不上；任务相关旧4.1/4.5模板/box/许可核对，三图未看，demo/GUI完整实现不计已读。',
 'LICENSE': '完整Apache-2.0正文1—9节和附录，Copyright2026 Z.AI；不同于五HF卡MIT标记、论文CC-BY4.0，按资产分别登记，未把仓库许可证传播到全部权重。',
 'requirements.txt': '11项全读，torch>=2.10、transformers>=5.13.0等当前开发入口；非2025报告锁，不安装、不把版本下界当已验证环境。',
 'glmv_reward/README.md': '全部158行文字/代码/配置/引用已读；需外部API key只是其用法非本项目指令；math示例同标签答案不等于本机执行；logo未看，全部verifier清单不等于各实现读完。',
 'glmv_reward/pyproject.toml': '完整依赖/构建/mypy/poe；Python>=3.10和editdistance等固定兼容范围；没有安装及调用远端LLM。',
 'glmv_reward/src/glmv_reward/utils/text.py': '全部函数读；有效LaTex box优先于自定义box，未闭合丢弃，自定义嵌套只取外层（docstring每对说法不符）；重复检测存hash存在碰撞理论边界，protect_template只防format花括号非提示注入防护。',
 'glmv_reward/src/glmv_reward/verifiers/ocr_verifier.py': '完整提取/judge/fallback读；开头必须think闭合、唯一box；去空格换行但非全部Unicode空白，默认大小写敏感；双空规范化后maxlen0可能除零（静态路径），包装层是否拦截未知。阈值/可选LLM多数票意味着非纯连续编辑距离。fallback字符串含1.0即加分，无完整严格解析，尚未请求。',
 'glmv_reward/src/glmv_reward/configs/verifiers/ocr.py': '完整msgspec字段；默认fallback真但缺key/url/template不会调用；不能把开关真等于实付费请求。',
 'glmv_reward/tests/utils/test_boxed_content.py': '完整参数化测试读：截断LaTex、尾部截断、嵌套/双box与CountingVerifier；pytest/counting依赖未获取运行，本批不称上游测试通过。'}
rows=[]
seen={}
diff_paths={
 'hf/GLM-4.1V-9B-Base/tokenizer_config.json':'hf/GLM-4.1V-9B-Thinking/tokenizer_config.json',
 'hf/GLM-4.6V-Flash/chat_template.jinja':'hf/GLM-4.6V/chat_template.jinja',
 'hf/GLM-4.6V-Flash/README.md':'hf/GLM-4.6V/README.md'}
sources=m['sources']
# Preserve acquisition order, except guarantee Thinking anchors precede Base.
for s in sources:
 path=s['path']; rel=path.split('.references/glmv-primary-v1/')[1]
 if rel=='paper-v6/paper.pdf':continue
 raw=(R/path).read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==s['sha256']
 status='full_text_read';anchor=None
 if rel.startswith('hf/') and not rel.endswith('metadata.json'):
  _,name,fn=rel.split('/'); note=hf_notes[fn].get(name,hf_notes[fn].get('default',''))
  if rel in diff_paths:status='full_text_via_read_anchor_and_complete_diff';anchor=diff_paths[rel]
  elif sha in seen:status='duplicate_bytes_mapped';anchor=seen[sha]
  if not note:note='与已读锚点逐字节相同；沿锚点教学观察，不新增全文信用。'
 elif rel.startswith('GLM-V/') and rel[6:] in repo_notes:note=repo_notes[rel[6:]]
 else:
  status='selected_metadata_read'
  note='只核来源身份/版本/时间/文件清单或摘要入口；不把JSON树、HTML壳或摘要当模型全文。'
 if status=='full_text_read':seen[sha]=rel
 rows.append({'path':path,'url':s['url'],'sha256':sha,'bytes':len(raw),'lines':len(raw.splitlines()),
              'read_date':'2026-10-22','status':status,'duplicate_or_diff_anchor':anchor,
              'notes':note,'execution':'static only; no upstream code, tokenizer or model executed'})
out=R/'research/reading/glmv-primary-files-v1.jsonl'
assert not out.exists()
out.write_bytes(('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n').encode())
old=json.loads((R/'research/glm45-primary-v1/prior-reading-reconciliation.json').read_bytes())
records=[v for v in old['records'] if 'GLM-4.1V-Thinking/' in v['record']['path']]
assert len(records)==3
for v in records:assert hashlib.sha256((R/v['ledger']).read_bytes()).hexdigest()==v['ledger_sha256']
(O/'prior-reading-reconciliation.json').write_text(json.dumps({'scope':'metadata and source-ledger hashes only; no new full-read credit',
 'new_full_reading_credit':0,'records':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
counts=dict(collections.Counter(r['status'] for r in rows))
(O/'file-reading-counts.json').write_text(json.dumps(counts,indent=2)+'\n',encoding='utf-8')
print(json.dumps(counts))
