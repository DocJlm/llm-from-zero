from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1];P=D.parent/'hunyuan-3d-paint-v1/candidates';O=D/'candidates'
rows=[]
for source in sorted(P.glob('*.md')):
    text=source.read_text('utf8');changes=0
    if source.name=='model-hunyuan-3d.md':
        replacements=[
        ('> 制作状态：候选v3。1.0三平面查询与2.0 Paint采用链已补核，有限CPU函数/组件检查已完成。2.1 PBR/RoPE、完整原创实验和正式集成继续。此段不进入读者正文。',
         '> 制作状态：候选v4。2.1 PBR/3D RoPE/导出采用链已补核，并新增独立带读；有限CPU处理器与数据约定检查已完成。2.5必要来源、完整原创实验和正式集成继续。此段不进入读者正文。'),
        ('2.1的金属度与粗糙度生成需要另读PBR路径，不能从2.0这个结果推断已经输出完整材质。',
         '2.1另外生成金属度与粗糙度，详见[2.1带读](paper-hunyuan3d21.md)；其内部MR图还要经过通道拆分与导出，不能从2.0的RGB结果推断已经输出完整材质。'),
        ('2.1把底色与金属度/粗糙度分成两路生成，并用共享的参考信息帮助两路在空间上对应。2.5报告进一步写出共享注意力权重、使用不同值向量的形式。可以把它理解为两位工人查同一份位置索引，一位填写颜色，另一位填写材质属性。他们应该指向同一块表面，但填写的数值不应该一样。',
         '2.1把底色与金属度/粗糙度分成两路生成。报告概述共享参考信息，固定发布源码则从底色路取参考查询，共同计算QK关系，并为材质保留值投影和输出投影；不能概括为复制同一最终张量。2.5报告也写出共享注意力权重、使用不同值向量的形式，因此不能把这种思想简单划为2.5才出现。可以把它理解为两位工人查同一份位置索引，一位填写颜色，另一位填写材质属性；具体多头排列仍需按版本核对。'),
        ('这还不能解决单图逆渲染的全部歧义：',
         '2.1还让跨视图注意力读取表面坐标：位置图先汇总并量化，再用3D RoPE旋转Q和K。来自同一块杯壁的图像位置由几何建立关联，而不只靠像素行列对齐。不同灯光的参考图共同监督同一底色与MR，也帮助模型区分材质和照明。\n\n这还不能解决单图逆渲染的全部歧义：')]
        for old,new in replacements:
            assert text.count(old)==1,old;text=text.replace(old,new);changes+=1
    dest=O/source.name;assert not dest.exists()
    if changes:dest.write_text(text,'utf8')
    else:dest.write_bytes(source.read_bytes())
    rows.append({'previous_path':source.relative_to(R).as_posix(),'previous_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                 'new_path':dest.relative_to(R).as_posix(),'new_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'replacements':changes})
(D/'candidate-revisions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
