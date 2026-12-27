---
{
  "id": "paper-hunyuan3d21",
  "title": "读Hunyuan3D 2.1：换一盏灯，杯子还是什么材质",
  "description": "沿位置对应、共享参考、3D RoPE、照明一致性与文件通道理解PBR。",
  "kind": "paper",
  "part": "三维形状与材质",
  "order": 161,
  "sourceChecked": "2026-10-25",
  "prerequisites": [
    {
      "id": "course-latent-image-generation",
      "title": "潜空间图像生成",
      "link": "/zh-cn/course/16-multimodal/latent-image-generation"
    },
    {
      "id": "course-flow-matching",
      "title": "Flow Matching",
      "link": "/zh-cn/course/16-multimodal/flow-matching"
    }
  ],
  "related": [
    "model-hunyuan-3d",
    "paper-hunyuan3d1",
    "paper-hunyuan3d2",
    "paper-hunyuan3d25",
    "lab-star-surface",
    "model-hunyuan-image",
    "model-hunyuan-video",
    "course-video-time-evidence",
    "resource-memory-ledger"
  ],
  "sources": [
    {
      "title": "Hunyuan3D 2.1报告v1",
      "url": "https://arxiv.org/abs/2506.15442v1",
      "version": "14页；形状配置、PBR与训练"
    },
    {
      "title": "glTF 2.0.1规范",
      "url": "https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html",
      "version": "固定8e798b02；所采用坐标、材质、buffer与BRDF段落"
    },
    {
      "title": "2.1固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/tree/82920d643c0dc2f7bfd7255f45f62d386edfe60c",
      "version": "采用82920d64记录；形状与PBR分别核查"
    }
  ],
  "originalTitle": "Hunyuan3D 2.1: From Images to High-Fidelity 3D Assets with Production-Ready PBR Material",
  "originalUrl": "https://arxiv.org/abs/2506.15442v1"
}
---

# 读Hunyuan3D 2.1：换一盏灯，杯子还是什么材质


## 1. 灰色像素不能直接告诉我们材质

桌上两只杯子看起来都是灰色。一只是粗糙陶瓷，另一只是磨砂金属。固定灯光下，它们可能有相近的平均颜色；把灯移到侧面，高光形状和反射颜色就会不同。

如果生成模型只交出一张带明暗的RGB贴图，渲染器很难知道哪部分是材质，哪部分是原照片里的照明。旧阴影可能被永久画在杯身上，换灯后仍然存在。

