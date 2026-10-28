"""Persist reading observations carried across the same ongoing Goal turn."""
import json
from pathlib import Path
D=Path(__file__).resolve().parent
p=D/'read-notes.json'; data=json.loads(p.read_text('utf8'))
groups={
 'Mistral-Large-3-675B-Base-2512/params.json':'61行全读；61层同Instruct几何，另外max_seq_len262144，与max_position294912分开。',
 'Mistral-Large-3-675B-Instruct-2512-Eagle/params.json':'47行全读；1层、dense前置0、同MLA/MoE几何，无视觉；辅助draft max_seq_len16384与294912位置配置不同。',
 'Mistral-Large-3-675B-Instruct-2512-NVFP4/params.json':'112行全读；W4/A4局部动态group16，排除全部attention、router、视觉、IO，cache_scheme null，不能按全参数半字节。',
 'Mistral-Large-3-675B-Instruct-2512-BF16/params.json':'60行全读；同主体几何，无quant、无max_seq_len字段。',
 'Mistral-Large-Instruct-2411/config.json':'25行全读；88层12288宽，96Q/8KV、head128，FFN28672，词表32768，不绑定，131072位置。',
 'Mistral-Large-Instruct-2411/params.json':'12行全读；原生显式131072，不能误用adapter缺省128000。',
 'Mistral-Small-Instruct-2409/config.json':'26行全读；56层6144宽，48Q/8KV、head128，FFN16384，词表32768，32768位置。',
 'Mistral-Small-Instruct-2409/params.json':'12行全读；与HF核心几何相符，rope1e6。',
 'Mistral-Small-24B-Base-2501/config.json':'26行全读；40层5120宽，32Q/8KV、head128，因此注意力内部4096不等于残差5120；FFN32768，V131072，不绑定。',
 'Mistral-Small-24B-Base-2501/params.json':'13行全读；rope1e8，max_seq_len/max_position均32768。',
 'Mistral-Small-3.1-24B-Base-2503/config.json':'46行全读；131072，rope1e9；视觉24层1024宽patch14、merge2。内外tie字段均缺失，不能据默认推断实际权重共享。',
 'Mistral-Small-3.1-24B-Base-2503/params.json':'30行全读；原生未给tie字段，vLLM默认false；视觉FFN4096、16头。',
 'Mistral-Small-3.2-24B-Instruct-2506/config.json':'46行全读；与2503几何同，transformers_version4.52.4。',
 'Mistral-Medium-3.5-128B-EAGLE/params.json':'32行全读；2层dense GQA辅助模型，无视觉；YaRN64/apply_scale true。',
 'Mistral-Small-4-119B-2603-eagle/params.json':'35行全读；2层dense MLA，moe=null，无视觉；1M/YaRN128。',
 'Mistral-Small-4-119B-2603-NVFP4/params.json':'117行全读；组名NVFP4A16但input_activations字段num_bits4，不能按名字推成16位；排除attention/router/视觉/IO，cache null。',
 'Mistral-Medium-3.5-128B/processor_config.json':'31行全读；HF PixtralProcessor使用IMG_BREAK/IMG_END字符串，原生params却-1，需沿序列化核实；patch14/merge2/最长1540。',
 'Mistral-Small-4-119B-2603/processor_config.json':'32行全读；Fast图像处理器、data_format；分隔符与Small4原生12/13一致。',
 'Mistral-Small-3.1-24B-Base-2503/processor_config.json':'8行全读；PixtralProcessor及图像分隔符。',
 'Mistral-Small-3.1-24B-Base-2503/preprocessor_config.json':'31行全读；Fast、CLIP归一化、patch14/merge2、最长1540。',
}
for k,v in groups.items():data['full_files']['hf/'+k]=v
for repo,note in {
 'Mistral-Large-Instruct-2411':'6行，BOS1/EOS2，4.46.2。',
 'Mistral-Small-Instruct-2409':'6行，4.45dev。',
 'Mistral-Small-24B-Base-2501':'6行，4.49dev，没有sample开关。',
 'Mistral-Small-24B-Instruct-2501':'8行，temperature0.15/do_sample true。',
 'Mistral-Small-3.1-24B-Base-2503':'6行，4.50dev。',
 'Mistral-Small-3.2-24B-Instruct-2506':'8行，temperature0.15/do_sample true，4.52.4。',
 'Mistral-Medium-3.5-128B':'7行，max_length262144，pad11。',
 'Mistral-Small-4-119B-2603':'7行，max_length1048576，pad11。',
}.items():data['full_files']['hf/'+repo+'/generation_config.json']='全读；'+note
data['mapped_files_changes_actually_read'].update({
 'hf/Mistral-Small-4-119B-2603/README.md':'502行，从Large3 Instruct映射289行，213变化实际读。标题A6B/正文6.5B；none/high；卡片images/lcr/livecode/aime可补博客缺图，但尚未看像素。vLLM配置256K、tp2，不能由checkpoint1M推验证长度；继承eval与zip风险。',
 'hf/Mistral-Medium-3.5-128B/README.md':'660行，从Small4映射412行，248变化实际读。明确旧HF配置有长上下文退化并给修复commit c4be198050fb5789774a55b92ed697becfbf20ae，须核具体差异；Modified MIT。Vibe配置只是产品示例，无执行授权；vLLM/SGLang例未执行，SDK reasoning字段不泛化。',
})
data['prior_exact_aliases']={
 'hf/Mistral-Large-3-675B-Instruct-2512/processor_config.json':{
   'canonical':'.references/ministral3-adopted-v1/hf/Ministral-3-8B-Instruct-2512/processor_config.json',
   'observation':'42行本轮再次全读，字节别名沿用旧范围，不重复计新通读；alias路径在封存时核对。'}
}
data['known_unread']=['Files not named in full/mapped/scoped records remain unread; acquisition alone earns no reading credit.','New README image pixels','Large2407 gated configuration and unattempted subsequent files']
p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
print('Preserved full and mapped observations; no new reading claimed by execution.')
