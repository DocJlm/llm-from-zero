from pathlib import Path
import json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'research/hunyuan-3d25-adoption-v1/candidates'
ids=['model-hunyuan-3d','paper-hunyuan3d1','paper-hunyuan3d2','paper-hunyuan3d21','paper-hunyuan3d25','lab-star-surface']
slugs=['models/hunyuan-3d','papers/hunyuan3d1','papers/hunyuan3d2','papers/hunyuan3d21','papers/hunyuan3d25','labs/star-surface']
names=['model-hunyuan-3d','paper-hunyuan3d1','paper-hunyuan3d2','paper-hunyuan3d21','paper-hunyuan3d25']
sources=[{'title':'Hunyuan3D 1.0报告v5','url':'https://arxiv.org/abs/2411.02293v5','version':'11页；多视图生成与重建'},
{'title':'Hunyuan3D 2.0报告v5','url':'https://arxiv.org/abs/2501.12202v5','version':'28页；2026年5月修订，形状与Paint'},
{'title':'Hunyuan3D 2.1报告v1','url':'https://arxiv.org/abs/2506.15442v1','version':'14页；形状配置、PBR与训练'},
{'title':'Hunyuan3D 2.5报告v1','url':'https://arxiv.org/abs/2506.16504v1','version':'14页；LATTICE已公开范围与材质细节'},
{'title':'glTF 2.0.1规范','url':'https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html','version':'固定8e798b02；所采用坐标、材质、buffer与BRDF段落'}]
extra=[{'title':'1.0固定源码','url':'https://github.com/Tencent-Hunyuan/Hunyuan3D-1/tree/454284503670312d4e06f6251c9be2f9f6d0fae7','version':'Lite/Std、相机调制、三平面与导出采用链'},
{'title':'2.0固定源码','url':'https://github.com/Tencent-Hunyuan/Hunyuan3D-2/tree/f8db63096c8282cb27354314d896feba5ba6ff8a','version':'形状与Paint、视角及UV采用链'},
{'title':'2.1固定源码','url':'https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/tree/82920d643c0dc2f7bfd7255f45f62d386edfe60c','version':'采用82920d64记录；形状与PBR分别核查'},
{'title':'RomanTex v1','url':'https://arxiv.org/abs/2503.19011v1','version':'部分采用范围：文本3至8及11页'},
{'title':'MaterialMVP v2','url':'https://arxiv.org/abs/2503.10289v2','version':'部分采用范围：文本3至8页；修订晚于2.5'},
{'title':'FlashVDM v2','url':'https://arxiv.org/abs/2503.16302v2','version':'部分采用范围：文本3至12页'}]
pages=[]
for i,name in enumerate(names):
    text=(C/(name+'.md')).read_text('utf8');text=re.sub(r'\n> 制作状态：[^\n]+\n','\n',text,count=1)
    for n,slug in zip(names,slugs):text=text.replace(n+'.md','/zh-cn/'+slug)
    text=text.replace('../../../docs/zh-cn/','/zh-cn/').replace('.md)',')').replace('本批[家族专题候选]','[混元三维专题]')
    if i==0:
        at=text.index('<details class="check-question">');start=text.index('可以先定义一批',text.index('## 8.'))
        text=text[:start]+'''[Lab154：正面有星，背面不复制星](/zh-cn/labs/star-surface)已经把这个问题做成原创厚牌与侧把任务。两张已标定输入、物体级划分、三维场与逐视图对照分别定义；几何参数和真实材质只在监督、评分端使用。背面空白是数据域规则，不把完全隐藏的随机答案当作模型应该知道的事实。

下面从真正导出并重新打开的资产开始。五种解析对照分别检查正常答案、复制背星、薄片、灰色和烘焙明暗。它们用于检验评分器，不是模型生成效果。

<SurfaceEvidenceLab />

四种配置的短训练流程已运行，共享场尚无零等值面，逐视图对照的共同像素通过率也为0/4。恢复、文件协议与解析正负对照通过，没有被改写成模型质量通过。完整CPU5000步与GPU20000步、各四配置三种子的设计在实验页展开；真实学习结论仍需完成相应训练与测试。

'''+text[at:]
    elif i==1:
        text=text.replace('原创实验将保留物体级划分、未见视角和独立几何评分','[Lab154](/zh-cn/labs/star-surface)保留物体级划分、未见视角和独立几何评分')
        at=text.index('## 8.');text=text[:at]+'''先在原创Lab154的解析资产中切换前后视角，观察“形状不变、背面标签却错了”的例子。它不是1.0网络生成，只用来说明单张正面图难以发现的问题。

<SurfaceEvidenceLab />

'''+text[at:]
    elif i==2:
        text=text.replace('原创实验会用“间隔数R”作端点转换，并单独验证两端。','Lab154用n个点定义n−1个间隔作端点转换，并单独验证两端。')
        at=text.index('## 8.');text=text[:at]+'''下面用Lab154已导出回读的解析对照检查形状、标签与材质。切到薄片的侧面，再看体积IoU；这些资产不来自Hunyuan权重，评分也没有用显示图片替代几何查询。

<SurfaceEvidenceLab />

'''+text[at:]
    elif i==3:
        at=text.index('## 5.');text=text[:at]+'''先用两个位置做一个更小的加权算例。它只说明“权重相同、内容不同”，不抹去上面多头排列的实现差别。

<SharedMaterialLab />

'''+text[at:]
        text=text.replace('原创实验将把形状、表面标签、材质、光照响应与联合成功分别评分。','[Lab154](/zh-cn/labs/star-surface)已把形状、表面标签、材质、光照响应与联合成功分别评分；解析控制通过不等于短训练模型已经学成。')
    else:
        at=text.index('## 4.');text=text[:at]+'''拖动同一组权重，再比较各路读取、复制最终输出和固定常量三种做法。数值仅为手算载体，不是论文中预训练潜特征的测量。

<SharedMaterialLab />

'''+text[at:]
        text=text.replace('实验至少保留五项结果：','[Lab154](/zh-cn/labs/star-surface)已经按这一思路实现，并保留五项结果：')
    assert len(re.findall(r'^## ',text,re.M))==8 and text.count('<details class="check-question">')==6
    pages.append(text)