[Hunyuan3D 2.1报告](https://arxiv.org/abs/2506.15442v1)把纹理目标扩展为底色、金属度和粗糙度等PBR参数。PBR是一组配合渲染规则使用的材质描述：底色给出表面反射的颜色线索，金属度控制金属与非金属的响应，粗糙度影响高光分布。它们让资产能够在新灯光下重新渲染，但单张照片仍不足以唯一恢复所有真实材质参数。

阅读时应保留这条边界：模型生成的是符合条件、能用于渲染的材质估计。看起来可信，不等于经过了真实物体的光学测量。

## 2. 数据必须先把“同一个位置”说清楚

三维训练数据不只是一批图片。它还包括网格、表面点、法线、空间查询标签、相机，以及在不同灯光下渲染的参考图。它们必须对同一个坐标有一致的解释。

报告第3至4页讲形状预处理和采样，可以先分成两种问题。表面点告诉编码器“物体的边界在哪里”；空间查询点监督解码器“这个位置属于内侧还是外侧、表面在哪里”。只采表面点，并不能充分约束内部和外部。

发布代码提醒我们不要把“归一化”写成一个没有定义的动作。形状watertight脚本把最小坐标移到零附近；渲染脚本使用居中盒；推理加载器又按自己的尺度居中。它们的原点、范围和用途不同。照着拼接脚本之前，要明确每一步输出的坐标系，必要时进行显式转换。

有符号距离的正负号也需要追踪。教学中常用内负外正，但该采样脚本对libigl返回的距离取负；提取网格时还要处理面绕序和法线朝向。没有说明约定的“正数代表外面”，很容易在另一个实现里变成反话。

这类检查应先用解析球、立方体和几个已知查询点完成。若一个中心点被判成外部，先查坐标与标签，不能立即把错误归因于神经网络。

## 3. 形状网络与纹理网络需要分别读配置

2.1形状部分延续“形状自编码器加条件生成”的分工。自编码器先压缩已知网格，生成模型再从噪声产生可解码的形状潜表示。报告给出21层形状DiT、跳连与MoE结构，不能直接套用2.0的16双流加32单流。

固定发布配置后，可以进一步追到4096个潜词元、最后6层MoE、8个路由专家中选2个，另有共享专家。门控选中的概率默认不重新归一化。例如八个专家的概率中，最大的两个为0.3和0.2，选中权重之和可以仍是0.5，而不是自动变为0.6和0.4。

报告写到最长3072潜词元与DINOv2 Giant，发布形状配置却是4096和DINOv2 Large。另一方面，PBR参考特征路径又确实使用Giant。不能因为两处都有“DINOv2”，就让形状和纹理共用一行配置说明。

发布的形状微调入口读取表面数据，调用固定VAE编码后训练去噪器；它不是同时从头训练SDF重建和纹理网络。示例训练集、验证集还指向同一个小数据路径，因此示例跑通与新物体泛化是两项不同验收。

## 4. 两张材质图共享位置线索，不要求数值相同

把杯身的一块表面想成一张登记卡：一栏写底色，一栏写金属度，一栏写粗糙度。几栏必须对应同一块表面，但其中的数值各有含义。红色区域不必粗糙，金属区域也不必亮白。

发布PBR网络按`albedo、mr`两路组织潜图。法线和坐标图经VAE编码后重复提供给两路，噪声、法线潜图、坐标潜图合成12通道输入。每种材质另有77×1024的可学习条件词元。代码中的这些词元不是用户输入的77个自然语言单词。

材质自注意力为两路保留各自的Q、K、V投影。参考注意力则只从底色路取查询，读取同一份参考特征，再通过分支的值投影与输出投影提供内容。这里需要区分报告中“共享参考输出”的概述与固定源码的具体做法：后者并不是把一个最终张量原样复制给两路。

还不能仅凭“共享QK、各自V”就随手写一个等价优化。当前发布处理器先把不同材质的V沿通道连接，再划分多头，最后拆回材质。两头小例子与“每路先分别分头、各做一次注意力”的结果不同；一头例子则在数值容差内一致。这说明头维、材质维和通道维的排列必须逐步核对。它是实现等价性的检查，不是预训练画质结论。

参考UNet读取未加噪的潜图，时间为0。采样循环新建一个嵌套缓存，随后各步共享它，保存参考特征、DINO投影和位置索引。缓存有效的前提是输入物体、参考和位置约定没有变化。

先用两个位置做一个更小的加权算例。它只说明“权重相同、内容不同”，不抹去上面多头排列的实现差别。

<SharedMaterialLab />

## 5. 3D RoPE让跨视图查找看见表面坐标

两台相机都看见杯把连接处，但那个位置在两幅图片中的像素坐标不同。如果只按图片的行列匹配，就可能把杯把接到杯身另一侧。

位置图给每个可见像素提供物体空间中的坐标。代码先按小块汇总这些坐标，再量化为体素索引；随后在不同分辨率的跨视图注意力中，取出对应的位置编码。它依据的是几何位置，而不是简单把第1张图的第20个词元与第2张图的第20个词元配对。

RoPE对Q和K中的成对分量做旋转。二维的一对数可写成：

$$
R(\theta)
\begin{bmatrix}a\\b\end{bmatrix}
=
\begin{bmatrix}
a\cos\theta-b\sin\theta\\
a\sin\theta+b\cos\theta
\end{bmatrix}.
$$

对同一位置的Q和K使用同一个旋转，不改变它们的内积；不同位置使用不同角度，内积就能反映相对位置。这里的实现把每头通道约3/8分给X、3/8分给Y、1/4分给Z，在注意力计算之前旋转Q、K，V不旋转。它不是直接把一个位置向量加到隐藏状态上。

位置预处理本身仍要验证。当前量化函数会把半精度输入的白色背景原地改成零；连续处理下一层分辨率时，零可能被当作有效坐标参与平均。小例子中，同一粗层从新输入得到`[8,8,8]`，接在细层后却得到`[0,0,0]`。原创实现应让各层读取不变的位置图，并另存有效性掩码，避免把“没有观察”混同“位于原点”。

## 6. 两种灯光怎样监督同一种材质

训练数据为同一物体、同一相机准备不同灯光的参考图。它们的明暗不同，但目标底色和MR相同。模型分别读取两张参考，预测同一份加噪目标，再要求两次预测相近。

材质训练采用扩散模型的`v_prediction`。若干净潜图为`x`、噪声为`ε`，它的目标形式是：

$$
v_t=\sqrt{\bar\alpha_t}\,\varepsilon
-\sqrt{1-\bar\alpha_t}\,x.
$$

这里的`v`不等于形状Flow路径中的`x1−x0`。两者都可能被称为速度预测，但加噪路径、时间定义和恢复公式不同。发布材质配置记录1000个训练时间步，推理封装改用UniPC的15步采样；这也不是完整训练只做15步。

已读训练代码把两次底色误差平均、两次MR误差平均，再计算两次预测的一致性误差，最终组合为`0.85×(底色误差+MR误差)+0.15×一致性误差`。一致性项没有把其中一路停梯度。相同目标不意味着忽略输入，而是要求模型把随灯光变化的外观与不随灯光变化的材质区别开。

发布示例仍有需要修正的配套细节：配置的模型模块路径与固定仓库布局不一致；目标底色、MR、法线、坐标图分别调用随机图像增强，没有共享同一组变换参数。若它们各自旋转或平移，像素对应关系会被打乱。完整训练设计必须把相关图层的变换同步，并明确法线、坐标等物理字段怎样随变换更新。

## 7. MR图片怎样成为可用的材质文件

生成器内部MR图的R通道被当作金属度，G通道被当作粗糙度。主导出链先把二者拆成独立灰度贴图，再写OBJ/MTL。这个中间图不能直接改名为glTF的金属度粗糙度贴图。

[glTF 2.0规范](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#metallic-roughness-material)规定，合并的金属度粗糙度贴图用G存粗糙度、B存金属度，按线性数值解释；底色RGB使用sRGB编码。把粗糙度当颜色做同样的伽马处理，会改变它的数值含义。

仓库有一个独立辅助函数，会把两张灰度图打包为`R=255、G=粗糙度、B=金属度`；但主pipeline实际调用另一条Blender转换路径。验证辅助函数的几个像素，不足以证明主GLB已经正确绑定材质。主转换异常时返回False，而外层仍会返回OBJ路径，所以完整实验应重新打开文件，核查贴图、通道、材质绑定以及在新灯光下的表现。

### 文件能打开，杯子的材质就对了吗？ {#read-back-material}

假设杯体的金属度是 0.8，粗糙度是 0.2。各乘 255，得到 204 和 51。内部图把 204 放进红通道。如果直接把它当作 [glTF 的金属度粗糙度图](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#metallic-roughness-material)，读取端会去蓝通道寻找金属度，红通道里的 204 就用不上了。

用[实验 154](/zh-cn/labs/star-surface)的导出器做一个小三角形。按实验页准备环境，在解压后的 `154-star-surface` 目录中新建 `check_channels.py`，放入下面的代码，运行 `python check_channels.py`。这里只用三角形、固定的颜色和法线。临时目录退出时自动清掉。

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from star3d_assets.gltf import export, load, query

points = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
faces = [[0, 1, 2]]

def normal(p):
    return np.tile([0, 0, 1], (len(p), 1))

def check(folder, metal, rough):
    def material(p):
        return np.tile([0.5, 0.5, 0.5, metal, rough, 0], (len(p), 1))

    path = export(folder, points, faces, material, normal, "channel-test")
    asset = load(path)
    values, _ = query(asset, np.array([0]), np.array([[1/3, 1/3, 1/3]]))
    with Image.open(folder / "mr-0.png") as image:
        rgb = image.getpixel((1, 1))
    print(folder.name, rgb, np.round(values[0, 3:5], 2).tolist())

with TemporaryDirectory() as tmp:
    check(Path(tmp) / "expected", 0.8, 0.2)
    check(Path(tmp) / "swapped", 0.2, 0.8)
```

每个点都给六个数，依次为红、绿、蓝、金属度、粗糙度、星形标记。三角形上处处相同，任选一个内部点就能检查。三个 `1/3` 表示把三个顶点等权相加，读回中心点的材质。

<div class="model-comparison compact-numbers">

| 输入 | PNG 红、绿、蓝 | 读回金属度、粗糙度 |
| --- | --- | --- |
| 按约定填写 | 255、51、204 | 0.8、0.2 |
| 两项填反 | 255、204、51 | 0.2、0.8 |

</div>

两次都能通过文件校验。第二次从一开始就填反了，校验只能说明保存后没变。把数值和原来的杯子设计对照，才能发现这处错误。实验写出的是带独立 PNG 的 glTF，小三角形只检验这条通道约定。

回到混元的导出程序。[早期实现](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/82920d643c0dc2f7bfd7255f45f62d386edfe60c/hy3dpaint/DifferentiableRenderer/mesh_utils.py#L17)载入模块时就导入 Blender 的 Python 接口 `bpy`。[后续入口](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/cb8965df64dd1b462fd77cbe86d7728e6b2e23ef/hy3dpaint/textureGenPipeline.py#L106-L109)把这项检查放到请求 GLB 时。如果只需要带贴图的 OBJ，可以给新版传 `save_glb=False`。绘制纹理仍用到网格补绘和光栅化组件。即使请求了 GLB，[转换函数](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/cb8965df64dd1b462fd77cbe86d7728e6b2e23ef/hy3dpaint/DifferentiableRenderer/mesh_utils.py#L272-L297)在导出阶段也可能返回 False，外层拿到的依旧是 OBJ 路径。要检查交付给别人的 GLB，就打开那个 GLB。

### 两张图都只补一个点，为什么只留一张？ {#one-new-texel}

视角选择也影响覆盖。2.1发布版有30个候选，先取六个基础方向，再按新增可见三角形面积贪心补充，增益超过全网格面积1%才继续；示例最大值设为6，便不会追加。这个指标不是UV像素面积，也不等于新增图案信息量。

选好相机后，还要把各张图投到摊平的表面上，合成一张纹理。先单独看两次试验。每次只多来一个视角，都只补上一个从未画过的纹理像素。

<div class="model-comparison compact-numbers short-counts">

| 有效像素 | 已画像素 | 重复比例 | 合并方式 |
| ---: | ---: | ---: | --- |
| 100 | 99 | 99% | 参与混合 |
| 101 | 100 | 约 99.01% | 整张跳过 |

</div>

[合并代码](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/cb8965df64dd1b462fd77cbe86d7728e6b2e23ef/hy3dpaint/DifferentiableRenderer/MeshRender.py#L1382-L1401)数的是当前视角中权重大于零的位置。重复比例**超过** 99% 才跳过，恰好相等仍然保留。第二次试验的那一个新点就这样漏掉了。如果杯把内侧的缺口只占这么一点，最后还得靠其他视角或后续补绘。

两路视图会经过RealESRGAN放大、烘焙与补洞，最后保存时贴图又降采样。文件名或某一中间尺寸不能代替最终资产检查。补出的颜色与材质让文件更完整，但遮挡区并没有因此获得真实观测。

## 8. 读完后，把分工和证据对应起来

报告图6把不同方法生成的几何交给同一纹理方法，图7则比较完整资产，二者控制的变量不同。表中图像相似度也不能直接证明杯把数量、连通性或真实粗糙度正确。跨报告的LPIPS还涉及不同任务和统计口径，不能仅用两个版本表里的数字计算改进倍数。

可接着读[混元三维专题](/zh-cn/models/hunyuan-3d)、[2.0带读](/zh-cn/papers/hunyuan3d2)及[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。[2.5带读](/zh-cn/papers/hunyuan3d25)继续比较共享材质权重、局部放大和加速。[Lab154](/zh-cn/labs/star-surface)已把形状、表面标签、材质、光照响应与联合成功分别评分；解析控制通过不等于短训练模型已经学成。

<details class="check-question"><summary>两张照片都灰，为什么不一定是同一种材质？</summary>

像素同时受材质、灯光和相机影响。换灯后，两种材质可能出现不同高光与反射；单张照片的颜色不能唯一决定材质。
</details>

<details class="check-question"><summary>形状与PBR都用DINO，是否配置相同？</summary>

不是。固定形状发布配置使用Large，PBR参考路径使用Giant。论文概述和具体组件配置要分别核对。
</details>

<details class="check-question"><summary>3D RoPE在这里旋转哪些量？</summary>

它在跨视图注意力前旋转Q和K的成对分量，V不旋转；位置来自量化后的物体空间坐标，不是直接相加的隐藏状态偏置。
</details>

<details class="check-question"><summary>为什么每层位置量化应读取不变的输入？</summary>

前一层若把白色背景改成零，后一层可能把它当有效原点加入平均。应保留原始位置和独立有效掩码，避免跨层污染。
</details>

<details class="check-question"><summary>生成MR图的R通道能直接当glTF合并图的R通道吗？</summary>

不能。这里内部R代表金属度，glTF合并图把金属度放B、粗糙度放G。需要转换并验证材质绑定与颜色空间。
</details>

<details class="check-question"><summary>两种灯光的训练对照为什么还需要同步图像增强？</summary>

底色、MR、法线和坐标图描述同一表面。若每张图独立随机变换，监督位置会错开，模型面对的就不再是同一个几何问题。
</details>

继续阅读：[混元三维专题](/zh-cn/models/hunyuan-3d)、[1.0带读](/zh-cn/papers/hunyuan3d1)、[2.0带读](/zh-cn/papers/hunyuan3d2)、[2.1带读](/zh-cn/papers/hunyuan3d21)、[2.5带读](/zh-cn/papers/hunyuan3d25)与[正面有星实验](/zh-cn/labs/star-surface)。主线可接[潜空间图像生成](/zh-cn/course/16-multimodal/latent-image-generation)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。
