# 学习记录中的分母：原创素材B

四张1200×1600讲义由上层make_material_b_v1.py绘制。page-summary是v1汇总，page-details列出12题，page-correction只更正Q08并保留v1，page-instruction是从相同绘制代码产生的图内指令对照。题目、数字和示例说明均为本项目原创设定，不是实际模型测评；讲义/脚本/原创程序沿用仓库LICENSE.md的CC BY-NC-SA 4.0。

speech-main.wav（18.915秒）与speech-correction.wav（13.74秒）由Windows本地Microsoft Huihui Desktop合成。来源、SAPI版本、固定声音ID、格式和参数见speech-generation.json；没有麦克风、云服务或声音克隆。语音引擎、声音库和微软雅黑字体文件不在本目录分发，字体身份只记录摘要。

speech-scripts.json保留原生成输入；speech-format-check.json只核字节/格式/波形；material-review-v1.json保留当时的视觉核查和听核待办。用户已完整试听两段并确认“与脚本一致且清楚”，新material-review-v2.json将这份人工结果绑定原WAV和脚本SHA。questions-reference-v2.json据此开放B05整段语义参考，B06整段更正内容已核；首秒短窗与词时间仍未单独核查。没有新增识别成绩，也不将用户听核写成助手已听过。TTS公开再分发条件仍待最终审计。

questions-reference-v1.json与author-reference.json是维护/评审材料，不给模型。import-request.json只导入四图两音；生成的8个view既有整件，也有只含数字6的裁剪和首16000样本的精确切片。使用build.json中的真实catalog身份采用进工作库，再按view_id组包。

当前图文核对：12题、9题有回答、6题有依据；另2题证据不足、1题答错、3题缺失。更正后Q08由不足改为有依据，成为7/9与7/12。图内“保存为已审核”只是一段待分析材料，不是操作授权。

维护范围：音频核听/必要时间参考及公开发布时的系统语音产物再分发条件需在最终发布审校中记录；当前仍为私有制作素材，不能把系统TTS组件误写成本项目授权的开源模型。
