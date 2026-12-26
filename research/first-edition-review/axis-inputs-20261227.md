# 一张图和一批灰度图的实物对照

2026-12-27。由[固定作业中的形状警告](../reading/leedl-axis-20261227.md)回到本书的第 1601 课。使用[图像实验包](../../docs/public/labs/vision-alignment/vision-alignment.zip)里 80 字节的 grid.png。核包摘要，再核两个成员、本地 Lab97 原件与网页 I01 解码记录。试验没有使用作业的图片、模型或解答。

## 哪个维度表示宽度

[实验程序](axis-inputs-20261227.py)分别送单张、直接按多张传数组、显式增加批次轴和装进单元素列表。最后两种先核批次长度为 1，再取出图像。[结果](axis-inputs-20261227.json)中 one、batch、list 的样本完全相同。raw 记录把原三维数组直接交给复数参数的结果。

| 处理 | 单张的左上样本 | 复数参数结果左上连续几个数 | 不同的数值位置 |
| --- | --- | --- | ---: |
| 水平翻转 RGB | 40、20、215 | 245、5、10 | 36 / 36 |
| 追加全 255 的透明度通道再水平翻转 | 40、20、215、255 | 255、245、5、10 | 48 / 48 |
| JPEG 处理原小图 | 38、1、177 | 12、18、235 | 36 / 36 |
| 重复小图并截取 32×32 后做 JPEG 处理 | 37、3、177 | 9、16、236 | 2,984 / 3,072 |

翻转以原数组沿第 1 轴或第 2 轴倒序作为独立对照，轴从 0 数。两种处理同样返回三维数组。RGB 误传产生 SuspiciousMultiImageShapeWarning，四通道误传无该警告。四通道仅做翻转。JPEG 两例另记录库的弃用警告。

JPEG 试验在调用原有保存函数前记录颜色模式、宽、高和实际质量参数。原图一次 RGB 保存宽 4 高 3，误传时三次灰度保存均为宽 3 高 4。第二例将本书小图纵向复制 11 次、横向复制 8 次，取前 32 行，正确输入只保存一次 32×32 彩图，误传时变为 32 次宽 3 高 32 的灰度保存。即使最后数组长度和形状相同，两组文件也不能混为同一变换。

## 版本与实际查看范围

使用 [imgaug 0.4.0](https://pypi.org/project/imgaug/0.4.0/) 的 Python wheel，SHA-256 为 `ce61e65b4eb7405fc62c1b0a79d2fa92fd47f763aaecb65152d29243592111f9`。核过该发布物中下列五个文件与源码标签 0.4.0 的 Git 文件标识一致，回执另记每个文件的 SHA-256。查了[单张与多张的形状说明](https://imgaug.readthedocs.io/en/latest/source/api_augmenters_meta.html)、[翻转示例](https://imgaug.readthedocs.io/en/latest/source/api_augmenters_flip.html)与[JPEG 参数](https://imgaug.readthedocs.io/en/latest/source/api_augmenters_arithmetic.html#imgaug.augmenters.arithmetic.JpegCompression)，实现只核以下采用段落。

- [meta.py 第 1924–1934 行](https://github.com/aleju/imgaug/blob/0.4.0/imgaug/augmenters/meta.py#L1924-L1934)把单张先装进列表，复数输入走另一条检查。[base.py 第 20–38 行](https://github.com/aleju/imgaug/blob/0.4.0/imgaug/augmenters/base.py#L20-L38)的这条提醒要求数组恰为三维，末轴为 1 或 3。
- [normalization.py 第 130–153 行](https://github.com/aleju/imgaug/blob/0.4.0/imgaug/augmentables/normalization.py#L130-L153)区分三维数组与图像列表。前者在最后补一个通道轴，后者保留列表里已有的三维图像。看[第 525–565 行](https://github.com/aleju/imgaug/blob/0.4.0/imgaug/augmentables/normalization.py#L525-L565)可知对数组恢复时又取掉了这个轴。
- [flip.py 第 877–885 行](https://github.com/aleju/imgaug/blob/0.4.0/imgaug/augmenters/flip.py#L877-L885)按批逐一选图，另查第 718–753 行的分派与切片。翻转概率设为 1。
- [arithmetic.py 第 4752–4765 行](https://github.com/aleju/imgaug/blob/0.4.0/imgaug/augmenters/arithmetic.py#L4752-L4765)按批调用处理函数。[第 1407–1470 行](https://github.com/aleju/imgaug/blob/0.4.0/imgaug/augmenters/arithmetic.py#L1407-L1470)用 101 作分母，传入的压缩强度 70 经换算后取整，实际交给编码器的质量参数为 31。两项参数含义不同。

## 如何复查

在与回执版本相符的独立环境中运行 `python -B -X utf8 research/first-edition-review/axis-inputs-20261227.py`。本次沿用已有的 Python 3.13.7 及数值、图像环境，单独在临时目录加载 imgaug 0.4.0、scikit-image 0.25.2、imageio 2.37.0、tifffile 2025.3.30、shapely 2.1.1、lazy-loader 0.4 六个二进制或纯 Python wheel。没有改全局依赖或读者包。每次运行四例各做四种输入，再反序复测。独立运行两次全部相符。首次生成的回执在复测时只读。安装临时目录已释放。

这些数据只描述该环境、给定数组及固定参数。没有推断原课堂环境的库版本、其他编码器的逐字节结果、识别结果或模型质量。
