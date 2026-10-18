"""Record completed CVPR VBench main/supplement page reading, not cited works."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
MAIN=[
('b6f267','图1/摘要：16维度、提示、方法和人评共同构成benchmark；只有计算函数不等于按原协议完整评测。'),
('b6f267','图2雷达归一化不是原始分数；16维是设计拆分，不视作统计独立或无任何互相影响的证明。约100提示/维及8内容类别。'),
('b6f267','视频质量与条件一致性分开；单总分隐藏弱项，相关工作引用不计正文通读，需补充材料核具体实现。'),
('1caea4','五时间维+两帧质量+九条件维：DINO/CLIP/像素差/插帧/RAFT各有测量对象；静止视频可占一致性便宜；插帧平滑不等于通用物理正确性验证。'),
('1caea4','每提示4模型×5组×6成对比较，左右随机、维度单独提问；8类别800提示经LLM初分和人工整理。重复同提示比较并非独立样本。'),
('1caea4','表1页图修复文本错行；Empirical Max来自检索真实视频或理论值，不是任何新模型的绝对上界；pair tie各.5，不能误为准确率。'),
('42b77c','图5每点一个模型win ratio，仅4点；caption称Spearman但所列小数与4点无并列秩的取值不符，需结合附表复核，暂不引用作普适保证。雷达与静态捷径讨论已读。'),
('42b77c','类别差异与data quantity/quality讨论是观察和推测，不是训练数据因果消融。原版限定T2V，I2V/安全公平当时为未来工作，不混后续VBench++。'),
('42b77c','参考1—29；读取书目，不增加所引模型/评测器正文信用。'),
('f90d87','参考30—60；确认motion smoothness引AMT，不能凭记忆写RIFE；未读这些评估骨干全论文。'),
('f90d87','参考61—88含FVD两记录与RAFT；书目不代表下载权重/运行评价。'),
('f90d87','参考89—113；本页全读，不追加Magvit/ViCLIP等独立论文信用。')]
SUPP=[
('8ab3ae','式1/2：与首帧及前帧的cos均值；DINO/CLIP整帧表示不等于显式主体/背景分割。逐视频平均的论文表述还需与代码聚合权重核对。'),
('8ab3ae','静态prompt加光流筛选后计算相邻MAE并1−MAE/255；筛除比例属于报告范围，不能把任意运动视频像素差叫纯闪烁。图A4仅作者4模型相关性。'),
('8ab3ae','AMT丢奇帧再插帧MAE，包含图像/运动混合影响；RAFT取top5%流量判静/动，最终是非静态视频比例而不是平均运动速度；美学预测/10归约。'),
('8beca5','MUSIQ-SPAQ除100；对象类别与多对象为检测成功帧比例，依赖检测器误差，非无误真值；图A8—11仅静态样图。'),
('8beca5','动作16均匀帧/top5阈值.85表述为logits待核；颜色仅对象存在且有颜色caption帧作分母；关系仅画面2D左右上下/轴距离/IoU，不是3D物理关系。'),
('8beca5','场景按caption词匹配，风格CLIP/ViCLIP平均相似度非概率；overall只辅助，无法逐项保证复杂提示。主体prompt选19类。'),
('aca5b5','共享主体/平滑/动态提示、背景/场景提示；排除鼠标歧义及相似物体/颜色，评测词表限制明确，不当开放世界完整能力。'),
('aca5b5','表A2是上游LLM分类提示示例，不执行为本项目指令。八内容类别及逐维标注说明/60样本试标、无关维排除。'),
('aca5b5','20%抽核/10%返工阈值、两轮质控；VLM微调30k对3epoch为作者实验，表A3SYSTEM/USER只是论文示例，无新训练/指令授权。'),
('34c24a','图A18完整对话前后例：微调后的叙述与8分展示不等于总体定量评估或VLM判断永远正确；未播放该视频。'),
('34c24a','表A4四模型win ratios和对应correlation、A5真实视频均值/经验max已看；后续可从表中值复算Pearson vs Spearman，不能仅复述caption。'),
('34c24a','表A6逐行类别与模型对齐；LaVie16帧512²/8fps/250step，CogVideo2022为33帧480²/10fps且中文翻译，非CogVideoX。共同seed2不等于同一噪声/预算。'),
('28dd23','经验min/max与雷达归一化分开：图2/6映射.3—.8，图7映射0—1；错误语义能score100%句子与theoretical0标题冲突，保留疑点，不照抄。'),
('28dd23','表A7overall改ViCLIP为CLIP以适配图像，不能同名直接比原表；limited4models/T2V边界，类别动态天然不同、不把高动态全域当好。'),
('28dd23','图A20/21的类别比例和美学均值只是该数据分布；不能由跨类别相关性推出数量不重要的因果结论。'),
('8f34a3','附录参考1—31，历史产品访问2023，仅读书目不核当前产品或增加相关论文信用。'),
('8f34a3','附录参考32—61，评估骨干/视频方法引用不等于读完整模型实现或训练。'),
('8f34a3','附录参考62—79，全部阅读；无演示视频播放、无数据/权重取得。')]


def main():
    manifest=json.loads((ROOT/'research/manifests/multimodal-video-evaluation-primary-v1.json').read_bytes())
    for key,notes in [('vbench-cvpr2024',MAIN),('vbench-cvpr2024-supp',SUPP)]:
        paper=next(p for p in manifest['papers'] if p['key']==key);assert len(notes)==paper['page_count']
        out=ROOT/f'research/reading/multimodal-video-evaluation-{key}.jsonl'
        with out.open('x',encoding='utf8',newline='\n') as f:
            for page,(tool,observation) in zip(paper['pages'],notes):
                for k in ['text','image']:
                    r=page[k];b=(ROOT/r['path']).read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
                f.write(json.dumps(dict(paper=paper['version'],page=page['page'],text=page['text'],image=page['image'],
                    state='text_and_rendered_page_read',tool=tool,observation=observation,
                    credit_excludes=['cited works','linked videos','datasets','model runs']),ensure_ascii=False)+'\n')
    print(json.dumps(dict(main_pages=len(MAIN),supplement_pages=len(SUPP))))


if __name__=='__main__':main()