pages.append((D/'lab-body.md').read_text('utf8'))
descriptions=['从多视图重建到形状Flow与PBR，区分四代实现、真实资产与不同层次的评分。','追踪六视图顺序、相机调制、参考缓存、三平面和重建评价。','理解ShapeVAE、Flow、Paint、视角选择与UV烘焙，核对报告与发布实现差异。','沿位置对应、共享参考、3D RoPE、照明一致性与文件通道理解PBR。','区分LATTICE公开边界、共享材质权重、局部放大、蒸馏和实际评测口径。','原创厚牌星形实验：数据、场网络、glTF回读、共同像素评分、恢复与CPU至多GPU设计。']
links='继续阅读：[混元三维专题](/zh-cn/models/hunyuan-3d)、[1.0带读](/zh-cn/papers/hunyuan3d1)、[2.0带读](/zh-cn/papers/hunyuan3d2)、[2.1带读](/zh-cn/papers/hunyuan3d21)、[2.5带读](/zh-cn/papers/hunyuan3d25)与[正面有星实验](/zh-cn/labs/star-surface)。主线可接[潜空间图像生成](/zh-cn/course/16-multimodal/latent-image-generation)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。'
for i,text in enumerate(pages):
    title=re.match(r'# (.+)',text)[1]
    meta={'id':ids[i],'title':title,'description':descriptions[i],'kind':'model' if i==0 else 'lab' if i==5 else 'paper','part':'三维形状与材质','order':[151,159,160,161,162,168][i],
       'sourceChecked':'2026-10-25','prerequisites':[{'id':'course-latent-image-generation','title':'潜空间图像生成','link':'/zh-cn/course/16-multimodal/latent-image-generation'},
       {'id':'course-flow-matching','title':'Flow Matching','link':'/zh-cn/course/16-multimodal/flow-matching'}],
       'related':[x for x in ids if x!=ids[i]]+['model-hunyuan-image','model-hunyuan-video','course-video-time-evidence','resource-memory-ledger'],
       'sources':sources+extra if i in [0,5] else [sources[i-1],sources[4]]+([extra[i-1]] if i<4 else extra[3:])}
    if i==0:meta.update(family='Hunyuan',versions=['Hunyuan3D 1.0','Hunyuan3D 2.0','Hunyuan3D 2.1','Hunyuan3D 2.5'],navTitle='混元三维')
    elif i<5:meta.update(originalTitle='Hunyuan3D '+['1.0','2.0','2.1','2.5'][i-1],originalUrl=sources[i-1]['url'])
    else:meta.update(code='labs/154-star-surface/README.md',hardware='CPU短诊断与恢复已核；完整学习、三seed及GPU为执行设计',goals=['区分空间场与真实资产','把几何、材质和换灯分开检查','保留失败分母与完整恢复状态'])
    p=R/'docs/zh-cn'/(slugs[i]+'.md');assert not p.exists();p.write_text('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text.rstrip()+'\n\n'+links+'\n','utf8')
theme=R/'docs/.vitepress/theme/index.js';raw=(D/'before/docs/.vitepress/theme/index.js').read_bytes();assert theme.read_bytes()==raw;nl=b'\r\n' if b'\r\n' in raw else b'\n'
for name in ['SurfaceEvidenceLab','SharedMaterialLab']:
    raw=b"import "+name.encode()+b" from './components/"+name.encode()+b".vue'"+nl+raw
    anchor=b"    app.component('OneParameterLab', OneParameterLab)";assert raw.count(anchor)==1
    raw=raw.replace(anchor,b"    app.component('"+name.encode()+b"', "+name.encode()+b")"+nl+anchor)
theme.write_bytes(raw)
subprocess.run(['node',str(D/'link-related.mjs')],cwd=R,check=True)
