"""Record actual selected source reading with exact ranges and technical observations."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/multimodal-video-generation-conditioning-code-v1.json'


def main():
    assert not OUT.exists()
    files={}
    for tag in ['conditioning-source','conditioning-support','cog-support']:
        m=json.loads((ROOT/f'research/manifests/multimodal-video-generation-{tag}-v1.json').read_bytes())
        for r in m['files']:files[r['source_path']]=r
    records=[
      ('sat/dit_video_concat.py',[[1,899]],['11499c','918282','fbd947'],'BTCHW分patch、文本在前；视觉Q/K三轴RoPE，默认不旋转V；AdaLN对文字/视觉分别12组调制而共用attention/MLP；构造器要求三元patch，旧标量配置不兼容；CUDA硬编码RoPE未运行。'),
      ('sat/sgm/modules/__init__.py',[[1,6]],['a61f03'],'GeneralConditioner实际来自encoders.modules；空条件配置仅空emb_models。'),
      ('sat/sgm/modules/diffusionmodules/denoiser_scaling.py',[[1,70]],['a61f03'],'VideoScaling的参数是sqrt(alpha_cumprod)，c_skip=α、c_out=−sqrt(1−α²)、c_in=1、c_noise=idx；不能按变量sigma名字误读为EDM噪声标准差。'),
      ('sat/sgm/modules/diffusionmodules/discretizer.py',[[1,135]],['a61f03'],'beta为平方根线性插值；zeroSNR在sqrt累计α上移终点/缩放；采样subset返回翻转α但idx仍升序，调用倒取idx。全1000步return_idx分支的timesteps未赋值未作为采用路径运行。'),
      ('sat/sgm/modules/diffusionmodules/guiders.py',[[1,90]],['a61f03'],'CFG分支先无条件后条件；DynamicCFG函数以step_index/num_steps计算，但调用来源另查，且scale实参在此实现未覆盖schedule。'),
      ('sat/sgm/modules/diffusionmodules/loss.py',[[1,134]],['a61f03'],'视频αz+βε，模型并行组广播同一输入噪声/idx；不是沿媒体帧复制噪声。clean重建loss乘1/β²对应v误差；min_snr分支未采用、未运行。'),
      ('sat/sgm/modules/diffusionmodules/sigma_sampling.py',[[1,89]],['a61f03'],'EUS world<=8强制关闭，group_width为world/group数，idx间隔用整除；非整除num_idx会丢尾。原1.0 group_num默认0且大world会assert，不把uniform_sampling字段等同已启用。'),
      ('sat/sgm/modules/encoders/modules.py',[[1,286]],['11499c'],'完整条件包装：逐样本整嵌入丢弃、推理暂置ucg0、txt可强制零；crossattn字段不保证骨干用交叉注意力。T5包装截断/定长padding，未传attention_mask；只读包装，T5源码/权重未读未跑。'),
      ('sat/arguments.py',[[1,298]],['79346f','677f0e'],'config合并直接保留model字段，没有把旧标量patch变三元组；初始化并行组/种子有副作用，本次不运行CLI。CP组在这里设定，不是use_cp布尔单独建立。'),
      ('sat/sgm/modules/diffusionmodules/denoiser.py',[[1,76]],['79346f'],'网络输出经VideoScaling转clean；DiscreteDenoiser先按绝对差找最近α，quantize_c_noise=false保持idx；C302仅执行Denoiser原路径。'),
      ('sat/sgm/modules/diffusionmodules/wrappers.py',[[1,43]],['79346f'],'4D在dim1、BTCHW在dim2拼条件通道；crossattn传context，vector传y；名称OpenAIWrapper不代表此网络是OpenAI模型。'),
      ('sat/sgm/modules/diffusionmodules/sampling.py',[[1,110],[470,825]],['677f0e','42c55f'],'Base、VideoDDIM和VPSDEDPMPP2M完整相关段；动态CFG传num_steps−训练timestep而非迭代i，C30650次原denoise验证24次下降。VPSDE随机更新/旧denoised已读未执行；其余采样器不算全文。'),
      ('sat/sgm/modules/diffusionmodules/sampling_utils.py',[[1,155]],['79346f'],'NoDynamicThresholding直接u+g(c−u)；其他阈值/祖先步/系数仅阅读，未采用或运行，不能混为默认引导。'),
      ('sat/sgm/modules/diffusionmodules/util.py',[[1,72]],['79346f'],'平方根线性beta构造实际采用；checkpoint只读到开头，后续未读，引用上游文献无阅读信用。'),
      ('sat/configs/cogvideox_5b_i2v.yaml',[[1,159]],['79346f'],'I2V输入32输出16通道，训练noised_image_input及.05图像丢弃，文本.1丢弃，learnable位置开启；旧patch2需适配，配置不等于端到端验证。'),
      ('sat/configs/inference.yaml',[[1,14]],['79346f'],'较晚默认指向768×1360/22latent位置/16fps，不与旧49帧模型配置拼接当成同一版本；22不是原始输出视频帧数。'),
      ('sat/diffusion_video.py',[[266,316]],['677f0e'],'在上轮1—265之外继续读：sample中前缀替换/模型并行噪声广播/调用sampler后返回，未做时间patch首位置补齐；后续日志函数只读局部。'),
      ('sat/sgm/util.py',[[104,107],[229,232],[235,238],[256,263],[276,277],[280,285]],['42c55f'],'实际默认值、扩维、append_zero与instantiate函数；C3工厂明确替换配置实例化以阻止模型/外部依赖加载。')]
    result=[]
    for name,ranges,tools,note in records:
        row=files[name];b=(ROOT/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
        result.append(dict(source=row,read_ranges=ranges,selected_lines=sum(hi-lo+1 for lo,hi in ranges),
            full_file_read=ranges==[[1,row['lines']]],tools=tools,observation=note))
    out=dict(commit=m['commit'],files=result,selected_lines=sum(r['selected_lines'] for r in result),
             whole_files=sum(r['full_file_read'] for r in result),full_repository_read=False,
             earlier_cog_reading_ledger_unchanged=True,new_paper_or_Datawhale_credit=False)
    OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in out.items() if k!='files'},ensure_ascii=False))


if __name__=='__main__':main()
