"""Assemble already written video sections, preserving source drafts and identities."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
MAIN=ROOT/'research/reading/multimodal-video-course-candidate.md'
INPUTS={
 'research/reading/multimodal-video-course-candidate.md':'9c7c6c7dd6144531fb04ece8f14967732eb6981fbf0babb98ad49feee0be1c29',
 'research/reading/multimodal-video-long-context-candidate-v1.md':'464657b81bf72200751a05961a2175ed2c4354a7f563331d798f0566bceb704b',
 'research/reading/multimodal-video-evaluation-candidate-v1.md':'6ecb4351d665ad36557e79976d97df244ee6073fe26423632babe01f93f4e622',
 'research/reading/multimodal-video-experiments-candidate-v1.md':'01237214a3ae0147a7404d18ee9e820854e04ee208085439aeda380a654ac9cd',
}
NEW_SOURCES=[
 ('DrVideo正式论文','https://openaccess.thecvf.com/content/CVPR2025/papers/Ma_DrVideo_Document_Retrieval_Based_Long_Video_Understanding_CVPR_2025_paper.pdf','CVPR2025正文11页图文已读；文档检索、细读与长视频评价条件'),
 ('DrVideo补充材料','https://openaccess.thecvf.com/content/CVPR2025/supplemental/Ma_DrVideo_Document_Retrieval_CVPR_2025_supplemental.pdf','正式补充6页图文已读；提示、配置、固定回合消融与失败例'),
 ('DrVideo固定实现','https://github.com/Upper9527/DrVideo/tree/986d232133e9717a547905d32198f552ce202b5e','13个采用文件全文1658行；与论文K值、提示和更新方式差异分别记录，未运行原API模型'),
 ('Video-MME正式旧版论文','https://openaccess.thecvf.com/content/CVPR2025/papers/Fu_Video-MME_The_First-Ever_Comprehensive_Evaluation_Benchmark_of_Multi-modal_LLMs_in_CVPR_2025_paper.pdf','CVPR2025正文11页图文已读；900视频2700题，不能与2026年的Video-MME-v2混用'),
 ('Video-MME正式旧版补充','https://openaccess.thecvf.com/content/CVPR2025/supplemental/Fu_Video-MME_The_First-Ever_CVPR_2025_supplemental.pdf','2页图文已读；各模型帧预算与字幕条件'),
 ('Video-MME固定仓库协议','https://github.com/MME-Benchmarks/Video-MME/tree/06c2315b892f88578f81d73205d07cf576f292b9','采用README、格式与样例；题目ID、版本及字幕提取路径分别核对'),
 ('Video-MME关联评分脚本','https://github.com/thanku-all/parse_answer/blob/afd52cfe3dde5b3685e0d4f760c10c756860c758/eval_your_results.py','固定afd52cf；全文已读，另用作者响应执行解析/分母有限观察，不据此推断历史论文成绩失真'),
 ('TALL与CTRL正式论文','https://openaccess.thecvf.com/content_ICCV_2017/papers/Gao_TALL_Temporal_Activity_ICCV_2017_paper.pdf','ICCV2017正文9页图文已读；跨模态匹配、时间回归与Recall协议'),
 ('TALL正式补充材料','https://openaccess.thecvf.com/content_ICCV_2017/supplemental/Gao_TALL_Temporal_Activity_ICCV_2017_supplemental.pdf','1页图文已读；采用结构与实验补充，不把当前数据库反推为原标注'),
 ('TALL固定源码与数据说明','https://github.com/jiyanggao/TALL/tree/3df6794af1482f5b3d48022bc05e5a4ecfae0e5d','6个非空文件全文923行及1空模块；三原指标函数有限执行含明确Python2 map兼容，不是完整CTRL复现'),
 ('Transformers因果语言损失','https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/loss/loss_utils.py','固定4.57.3，选读28—68两函数；结合Qwen条件头核下一token移位与mean/sum分母'),
 ('PyTorch DDP同步与累积合同','https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html','2.9文档选读输入分发、梯度平均和no_sync；不声称本章完成多卡实跑'),
 ('PyTorch FSDP2分片合同','https://docs.pytorch.org/docs/2.9/distributed.fsdp.fully_shard.html','2.9文档选读用户合同与分片流程；模型兼容、峰值和恢复按D方案另验'),
]


def ident(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    receipt=ROOT/'research/video-candidate-assembly-v1.json'
    if receipt.exists():raise SystemExit('Preserve existing assembly receipt')
    inputs=[]
    for path,sha in INPUTS.items():
        item=ident(ROOT/path)
        if item['sha256']!=sha:raise ValueError('Draft identity changed: '+path)
        inputs.append(item)
    text=MAIN.read_bytes().decode('utf-8')
    original_reader=text[text.index('## 1. '):]
    for section,path in zip([6,7,8],list(INPUTS)[1:]):
        draft=(ROOT/path).read_bytes().decode('utf-8')
        start=re.search(r'^## '+str(section)+r'(?:\. )? ?[^\r\n]+',draft,re.M)
        if not start:raise ValueError('Missing section heading')
        body=draft[start.start():]
        if section in [6,7]:body=body.replace('## '+str(section)+' ','## '+str(section)+'. ',1)
        text+='\n'+body
    # Add references without reserializing the existing mixed-newline YAML.
    end=text.index('\n---',3)+1
    additions=''.join(f'  - title: {title}\n    url: {url}\n    version: {version}\n' for title,url,version in NEW_SOURCES)
    text=text[:end]+additions+text[end:]
    text=text.replace('  - course-speech-generation-dialogue\n','  - course-speech-generation-dialogue\n  - course-training-memory-lifecycle\n  - course-lora-low-rank-updates\n  - course-data-parallel-training\n  - course-checkpoints-resume\n',1)
    # Existing header may use CRLF; handle it explicitly if the LF replacement did not match.
    if '  - course-training-memory-lifecycle' not in text:
        anchor='  - course-speech-generation-dialogue\r\n'
        assert anchor in text
        text=text.replace(anchor,anchor+'  - course-training-memory-lifecycle\r\n  - course-lora-low-rank-updates\r\n  - course-data-parallel-training\r\n  - course-checkpoints-resume\r\n',1)
    text=text.replace('采用dense路径1–338及564–1244行，不代表全仓或MoE实现审阅','采用dense路径1–338、389–473、564–1382行，末端生成方法仅开头；不代表全仓或MoE实现审阅',1)
    text=re.sub(r'^> 制作状态：[^\r\n]+',
        '> 制作状态：八节98主小节与六份完整解答已合并。A/B/C1/C2/C3保留各自有限运行及原失败，D完整CPU至多GPU实验设计已登记；没有完整预训练模型/全部训练作业实跑。第5节已作者审校，其余全章复核、交互与正式1611接入继续，本文件仍是制作候选。',text,count=1,flags=re.M)
    # Verify the original five reader sections are untouched by assembly.
    end_five=text.index('\n## 6. ')
    assert text[text.index('## 1. '):end_five]==original_reader
    links=[
      ('模型权重、视觉塔与分配器保留空间还没有加进来。','模型权重、视觉塔与分配器保留空间还没有加进来；可以结合[训练内存生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)继续拆账。'),
      ('问答微调可以冻结基础模型，只为部分线性层添加低秩更新。','问答微调可以冻结基础模型，只为部分线性层添加[LoRA低秩更新](/zh-cn/course/10-finetuning/lora-low-rank-updates)。'),
      ('先写清“每一项”是什么，再写分母。尾窗只有24例时也用24，不能为了保持表面整齐继续除32。','先写清“每一项”是什么，再写分母。尾窗只有24例时也用24，不能为了保持表面整齐继续除32。更多同步和样本划分细节见[数据并行训练](/zh-cn/course/12-training-systems/data-parallel-training)。'),
      ('若要支持半窗中断，还必须保存尚未同步的梯度和窗口位置，不能假装它们自动存在。','若要支持半窗中断，还必须保存尚未同步的梯度和窗口位置，不能假装它们自动存在。[检查点与训练恢复](/zh-cn/course/04-neural-networks/checkpoints-and-resume)进一步解释这些状态怎样共同决定后续更新。'),
    ]
    for old,new in links:
        assert text.count(old)==1,old
        text=text.replace(old,new,1)
    assert len(re.findall(r'^### [1-8]\.\d+ ',text,re.M))==98
    assert text.count('<summary>展开完整解答</summary>')==6
    MAIN.write_bytes(text.encode('utf-8'))
    report=dict(scope='Assembly only, not wholechapter review or formal-site acceptance',created_at=datetime.now(timezone.utc).isoformat(),
        inputs=inputs,output=ident(MAIN),source_entries_added=len(NEW_SOURCES),original_five_reader_sections_unchanged=True,
        other_changes=['remove separate draft headers/status notes','normalize numbered6/7 headings','update production note and Qwen reading ranges','add4 related pages and4 contextual reader links'],
        standalone_drafts_preserved=[ident(ROOT/p) for p in list(INPUTS)[1:]],main_sections=8,main_subsections=98,exercise_answers=6,
        fullchapter_review_complete=False,formal1611_exists=False,models_rerun=False)
    with receipt.open('xb') as stream:stream.write((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
