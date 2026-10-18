"""Record actual selected SAT v1.0 reading; keep later-version evidence intact."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]


def main():
    sources={}
    for stem in ['release','release-support']:
        manifest=json.loads((ROOT/f'research/manifests/multimodal-video-generation-{stem}-v1.json').read_bytes())
        for r in manifest['files']:
            b=(ROOT/r['path']).read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
            sources[r['source_path']]=r
    selections=[
        ('sat/README.md',[[1,85]],'906615','原版SAT权重目录与T5/tokenizer路径；未下载旧云盘zip或模型；其余355行未读。'),
        ('sat/sample_video.py',[[1,259]],'991b40','完整入口：原13潜帧3+2切块保留首位置；I2V同时给c/uc相同图像；循环先整体卸载骨干再取VAE；num_frames为潜长度，文本@@分隔/路径命名与默认CUDA仍需完整入口设计。'),
        ('sat/diffusion_video.py',[[1,353]],'991b40','原encode单帧/多帧均scale，decode按batch分轮而非后期删首位；v1.0没有单帧绕过scale分支。训练首图扰动与推理区别保留；没有执行真实优化器/分布式。'),
        ('sat/dit_video_concat.py',[[1,60],[251,343],[350,410],[588,808]],'6af57e','原patch为Conv2d标量2；RoPE注册buffer、可选I2V可学习位置；构造器/输出shape及forward已读。未读本版本完整AdaLN/全部位置工具，不把晚期文件阅读移植成此版全文。'),
        ('sat/configs/cogvideox_5b.yaml',[[1,153]],'906615','原5B scale .7、42层48头3072宽、16输入输出、Conv2d patch2、226文字位置、默认VPSDEDPMPP2M50步/shift1/CFG6。'),
        ('sat/configs/cogvideox_5b_i2v.yaml',[[1,159]],'906615','32输入16输出、image dropout .05、learnable_pos_embed、decoder gather_norm true；不能拿T2V检查点当I2V。'),
        ('sat/configs/inference.yaml',[[1,16]],'906615','原13/11/9潜长度、8fps、bf16；sampling_image_size虽存在但入口实际固定480×720，配置字段存在不保证采用。'),
        ('sat/sgm/modules/diffusionmodules/guiders.py',[[1,87]],'d78815','原DynamicCFG仍直接使用step_index.item，scale参数未覆盖其schedule；prepare_inputs拼batch，图像concat两分支均保留。'),
        ('sat/sgm/modules/diffusionmodules/sampling.py',[[1,105],[442,763]],'d78815','读取基类、完整VideoDDIM/VPSDE/VPODE。原5B默认SDE非DDIM：多步历史+随机调用，standard候选在advanced分支仍消费随机数；denoise传N−训练t，num_steps覆盖与self.num_steps末步判断存在不一致，reader拒绝同实例变步数。'),
        ('sat/sgm/modules/diffusionmodules/discretizer.py',[[1,126]],'d78815','实际返回sqrt(alpha)；按选中序列端点做zeroSNR；n==num_timesteps时return_idx分支缺timesteps定义，此采用合同限制2≤N<1000，未声称修复全部调度器。'),
        ('sat/sgm/modules/diffusionmodules/denoiser_scaling.py',[[1,60]],'d78815','VP v经alpha*z−sqrt(1−alpha²)*v到clean；idx克隆作为网络时间输入，勿与循环进度混用。'),
        ('sat/vae_modules/autoencoder.py',[[578,651]],'6af57e','完整InferenceWrapper类；cp_size>0仍调用broadcast，is_context_parallel_initialized判断引用函数对象没有调用，初始化需完整环境核查；与较晚override use_cp逻辑不同，未读本版基类全体。'),
        ('sat/vae_modules/cp_enc_dec.py',[[241,288],[360,448],[531,568],[839,987]],'6af57e','fakeCP传边界/缓存后清理、归一化跨时间、两级Upsample奇数首位保留/偶数全倍增、完整decoder控制流。未读本版完整encoder/Resnet/SpatialNorm；仅采用原Upsample无卷积小配置运行。'),
        ('sat/requirements.txt',[[1,16]],'906615','完整16项依赖；torch2.4.0/vision.19/SAT.4.12不是本地有限CPU环境；没有安装完整依赖。'),
        ('sat/inference.sh',[[1,12]],'906615','单rank环境+随机shell种子+原配置调用，未执行；复现设计应改为显式固定seed与输入，保留原入口身份。'),
        ('MODEL_LICENSE',[[1,71]],'906615','模型参数许可中英文全文；与代码Apache分开。最新HF官方LICENSE页亦核对，未注册商用、下载或分发权重。'),
        ('sat/sgm/util.py',[[233,236],[274,275],[278,283]],'ace448','实际default会先求值调用实参；append_dims/append_zero形状用途。仅三函数，不计其余全文。'),
        ('sat/sgm/modules/diffusionmodules/util.py',[[20,28]],'ace448','linear beta为平方根端点线性插值后平方，FP64，返回numpy；未读/执行其余工具。'),
        ('sat/sgm/modules/diffusionmodules/sampling_utils.py',[[8,11]],'ace448','NoDynamicThresholding为u+scale(c−u)；源码文件git blob与后期相同，本批只复核此4行，不重复计全文件阅读。')]
    rows=[]
    for name,ranges,tool,observation in selections:
        row=sources[name];count=sum(b-a+1 for a,b in ranges)
        rows.append(dict(source=row,read_ranges=ranges,read_lines=count,full_file_read=ranges==[[1,row['lines']]],
                         tool=tool,observation=observation))
    previous=json.loads((ROOT/'research/reading/multimodal-video-generation-cog-code-v1.json').read_bytes())
    old_license=next(r['source'] for r in previous['files'] if r['source']['source_path']=='LICENSE')
    assert old_license['sha256']==sources['LICENSE']['sha256']
    out=ROOT/'research/reading/multimodal-video-generation-release-code-v1.json'
    with out.open('x',encoding='utf8',newline='\n') as f:
        f.write(json.dumps(dict(commit=manifest['commit'],files=rows,read_lines=sum(r['read_lines'] for r in rows),
            whole_files=sum(r['full_file_read'] for r in rows),full_repository_read=False,
            reused_license=dict(source=sources['LICENSE'],previous=old_license,rule='exact bytes unchanged; prior full license reading reused, no new lines credit'),
            downloaded_unread=['sat/vae_modules/utils.py'],new_paper_credit=False,new_Datawhale_credit=False,
            discovery_tools=['turn857view1','turn858view0','11d57b'],acquisition_tools=['ab1ae5','ace448'],
            earlier_failure=dict(tool='ffaf3e',reason='inspection script assumed uniform ledger schema and guessed cache path; read-only, fixed by beec30/2c0ef7')),
            ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(files=len(rows),read_lines=sum(r['read_lines'] for r in rows),whole_files=sum(r['full_file_read'] for r in rows)),ensure_ascii=False))


if __name__=='__main__':main()
