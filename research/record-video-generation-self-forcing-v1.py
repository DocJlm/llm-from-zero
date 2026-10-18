"""Record completed Self Forcing paper and selected source reading, with exact evidence scope."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading'


def verify(r):
    b=(ROOT/r['path']).read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']


def main():
    primary=json.loads((ROOT/'research/manifests/multimodal-video-generation-self-forcing-primary-v1.json').read_bytes())
    observations=[
      (1,'51ad45','摘要及引言：自生成历史与真实历史的分布差异；AR连续扩散不必经过VQ，文中对AR旧方法的概括不扩大为所有AR模型定理。'),
      (2,'51ad45','图1逐项看过TF/DF/SF的历史来源及目标分布。SF在训练中rollout，不能由摘要推成所有训练/推理细节完全相同；17FPS是作者H100历史实验。'),
      (3,'51ad45','相关工作区分未来预去噪的rolling方法与严格因果生成过程；任意联合概率仍可链式分解，不把作者过程分类误写成概率论例外。此页开始AR条件乘积定义。'),
      (4,'ca89be','图2实际mask：TF带clean/noisy两套位置，DF不同帧噪声，SF只拿历史cache与当前块；frame符号可代多帧chunk。因果媒体结构不等于当前块内必须逐token自回归。'),
      (5,'ca89be','算法1每序列随机退出步s，仅退出前向保梯度、前面去噪与KV构建无梯度；算法2推理做完T步。随机提前退出的训练不是与全T推理逐项同分布，也不是完整BPTT梯度。DMD为反向KL。'),
      (6,'ca89be','SiD/Fisher与GAN/JSD目标区分；泛写D(pdata||pθ)不覆盖DMD方向。rolling cache O(TL)省略空间/层/头等固定维度，仅缓存计算模型，不证明无限质量或整进程内存常数。首图latent退出窗口需训练适配。'),
      (7,'cd5e02','图3缓存重算vs驱逐；Wan2.1-1.3B四步、chunk3潜帧，先16k ODE对初始化。GAN用了14B合成70k视频；DMD/SiD data-free仍需预训练教师和文本，不是无资源训练。吞吐与首帧延迟分别评价。'),
      (8,'cd5e02','表1页图逐行核：chunk17FPS/.69s、frame8.9FPS/.45s，低延迟与足以支撑16fps是两回事；总分最高不代表quality每项最高。图5仅静态三时刻，未播放视频或测量本地性能。'),
      (9,'cd5e02','表2含50×2与4步、三分布目标，所有子分数非一概提升；rolling KV10秒重算4.6/适配16.1FPS均作者结果。不同attention内核使并行/串行比较有实现条件，不能泛称串行更快。'),
      (10,'f29bba','图6原作者时间/质量曲线只作所列条件证据。讨论承认超训练时长仍退化，截断梯度限制长依赖；不把对并行训练局限的讨论当作TF无法达到正确联合分布的数学证明。'),
      (11,'f29bba','参考3—23，含SVD/DF/SkyReels/FlexAttention/Mamba等；仅读此页书目，不新增这些引用全文信用。'),
      (12,'f29bba','参考24—44，含VDM/VBench/Flow/Pyramid/FIFO等；不把引用的工具和数据集全列为本书采用任务。'),
      (13,'3f68c8','参考45—65，Flow Matching/Rectified Flow/SiD/DiT及曝光偏差等定位；只读参考条目。'),
      (14,'3f68c8','参考66—87，rolling/Wan/长上下文/误差分析/历史引导；Wan报告仍未因引用而通读。'),
      (15,'3f68c8','参考88—109含StreamingLLM/CogVideoX/CausVid/FramePack等；这些书目不等于源码或正文阅读。'),
      (16,'1d40ec','附录A shift5、四步1000/750/500/250，prompt过滤/扩写、64H100训练。印刷前向系数与式1数据预测和t1000起于噪声的约定不一致，采用实际FlowMatchScheduler和wrapper核对，不照抄。DMD score梯度和预处理权重不能省略后再称普适精确等价。'),
      (17,'1d40ec','表3DMD教师14B/critic1.3B、lr2e-6/4e-7，SiD/GAN不同；GAN batch768和有限差分正则。式3stop-gradient为代理梯度；SiD采用α1而非对应Fisher推导的.5；不混成一个通用损失。'),
      (18,'d9d7e6','图7首chunk可见性消融是静态图例，图8雷达说明frame版本更动态但时间一致性较差；社会影响段已读，不新增实际视频或指标实测。'),
      (19,'d9d7e6','附录E每个MovieGenBench的1003prompt一名评审、二选一合并视觉质量与提示遵循；图9界面文字/样图已看，不等于实施用户研究。')]
    rows=[]
    for n,tool,note in observations:
        p=primary['pages'][n-1]
        for key in ['text','image']:verify(p[key])
        rows.append(dict(revision='2506.08009v2',page=n,state='text_and_rendered_page_read',text=p['text'],image=p['image'],
            observation=note,tool=tool,credit_excludes=['cited papers','linked videos','full repository','trained model runs']))
    path=OUT/'multimodal-video-generation-self-forcing-paper-v1.jsonl';assert not path.exists()
    path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    man=json.loads((ROOT/'research/manifests/multimodal-video-generation-self-forcing-code-v1.json').read_bytes())
    files={r['source_path']:r for r in man['files']}
    selected=[
      ('LICENSE',[[1,201]],['e80b05'],'Apache2.0全条文；末尾仍为上游版权占位模板，保留原件、不虚构作者年份声明。'),
      ('README.md',[[1,109]],['972833'],'官方Linux/24GB/64GB是其测试条件；未安装/执行命令、下载模型/观看视频。8卡16小时是作者推测而非本项目测量。'),
      ('configs/default_config.yaml',[[1,20]],['dbd6f6'],'默认same_step_across_blocks true、21潜帧、context_noise0、81输出帧；不同单位不能混用。'),
      ('configs/self_forcing_dmd.yaml',[[1,51]],['dbd6f6'],'DMD教师14B、四步warp/shift5、perGPU1/global64、chunk3、flow目标；wandb值为占位符非凭据，不执行服务。'),
      ('pipeline/self_forcing_training.py',[[1,267]],['dbd6f6'],'随机退出、非退出步no_grad、最终21潜帧才保梯度、输出后以context噪声刷新cache。same_step true末尾含cuda；generate_and_sync_list仍无条件broadcast，不能当CPU无分布式入口。'),
      ('pipeline/causal_inference.py',[[1,312]],['972833','bafdd3'],'每块走全部去噪步，再以context时间刷新KV；重复新请求清cache索引/文本cache。该入口分配全部output并在循环后解码，因此KV有界不代表全管线流式/常内存。'),
      ('utils/scheduler.py',[[1,194]],['dbd6f6'],'实际FlowMatch为(1−σ)clean+σnoise、target=noise−clean，与VP v不同；查最近离散时间，extra_one_step排除0，必须核context0实际落点；通用VP转换接口不代表当前流实现使用同一公式。'),
      ('utils/wan_wrapper.py',[[1,311]],['972833'],'实际flow转clean为x_t−σ*flow；scheduler shift/最小σ/1000表由这里设定。T5/VAE仅包装已读，基础实现/权重未读；文本padding归零，VAE16通道逐通道均值/方差。'),
      ('wan/modules/causal_model.py',[[1,346]],['bafdd3','e80b05'],'读到CausalHead构造开头；完整CausalWanSelfAttention：全局时间RoPE、同current_start覆写、仅新块溢出滚动驱逐、可选sink。不能将这些行数当1058行全文件；外部attention核/模型主体未读。')]
    code=[]
    for name,ranges,tools,note in selected:
        r=files[name];verify(r)
        code.append(dict(source=r,read_ranges=ranges,read_lines=sum(b-a+1 for a,b in ranges),full_file_read=ranges==[[1,r['lines']]],tools=tools,observation=note))
    path=OUT/'multimodal-video-generation-self-forcing-code-v1.json';assert not path.exists()
    path.write_text(json.dumps(dict(commit=man['commit'],files=code,read_lines=sum(r['read_lines'] for r in code),
        whole_files=sum(r['full_file_read'] for r in code),full_repository_read=False,acquisition_status_is_historical=True),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    discovery=dict(checked_on='2026-10-18',sources=[
        dict(url='https://arxiv.org/abs/2506.08009v2',version='v2,2025-11-10',status='paper read separately,19 pages',tool='turn856view0'),
        dict(url='https://self-forcing.github.io/',status='text page read; embedded media not played',tools=['turn855view2'],
             observation='project explicitly notes quality degradation beyond training horizon; speed not local measurement'),
        dict(url='https://arxiv.org/abs/2407.01392v4',version='v4,2024-12-10',status='metadata and abstract only; PDF not downloaded or read',tool='turn855view1'),
        dict(url='https://github.com/guandeh17/Self-Forcing',status='official repo linked from project; fixed source reading separately',tool='turn856view1')],
        refresh_scope='selected teaching sources, not exhaustive latest-video-model survey')
    path=ROOT/'research/manifests/multimodal-video-generation-continuation-discovery-v1.json';assert not path.exists()
    path.write_text(json.dumps(discovery,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(paper_pages=len(rows),source_files=len(code),selected_lines=sum(r['read_lines'] for r in code),whole_files=sum(r['full_file_read'] for r in code)),ensure_ascii=False))


if __name__=='__main__':main()
