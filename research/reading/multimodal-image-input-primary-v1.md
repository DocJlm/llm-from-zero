# 1601图像输入：Pillow一手合同接读 v1

2026-10-06，root。只覆盖明确列出的Pillow 12.3.0文档；不是整套Pillow源码通读，也不是Lab97运行验收。上游HTML/抽取文本留在`.references/multimodal-image-input/primary-v1/`，采集与身份见`research/manifests/multimodal-image-input-primary-v1.json`，逐段状态见同目录对应ledger。

采集清单保留“采集时未读”的历史状态，以下是其后的实际阅读。不因下载网页、PyPI元数据或定位API而标全文读完。Pillow仍未安装，没有执行其API或生成实测图片/曲线。

## 已实际阅读的范围

- Concepts正文285行全文，包含Bands、Modes、Size、Coordinate system、Palette、Colors、Info、Transparency、Orientation、六种重采样方法及比较表。此前只读Bands至Coordinates，本次补齐后半，最终又分段核对全页。官方链接：[Concepts](https://pillow.readthedocs.io/en/stable/handbook/concepts.html)。
- File handling正文101行全文，包括四种文件输入写法、单/多帧生命周期、TIFF说明、已关闭文件反例与最后的使用建议。官方链接：[File handling](https://pillow.readthedocs.io/en/stable/reference/open_files.html)。
- Image页仅选定API连续段：open、alpha_composite、new/fromarray、convert/copy/crop、resize、tobytes、transpose/verify/load/close。未将1980行全页标已读，没有读取这些API指向的C实现。官方链接：[Image](https://pillow.readthedocs.io/en/stable/reference/Image.html)。
- ImageOps仅EXIF方向处理及contain/cover/fit/pad相关完整文字、参数、例子和结果尺寸表；前面的色调等API未读。表内五张示意图仅见链接占位，未获取/观看，不能写成图像已核。官方链接：[ImageOps](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html)。

## 可进入1601的问题和例子

1. **文件不是像素数组。** `open`先识别格式，像素可延后到load或后续操作才解码；`verify`也不等于实际解码，之后要重新打开才读图。读者可先比较“文件存在”“格式识别”“像素真正可取”三步，把损坏或关闭文件错误放在实际发生的步骤。Lab97应记录原文件SHA与解码后的模式、尺寸、像素序列SHA，不能把文件压缩字节数等同于模型输入大小。
2. **三个数字究竟是哪三个通道。** mode声明类型/位深；RGB与RGBA并非只是不同数组长度，alpha还影响显示合成。P是调色板索引，直接转NumPy只得到像素值而丢失调色板，不能把索引当RGB颜色。RGBa又是预乘alpha，与RGBA不同。拟用原创微小网格逐格标坐标/数值，先作RGB/灰度/调色板转换，再讨论模型需要的通道。
3. **宽高与行列不能只记一个shape。** Pillow size顺序是(width,height)，坐标(x,y)从左上开始并指像素角，(0,0)像素中心在(0.5,0.5)。拟用宽高不相等的网格、不同角点标记，迫使宽高颠倒可被观察。NumPy HWC→CHW只是轴置换，具体dtype/range规范还需固定NumPy与实际视觉处理器合同，不能把Pillow文档当模型输入规范。
4. **透明像素没有唯一的RGB背景。** `alpha_composite`要求两幅图模式/尺寸对应；明确背景后合成，才谈最终RGB。当前文档不足以证明简单`convert('RGB')`等于白底合成；不照抄这种直觉。拟把全透明但RGB值不同的像素、半透明像素与白/黑背景分开，记录原值与最终显示值。
5. **方向标签与像素排列是两件事。** EXIF Orientation可能要求旋转或镜像。`exif_transpose`按非1方向处理并移除方向信息；默认返回新图，即使无需变换也返回副本，in_place=True则返回None。拟保留文件原件，并使用不对称角点网格观察规范化前后宽高和位置。是否执行了第二次方向处理也应能由记录看出。
6. **“改成同样大”至少有四种意思。** 直接resize指定宽高；contain保比例装进边界；cover保比例覆盖边界但结果可超出目标；fit再裁成目标宽高；pad补背景至目标宽高。拟用边缘上有编号的长方形图，记录哪些原像素仍进入输入，避免把裁掉题目边缘与模型没看懂混为一谈。thumbnail原地修改，不能随手当作返回新图的同义方法。
7. **重采样会改变像素。** resize的默认/可选方法依mode而异，1/P模式强制nearest。实验应显式设方法，并把最近邻的可手算坐标案例与有加权/取整的结果分开。文档的星级比较表只是定性说明，没有硬件、图集、误差或时延统计；不能复制成自己的实测性能表，也不能据此声称一种滤镜对所有视觉任务最好。
8. **关闭文件与销毁图像对象不同。** 单帧在load后可脱离文件；多帧可能仍需seek读取。context manager关闭文件但不销毁已加载的图像核心，Image.close则销毁核心。拟选择单帧、上下文内load/copy的清晰读法，先不把多帧动画读入教学入口。严格记录支持格式/像素上限与拒绝分支，不关闭解压像素保护来“解决”错误。

## 尚待核实的具体疑点

- ImageOps.fit的centering文案把(1.0,0.0)称作“bottom left”，同段的逐轴裁剪描述却说从左侧裁、顶部不裁；文字方向疑似不一致。采用该角落例子前需读实际fit源码并用原创位置网格核对。现阶段不把其中一句译成已证事实；中心(0.5,0.5)的说明没有这个矛盾。
- 数组往返不能恢复调色板或色彩空间元数据；要区分“读取dtype/mode”和“颜色已校准”。本章不以常见8位RGB路线代替完整ICC/色彩管理说明，特殊模式是否拒绝或显式转换需要在Lab97合同中固定。
- 具体EXIF码到位置变换、裁剪半开边界、resize坐标/取整、alpha整数舍入尚未用本项目程序验证；文档段落阅读不能替代这些实测。像素本身的教学例子不需要模型，但仍需先冻结作者给定输入和独立手算预期。

## 下一步与未完成项

先固定Lab97的输入和输出合同：小网格、文件原件、方向/透明度/缩放路线、HWC/CHW与数值范围、逐阶段来源和错误；再安装明确版本、实现和核结果。模型家族各自的视觉处理器尺寸/裁剪/normalize/视觉token规则另在后续单元按各一手实现核查，不能把此通用图像I/O实验冒充某个多模态模型的真实预处理。

本记录新增唯一Datawhale全文0；新读Pillow完整文档页2、API选段2页。Pillow安装0，Lab97实现/运行0，模型/真实tokenizer/GPU调用0。1601正式正文尚未写，17方向整体范围不变。

## 同日补充：直接核采用函数源码

已保存官方文档显示的ImageOps.py（Pillow12.3.0），只读contain/cover/pad的281–392行、fit的554–642行、exif_transpose含overload的735–806行，共273行；其余函数未读。HTML原件和抽取源码身份在research/manifests/multimodal-imageops-source-v1.json，抽取后只作AST语法解析，没有导入/执行上游代码。来源：[官方ImageOps源码](https://pillow.readthedocs.io/en/stable/_modules/PIL/ImageOps.html#fit)。

fit的两个centering分量分别乘以横向、纵向剩余裁剪量，因此(1,0)将保留区域靠右、靠上；代码计算与文档逐轴解释一致，与其“bottom left”标签不一致。这个结论来自源码分析，尚非像素实测。后续原创网格会把该方向明确标为右上，不照译错误标签。

另记录直接影响实验合同的三点：contain/cover使用round决定保比例的另一边尺寸，不能把理论比例值当最终整数尺寸；pad先contain再补背景，centering越界时截到[0,1]；fit越界centering恢复0.5、非法bleed恢复0，不能因为文档说“不能”就假定函数一定抛错。Lab97应先自行检查参数，明确教学合同和库内部回退的差别。

exif_transpose先load，再取Orientation；源码对2–8显式选择转置方法，6对应ROTATE_270、8对应ROTATE_90，并在实际变换后清除EXIF及相关XMP方向字段。现在已核该码值映射，未核底层像素转置内核，也未运行自制EXIF文件。源文件中的作者/版权注记保留在快照，未将上游源码复制到本项目实验实现。
