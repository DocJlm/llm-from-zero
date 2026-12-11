"""Materialize original aggregates, never the five external JSON files."""
import json
from pathlib import Path
from runpy import run_path
from part16_reader_archive import ROOT,pack

S="answer-units"
PATH=ROOT/"labs/180-card-ballots/answer_units.py"


def build():
    app=run_path(str(PATH))
    def raw(group):
        return app["originals"](app["CACHE"],group,False)
    votes=app["ballot_rules"]()
    charts=app["charts"](raw("charts"))
    tokens=app["tokens"](raw("tokens"))
    assert tokens["package"]=="0.22.1"
    view=app["SAVED"]
    view.write_bytes((json.dumps(dict(votes=votes,charts=charts,tokens=tokens),ensure_ascii=False,indent=2)+"\n").encode())
    members=[PATH,PATH.with_name("run.py"),PATH.with_name("cards.json"),app["SOURCES"],view,
             ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    help_text="""从包含 labs 的 answer-units 目录运行。Python 3.10 或更新版本，默认只需标准库。
一、原始展牌与四份答卷
python -B -X utf8 labs/180-card-ballots/answer_units.py votes --correct 8
会重新枚举全部 65536 张对错表，再取出恰好答对八次的情况。joint 每行依次是至少一次答对的题数、四次全对的题数和这样的表有几张。去掉 --correct 8 可看全部计数。
cards 各自的 draws 依次使用原登记顺序不放回、把先后顺序也算入的不放回、按次放回。每行的五个数依次为取法总数、至少命中一次、投票平票取最早的并列项、平票取最晚的并列项、四次全对。空签占位置但没有票。题目和答签是本书手写例子。

二、ChartQA 的问题和图
python -B -X utf8 labs/180-card-ballots/answer_units.py charts --sizes 1,5
假定只答对原始行数为 1 或 5 的那几组图。images 按图文件名等权，questions 按原始行，distinct 只给图名、问题和参考答案三项都相同的记录留一行。分组先确定，合并后不重新分组。去掉 --sizes 1,5 可看保存的汇总。repeat_locations 的数组索引从 0 开始。

三、教师和学生的词表
python -B -X utf8 labs/180-card-ballots/answer_units.py tokens --example 1
查看保存的记录。例号为 1 到 5。input 是本书输入，versions 标明用谁编码。decode 下的三个结果分别来自相应的解码器。missing 非空时不把缺失编号跳过去拼接。去掉 --example 1 还能看到按基础词表键比较的结果。

可选的原件复查
确认可下载公开来源后再加 --fetch。下载地址、版本、每个文件的字节数与 SHA-256 都在 research/manifests/answer-units-20261211.json。保存在当前包的 .references 下。原件不随包分发，许可与使用条件以各来源为准。
python -B -X utf8 labs/180-card-ballots/answer_units.py charts --fetch
只取 ChartQA 固定提交的两份测试 JSON，不执行仓库代码，不调用模型。来源 https://github.com/vis-nlp/ChartQA/tree/044eabfc306abfe9340c5741f0093aefc5973d06
若要重算分词，请在独立环境安装 tokenizers 0.22.1。
python -m pip install tokenizers==0.22.1
python -B -X utf8 labs/180-card-ballots/answer_units.py tokens --fetch
只取 DeepSeek-R1-0528、DeepSeek-R1-0528-Qwen3-8B 与 Qwen3-8B-Base 的固定 tokenizer.json，不下载模型权重。载入的是分词器数据，不运行项目外 Python 代码。
两种 --fetch 都会核对字节并重算，已有同名文件发生差异时停止。要用另一个目录可加 --cache fresh-data。原件齐全后把 --fetch 换成 --replay 就能离线复核，使用同一缓存目录。
"""
    pack(S,ROOT/f"docs/public/labs/{S}/{S}.zip",members,help_text,Path(__file__).with_suffix(".json"))


if __name__=="__main__":
    build()
