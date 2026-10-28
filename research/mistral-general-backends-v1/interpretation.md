# 配置名字相同，数据经过的代码也要看清

本批固定vLLM v0.32.0提交`5df63a7203cdb9328d824a27b682e77c7b9928be`、mistral-common v1.13.0提交`df71fdd07de23091c9fd1c57f91d6d8ae54479be`。HF比较沿用上一阶段Transformers v5.21提交`dded62b5e641816d552098b1b8de578d17121740`。这是采用代码与有限机制检查，未安装/启动vLLM、加载权重或运行完整tokenizer。

## Medium的两个-1为什么不是图像序列规则

Medium3.5 `params.json`的vision_encoder中，image_break_token_id和image_end_token_id写为-1。若只读这一处，很容易误以为每行图像patch后不再插入分隔符。实际原生路径使用另一组输入：

1. 固定[tekken.json](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/blob/22b2b868a15677cfa6061277ed2f653d1349a9ab/tekken.json)的image配置是patch14、最大边1540、merge2，special_tokens显式列rank10/12/13及对应IMG、IMG_BREAK、IMG_END。
2. `Tekkenizer.__init__`按token_str→rank建立字典；`load_image_encoder`用三个字符串查这个字典，不读取模型params中的两个-1。
3. `ImageEncoder`按每行图像token加break、最后一个改end构造序列；V3的图像chunk编码将其tokens原样并入消息，V15沿用这一路径。
4. vLLM原生Pixtral processor从`instruct.mm_encoder.special_ids`取得这三个编号，mm_encoder是image_encoder的兼容别名。图像token已由模板路径插入时，processor只核查占位，不再插入第二遍。

