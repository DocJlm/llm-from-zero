"""Record only source ranges actually read; downloaded files alone receive no credit."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
OBS={
 'fvd-code:LICENSE':('650c9a','Apache2条款1—9与附录全文；不将代码许可推为I3D模型/数据许可。'),
 'fvd-code:frechet_video_distance/README.md':('1d75ac','旧环境说明与输出示例；轴描述width/height与实际TF参数须区分，不执行下载。'),
 'fvd-code:frechet_video_distance/frechet_video_distance.py':('1d75ac','TF compat.v1+TF-GAN，224方形双线性与[-1,1]；I3D400 Mean logits；create_id3_embedding硬断言batch16。只读调用层，没有TF-GAN内部协方差/平方根实现阅读。'),
 'fvd-code:frechet_video_distance/example.py':('1d75ac','16黑/白片15帧示例约131是作者注释不是本项目结果；不运行I3D。'),
 'vbench-code:LICENSE':('650c9a','与本批实际全文阅读的FVD Apache2按空白分词完全相同；字节SHA不同，记录去重映射，不新增独立通读信用。'),
 'vbench-code:README.md':('18eefa','仅概览/版本区别、安装与自定义/标准入口、总分和静态筛选段；++含I2V/Long/Trust，2.0单独；未读链接论文。标准提示与自定义输入需区分，未取得完整提示JSON。'),
 'vbench-code:README-FAQ.md':('1d75ac','当前FAQ原VBench小于5秒，Long至少5秒；local路径与其他变体不能混称原短片协议。'),
 'vbench-code:evaluate.py':('6f008c','入口固定cuda；read_frame使用type=bool，字符串False有风险；不把入口列为本批离线CPU命令。'),
 'vbench-code:static_filter.py':('95d6d1','top2%流、阈值3*短边/256，consecutive与首尾双向，计数round(2*T/16)；每prompt前五个通过样本，非dynamic的简单反函数。'),
 'vbench-code:scripts/cal_final_score.py':('95d6d1/2abac9','归一化不裁剪，先乘维度权重再组内除权重和，质量语义4:1；submission填缺维0，未执行解压入口。'),
 'vbench-code:scripts/constant.py':('95d6d1/64c5cf','质量dynamic权重.5，组内分母6.5；语义9；经验归一化上界如scene.8222不是数学上界；I2V常量不自动沿用。'),
 'vbench-code:vbench/__init__.py':('6f008c','标准每prompt五文件，缺失仅warn后继续；custom限制含aux的六维；先init_submodules后建清单可能触发权重下载。'),
 'vbench-code:vbench/utils.py':('6f008c/18eefa','1—41和98—401前次输出可见，42—97在18eefa补读；middle短序列重复尾帧，fps取样另算法；local=True仍可下载/clone，不等于离线。未通读外部依赖。'),
 'vbench-code:vbench/subject_consistency.py':('b41176/2abac9','cos与首帧/相邻帧平均且负数截0；单进程按T−1加权，多rank分支按视频均值，变长视频两者可不同。DINO全帧代理非目标分割。'),
 'vbench-code:vbench/background_consistency.py':('b41176','CLIP全帧余弦同样负数截0；分布式保留video_sim及cnt总和，区别于subject汇总。'),
 'vbench-code:vbench/temporal_flickering.py':('1d75ac/03afb5','float32 cv2 absdiff均值再1−MAE/255；单帧NaN，空解码Assertion可被跳过；metric内无静态筛选。'),
 'vbench-code:vbench/motion_smoothness.py':('95d6d1','AMT奇帧重建MAE；偶数T末奇帧可能不比；device字符串判断/VRAM缩放需记录，未运行AMT。'),
 'vbench-code:vbench/dynamic_degree.py':('1d75ac/03afb5','top5%光流平均→严格大于阈值→次数布尔；T2计数0边界；fps round(fps/8)不保证准确8fps，未运行RAFT。'),
 'vbench-code:vbench/color.py':('b41176/03afb5','只给对象与12颜色词匹配的帧分母，零覆盖视频排除，全零可除零；先视频比例再视频平均；标签子串匹配非概率。'),
 'vbench-code:vbench/imaging_quality.py':('b41176','MUSIQ默认longer512不抗锯齿，其他预处理选项改变协议；per-video原0..100，总分/100，单位要分开。'),
 'vbench-code:vbench/aesthetic_quality.py':('b41176','CLIP归一特征及线性美学头/10，先帧后视频；缺模型触发下载，未运行。'),
}


def main():
    manifest=json.loads((ROOT/'research/manifests/multimodal-video-evaluation-code-v1.json').read_bytes())
    rows=[]
    for item in manifest['files']:
        key=item['repository']+':'+item['source_path'];tool,observation=OBS[key]
        data=(ROOT/item['path']).read_bytes();assert hashlib.sha256(data).hexdigest()==item['sha256']
        ranges=[[1,item['lines']]]
        status='full_text_read'
        if key=='vbench-code:README.md':
            ranges=[[35,118],[178,266],[308,335],[363,399]];status='partial_text_read'
        if key=='vbench-code:LICENSE':status='whitespace_equivalent_license_mapping'
        # utils whole file was visible through 401, never silently extend the range.
        if key=='vbench-code:vbench/utils.py':assert item['lines']==401
        rows.append(dict(**item,ranges=ranges,status=status,tool_evidence=tool,observation=observation,
                         independently_read_lines=0 if status=='whitespace_equivalent_license_mapping' else sum(b-a+1 for a,b in ranges)))
    report=dict(recorded_at=datetime.now(timezone.utc).isoformat(),repositories=manifest['repositories'],files=rows,
                source_files=len(rows),full_text_files=sum(r['status']=='full_text_read' for r in rows),
                partial_files=1,license_deduplications=1,independently_read_lines=sum(r['independently_read_lines'] for r in rows),
                historical_paper_code_match_claimed=False,third_party_model_implementations_read=False,
                lost_output_credit=False,weights_loaded=False,Datawhale_new_credit=0)
    p=ROOT/'research/reading/multimodal-video-evaluation-code-v1.json'
    with p.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['source_files','full_text_files','partial_files','license_deduplications','independently_read_lines']}))


if __name__=='__main__':main()
