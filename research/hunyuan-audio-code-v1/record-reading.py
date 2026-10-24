from pathlib import Path
import json,hashlib,gzip
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-code-v1'
notes={
'foley/hunyuanvideo_foley/models/hifi_foley.py':'Q/K视觉插值到音频N1（不取max），交错RoPE后恢复视觉原长，V不重采样；同步默认在首双流前加音频且单流调制使用sync+time。use_mmaudio_singleblock与REPA字段未被此类读取，未见REPA训练目标。非默认add=false留下未定义add_sync_layer，双true也有未定义add变量；不能宣称任意开关组合有效。',
'foley/infer.py':'完整CLI脚本：实际CSV读video/prompt而help写text；audio_length/batch_size参数未传入主路径。统一seed1只在main开始设置，跳过已有文件会改变后续随机消耗。返回audio[0]、保存WAV再合并；CPU选项不消除同步编码里的cuda硬调用。',
'foley/setup.py':'全文包构建脚本静态读，未执行setup；Apache-2.0与根社区LICENSE不同，保留冲突而不覆盖原协议。版本回退1.0.0；git依赖被转写/跳过，安装元数据不证明完整依赖兼容。',
'foley/hunyuanvideo_foley/constants.py':'常量AUDIO_FRAME_RATE=75但实际denoise取YAML的50；SigLIP8fps/Synchformer25fps，默认15秒与负提示noisy, harsh。常量定义存在不等于它实际控制运行。',
'foley/hunyuanvideo_foley/utils/helper.py':'全文通用辅助：to_Ntuple、merge、动态导入。实际小模块采用tuple帮助函数；其余不当成新的模型机制，动态导入/读取配置不会在检查中任意执行。',
'foley/hunyuanvideo_foley/utils/feature_utils.py':'25fps同步按16帧窗/8步滑动，每窗8特征；8秒200帧得到192同步特征。get_frames_av以当前解码帧补已跨过采样点，15秒边界使用>且默认不显式截帧。同步编码cuda硬调用。CLAP取last_hidden_state，负提示与视觉空特征组合成CFG条件。',
'foley/hunyuanvideo_foley/utils/media_utils.py':'全文merge使用ffmpeg复制视频、AAC并将第一音轨声道复制成双声道，无-shortest；输出双声道不是两个独立生成声道，音视频长度仍须实文件核。未执行ffmpeg或播放媒体。',
'foley/hunyuanvideo_foley/utils/model_utils.py':'全文加载/卸载和denoise路径。50Hz来自cfg，reverse=true使sigma1到0，模型收1000sigma；CFG拼两倍batch而一次入口调用，u+s(c-u)。解码B1T后audio[:, :samples]切了声道轴，未按末轴裁样本；strict=False只警告缺键。没有加载权重。',
'foley/hunyuanvideo_foley/utils/config_utils.py':'全文AttributeDict递归包装、sanitize及safe_load；不校验未知模型字段，故HF额外参数并非必然改变结构。get只对有限异常返回默认；当前检查不假定完整配置验证器。',
'foley/hunyuanvideo_foley/utils/schedulers/scheduling_flow_match_discrete.py':'全文调度器：Q个timesteps/Q+1 sigmas，默认1到0、dt负、直接加速度乘dt；没有内部反转速度符号。Euler由现有入口逐步驱动，其他多阶段分支虽读不当主配置已运行。整数游标被拒，set_timesteps不清begin_index。',
'foley/hunyuanvideo_foley/models/nn/posemb_layers.py':'全文RoPE网格为endpoint=False；实数cos/sin相邻重复，复数路径D/2。音画非交错分支可用freq_scaling，交错则序列2*audio_len；没有物理秒时间戳输入。',
'foley/hunyuanvideo_foley/models/nn/attn_layers.py':'仅读取导入和RoPE函数1—132、布局147—173、attention264—389；torch/vanilla形状BSHD转BHSD，bool真为可见。Flash辅助/独立Self/Cross类未全文读，未执行GPU后端。',
'foley/hunyuanvideo_foley/models/nn/embed_layers.py':'全文PatchEmbed1D卷积后BCN转BNC，patch整除断言；条件两层投影；时间嵌入t含1000尺度由上游提供。用于小组件检查，不代表加载大模型。',
'foley/hunyuanvideo_foley/models/nn/modulate_layers.py':'全文modulate在x为3D时仅保留2D shift/scale并unsqueeze，原本3D的参数反而设None。默认单流显式广播不经此helper，但FinalLayer调用该helper，需小反例核定；保留上游原字节不静默修。',
'foley/hunyuanvideo_foley/models/nn/mlp_layers.py':'全文包含普通MLP、FinalLayer1D和卷积MLP；FinalLayer投影和调制初始化零，可能遮住条件分支差异。ConvMLP先取2/3再向256倍数取整，不能简单将配置mlp_ratio乘dim当实际中间宽度。',
'foley/hunyuanvideo_foley/models/nn/activation_layers.py':'全文SwiGLU三线性，无bias；get_activation仅四种模式。小检查可直接使用真实Torch类，无需安装整套运行依赖。',
'foley/hunyuanvideo_foley/models/nn/norm_layers.py':'全文自定义RMSNorm先float均方再转回，权重可选；eps与PyTorch默认可能不同，不跨实现假定逐位相同。',
'foley/hunyuanvideo_foley/models/dac_vae/model/dac.py':'部分149—300：DAC构造参数来自checkpoint加载，continuous编码为分布，decode返回B1T张量；默认44100/离散构造参数不是实际48k连续checkpoint的配置。确认上层裁剪轴问题，未全文读其他编码器/解码器类。',
'auk/src/auk/model/cfm_edit.py':'全文：encode_text排除embedding层，逐层LN后softmax权重与可学scale，和论文无约束权重不同；撤声学只传flag，语义先编码且仍可含音频。dropout以Python random对整batch共用，loss对有效帧的全部特征求mean。采样CFG=c+s(c-u)，target-only ODE，返回ref+target；循环逐样本seed重置会共享噪声前缀。',
'auk/src/auk/model/flux2_edit.py':'全文：target/ref各自线性+卷积后沿时间拼接；drop ref是零原latent但经有bias投影，并非删除槽位。双流音频+语义joint、单流再concat；text cache只是投影，不是注意力KV。CFG条件/无条件batch成对，输出切掉text/ref前缀。',
'auk/src/auk/model/modules.py':'全文：卷积位置编码每层Conv后清padding；双流拼audio再text，用合并key mask并分别清输出无效位。SwiGLU中间宽是dim*ff_mult，第一投影双倍；torch注意力非因果且dropout_p0，外层输出dropout仍按模块模式。GPU实现只静态读。',
'auk/src/auk/model/utils.py':'全文exists、包可用检查、lens_to_mask；mask用arange<length，零长可形成全false，长度校验主要由调用者承担。',
'auk/src/auk/infer/infer_auk.py':'全文：同目录config/vae优先、强制torch注意力、删视觉塔但保留Thinker音频。Flash按config名称硬编码4步grid并覆盖用户采样参数，未从checkpoint metadata读取；Base不读保存grid。参考VAE采样先于sample内部seed，单seed不保证整条管线复现。时长ceil到50Hz，底层没有统一30秒校验。',
'auk/src/auk/infer/infer_cli.py':'全文：config必须与ckpt同目录；入口不启用PE。无audio只给gen_text可通过初检，但get_gen_duration无参考返回None后生成只1潜帧；CLI帮助不等于实际估时长。命令未执行。',
'auk/src/auk/infer/pe.py':'部分1—111、714—892、1103—1303、1532—1594、1713—1862、1953—2062。PE外部LLM/ASR未运行；速度/幅度snap离散，_as_float未显式拒非有限。时长不是统一纯UTF8比：混语加权、短文速度/F5帧量化、内容编辑用中文字符/英文词估时长。round50Hz再nextafter避免上层ceil多1；VAD/耳语归一化会改变输入范围。',
'auk/src/auk/train/train.py':'全文：dataset只把非assistant消息给条件，target duration预算不含ref与text。动态批0.3—30秒，而报告1—35秒；保存model/EMA/optim/scheduler/update不保存RNG，恢复跳过batch不等同精确续跑。val将每批标量按B重复再聚合，非全局有效标量均值。',
'auk/src/auk/train/distill/common.py':'全文prepare_batch在no_grad下用教师语义融合，实际encoded输入各一次；指标分sum/max/mean分组reduce。不能把分离loss权重0说成避免了该样本的全部前向。',
'auk/src/auk/train/distill/initializer/consistency.py':'全文：teacher conventional u+3(c-u)，与CFM strength2的c+2(c-u)代数相同；时间对按noise-level映射为数据t。两次学生使用相同dropout随机状态，CPU fork_rng需明确环境适配。距离先逐例掩码L2范数再按dt加权，不是普通MSE。',
'auk/src/auk/train/distill/initializer/train.py':'全文：共享冻结Qwen，layer融合冻结，仅Transformer优化；launcher cfg3进入初始化。不含人类偏好与生成RL实现。resume恢复epoch而未恢复epoch内位置/RNG；编号快照以with_training_state=false写，不能当model_last继续训练。',
'auk/src/auk/train/distill/initializer/trainer.py':'全文：AdamW仅student transformer，weight_decay0，EMA共享教师编码器；主恢复点有optimizer/scheduler/epoch但无RNG，编号输出缺训练态。step中GPU内存接口不作为CPU可运行保证。',
'auk/src/auk/train/distill/dmd/system.py':'全文：task_routing默认关时DMD与回归都全1；开时ss/music/fisher仅回归、fake和DMD权重0但仍计算前向。weighted_mse全有效标量池化，reg使用逐例平均。CA/DM独立噪声与t、APG正交投影，归一再加权、detach目标；simulation_free默认为真实目标加噪的单点训练。',
'auk/src/auk/train/distill/dmd/train.py':'全文：默认initialized_student_path=None从teacher直接起步，layer融合冻结；明确传阶段一文件才能复用。任务路由由dataclass默认false，launcher未覆盖。恢复循环从epoch头开始，未记录批内游标；编号快照只部署字段。',
'auk/src/auk/train/distill/dmd/trainer.py':'全文：每次批次fake更新，累计5次后student更新；prepared条件来自teacher。optimizer/scheduler/EMA及计数/epoch可保存，未保存RNG与批内位置。全零路由损失不代表优化器历史动量也自动停止；本批不宣称逐位训练恢复。',
'auk/scripts/train.sh':'全文脚本只阅读不执行；8GPU启动器、2700帧/8样本、100 warmup、bf16与seed666，环境与路径是示例，不是本项目已使用资源。',
'auk/scripts/train_init.sh':'全文脚本不执行；CFG3写入启动参数，未覆checkpoint_every_n_layers；原路径是上游示例，不能当已具备数据。',
'auk/scripts/train_dmd.sh':'全文脚本不执行；initialized_student_path空且无task_routing参数，不能直接声称此默认脚本执行报告两阶段+分流配方。',
'auk/src/auk/model/vae/bigvgan_flow_vae.py':'全文：conv_pre kernel7非因果对应三latent帧前视，后续因果要看依赖。编码采样latent并按global_mean与sqrt(global_log_std)标准化，名字不是计算式；生成不经过flow。公开forward的Normal(z_p,exp(logs_q)) KL与论文密度式不同，不能当同一估计器。',
'auk/src/auk/model/vae/modules/commons/layers.py':'全文：非因果Conv使用对称get_padding，因果显式左补；因果反卷积kernel=2stride并去末stride。仅核这些时域算子，不扩写整个VAE已验证。',
'auk/src/auk/model/vae/modules/vits/flows.py':'全文：默认4个mean_only加性耦合交替Flip，logs=0/logdet0，block丢弃logdet；可逆不等于公开KL表达式就是论文MC密度。WN卷积/门控/残差各有mask，未用外部权重。',
'auk/src/auk/infer/pe.config.yaml':'部分1—155：外部分类/改写提示与runtime时长、VAD/耳语配置。提示倾向近似单任务并对多意图取主要项，不是用户全部复合要求已执行；参数只是参考数据。其余模板池和任务配置未全文读。'
}
partial={
'foley/hunyuanvideo_foley/models/nn/attn_layers.py':[[1,132],[147,173],[264,389]],
'foley/hunyuanvideo_foley/models/dac_vae/model/dac.py':[[149,300]],
'auk/src/auk/infer/pe.py':[[1,111],[714,892],[1103,1303],[1532,1594],[1713,1862],[1953,2062]],
'auk/src/auk/infer/pe.config.yaml':[[1,155]]}
trees={}
for fam in ['foley','auk']:
 b=(R/f'.references/hunyuan-audio-primary-v1/{fam}/tree.json').read_bytes();j=json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b);trees[fam]={x['path']:x['sha'] for x in j['tree'] if x['type']=='blob'}
rows=[]
for path,note in notes.items():
 p=C/path;b=p.read_bytes();fam,sub=path.split('/',1);blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();assert blob==trees[fam][sub]
 n=len(b.splitlines());ranges=partial.get(path,[[1,n]])
 rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob,'bytes':len(b),'lines':n,'ranges_read':ranges,'status':'partial_text_read' if path in partial else 'full_text_read','observation':note,'execution_credit':'none_from_reading'})
with (R/'research/reading/hunyuan-audio-code-files-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
with (D/'source-identities-v2.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print({'files':len(rows),'full':len(rows)-len(partial),'partial':len(partial),'git_blobs_verified':len(rows)})