因此，已核路径支持“Medium仍有行/末尾标记”，不支持“两个-1关闭分隔符”。55×29像素的例子经grid计算为2×2个合并patch，token序列为`10,10,12,10,10,13`，其中四个10对应视觉特征，另外两个位置是文本侧分隔符。方形1540图的上界是3025个特征token、3080个图像序列位置。[common图像实现](https://github.com/mistralai/mistral-common/blob/df71fdd07de23091c9fd1c57f91d6d8ae54479be/src/mistral_common/tokens/tokenizers/image.py)、[vLLM processor](https://github.com/vllm-project/vllm/blob/5df63a7203cdb9328d824a27b682e77c7b9928be/vllm/transformers_utils/processors/pixtral.py)。

本批只读取tekken的指定配置与三个特殊条目，130072普通词条未读。测试以原创内存图做尺寸/token布局检查，图像插值和归一化替换为零数组，故不声称像素预处理、完整chat编码或视觉模型已验证。

另一个真实边界是缩放舍入：native common用round并至少保留1像素；已核vLLM HF grid估计用floor。1550×29的输入分别得到55×2和55×1。这个例子说明路径差异可以改变占位长度；还不是两端整条视觉推理结果的对比。正式教学命令应固定一个处理路径，不能把两套processor互换后继续声称输入完全相同。

## HF与原生RoPE比较应列出四项

至少分别列出逆频率、cos/sin幅度、attention score系数、query位置温度。只看到两边都写YaRN，不能得出它们等价。

|固定版本与配置|逆频率比较|cos/sin幅度|score系数|结论边界|
|---|---|---:|---:|---|
|Small4 HF|与本表原生路径相同|1|0.19496949473302969|HF Mistral4额外乘mscale_all_dim对应平方因子|
|Small4 vLLM native|与本表HF路径相同|1|0.08838834764831845|apply_scale=false→attention_factor1→deepseek_llama_scaling分支|
|Medium3.5 HF|与本表原生路径相同|1.4158883083359672|0.08838834764831845|已包含官方mscale_all_dim修复|
|Medium3.5 vLLM native|与本表HF路径相同|1.4158883083359672|0.08838834764831845|普通YaRN分支缺mscale，落入默认幅度计算|

Small4上述score系数比为2.2058280296038424。该结果来自实际配置映射、源码AST分支及标量/频率函数，保留为采用限制。没有加载两种格式的权重、检查转换中是否已做补偿，不能据此宣称预训练输出必然不一致，更不能随意把某个系数改成另一个“修复模型”。正式页可讲各自路径，跨后端质量/速度比较需要完整同权重、同输入实验。

vLLM的GPTJ式RoPE输出仍按偶奇交错排列，HF Mistral4的interleave函数输出为两半；同一个置换同时作用Q和K可保持点积。小tensor检查通过`[0,2,1,3]`重排对齐，而原数组直接比较失败。Dense Mistral原生q/k权重加载又会做相应排列变换，标量量化scale不进行行重排。不能仅看两个tensor字节排列不同就说注意力公式不同。[vLLM RoPE分派](https://github.com/vllm-project/vllm/blob/5df63a7203cdb9328d824a27b682e77c7b9928be/vllm/model_executor/layers/rotary_embedding/__init__.py)。

位置温度的有限测试在0、8191、8192、16384、262143处逐项一致；这只是同一函数的数值检查，不是长文本质量。MLA wrapper向后端传归一后的kv latent与旋转key，CUDA内核、分页缓存分配、采样接受和吞吐仍未执行。CPU入口有custom op时，我们只调用明确提取的native静态函数，不冒称完整vLLM CPU运行。

## EAGLE额外花在哪里

Medium draft的原生架构经EAGLEConfig变为EagleMistralForCausalLM；Small4/Large3走EagleMistralLarge3ForCausalLM。它们都先把输入嵌入和target隐藏状态拼成2H，再投影回H。DeepSeek EAGLE另有enorm/hnorm的实现不应套过来，注册表和配置命名映射已分别核过。

Small4的两层draft原生moe=null，经适配器得到兼容MLA的占位MoE配置，但first_k_dense_replace=2使两层仍为dense。wrapper把层编号偏移到target后面时，也把这个阈值同量偏移；漏掉阈值偏移会把dense draft误选为MoE。固定实现没有这个遗漏。

|辅助模型|层数|除共享IO外的参数几何估计|其中2H→H融合矩阵|每token全部draft层的KV元素|
|---|---:|---:|---:|---:|
|Small4 EAGLE|2|391666176|33554432|640|
|Medium3.5 EAGLE|2|3070291968|301989888|4096|
|Large3 EAGLE|1|11653176320|102760448|576|

这些是按固定配置和已读模块结构的逻辑参数估计，未加载safetensors核shape，也未折算FP8 scale、临时激活或CUDA峰值显存。Large3的单层仍含大专家库，所以“只有一层”不等于很小。名字中的675B指目标型号，不能拿来当draft新增参数数目。

实际共享要看loader：PP条件、是否自带IO、权重是否相同、宽度是否相同均可能改变选择。小fixture通过真实共享方法验证了对象引用相同，宽度不符时则不共享。没有把加载器返回的“已加载参数名”集合当作权重真的读过。draft attention backend独立选择，KV dtype可单独覆盖，也不能默认沿用target的配置。[加载/共享方法](https://github.com/vllm-project/vllm/blob/5df63a7203cdb9328d824a27b682e77c7b9928be/vllm/v1/spec_decode/llm_base_proposer.py)。

draft最大序列长度与位置缓存上限也不同：运行上限可以显式缩为64K，默认取target/draft较小者；position embeddings可能为避免缓存索引越界而提升到target的位置空间。两项都不能证明长上下文质量。`num_speculative_tokens=3`是草拟数量设置，不是每轮必定接受3个，也不能保证提速。当前没有运行接受采样或测量其分布。

## 工具ID仍是应用的责任

native V13/V15要求应用消息提供tool_call_id，但不把ID本身写入模型tokens。有限方法测试中两个不同ID得到相同分隔符与内容序列，缺ID则拒绝。正式应用仍需按ID对应结果，不能因token中不含ID就删掉API层关联。测试文字编码采用UTF-8字节fixture以观察控制流，不是Mistral真实token编号；完整validator/normalizer/codec未跑。

## 下一步可以进入自足实验

与教学直接相关的后台路径已形成固定来源、明确范围和有限证据，剩余整模型/GPU等价性留为上述限制，不把制作扩展成全vLLM/所有模型审计。下一步按上一阶段已完成设计落地Lab162修订单A包，接三类正式页面，再续Magistral与整书范围。任何性能/完整模型结论都须另有实际运行证据。
