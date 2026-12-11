"""Assemble the offline records and optional reader-side replay. Meta source and files stay external."""
import json
from pathlib import Path
from runpy import run_path
from part16_reader_archive import ROOT,pack


if __name__=="__main__":
    script=ROOT/"labs/20-text-tokenization/token_fields.py"
    module=run_path(str(script))
    samples=module["samples"](json.loads(module["SNAPSHOT"].read_bytes()))
    script.with_name("llama-samples.json").write_bytes((json.dumps(samples,ensure_ascii=False,indent=2)+"\n").encode())
    files=[script,module["PROBE"],module["MANIFEST"],module["SNAPSHOT"],ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    instructions="""从含 labs 和 research 的解压目录运行。使用 Python 3.10 或更新版本。

离线，仅读本书的固定观察记录，只用标准库。
python -X utf8 labs/20-text-tokenization/token_fields.py --sample 9
python -X utf8 labs/20-text-tokenization/token_fields.py --sample 4

可把编号换成 1 到 12。9 是消息结束标记的字面文字，4 是独木舟，12 是一个预留标记。
literal 是按普通文字得到的编号。hex 逐项给字节，pieces 逐项给增量解码器这次已经能输出的文字。
versions 顺序为 llama3、llama-models。allowed 是允许识别特殊项时的编号。
in_stop 只查询该分词类自己的停止集合，不表示实际服务一定这样结束回答。

可选的原实现复查。先看 research/manifests/llama-token-fields-20261211.json 的版本和来源。
原件归 Meta 所有，项目许可见以下两个位置，原始实现、许可文本和词表均未随包分发。
https://github.com/meta-llama/llama3/blob/a0940f9cf7065d45bb6675660f80d305c041a754/LICENSE
https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama3/LICENSE

python -X utf8 labs/20-text-tokenization/token_fields.py --fetch
这一步按固定地址取六份文件到 .references 并校验，不运行上游代码。
若同名缓存校验失败，请换空目录，例如在下载和复算两条命令后都加 --cache fresh 。

在独立 Python 环境安装依赖，再运行两版固定的上游分词代码。
python -m pip install tiktoken==0.12.0
python -B -X utf8 labs/20-text-tokenization/token_fields.py --replay

最后一步可以断网。两版类读取同一个 tokenizer.model，全量核编号及十二组输入。
本练习没有运行神经网络或聊天服务，也不声称两个原始发布包各自的词表相同。
"""
    pack("token-fields",ROOT/"docs/public/labs/token-fields/token-fields.zip",
         files,instructions,Path(__file__).with_suffix(".json"))
