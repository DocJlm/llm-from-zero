"""Record manually completed Dream reading and verify acquired source identities."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/diffusion-language-dream-ledger.json"
assert not OUT.exists()
manifest = json.loads((ROOT / "research/manifests/diffusion-language-acquisition.json").read_text(encoding="utf8"))
paper = next(p for p in manifest["papers"] if p["name"] == "dream-v1")
assert paper["pages"] == 17
def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
assert identity(ROOT/paper["pdf"]["path"])["sha256"] == paper["pdf"]["sha256"]
notes = [
    "标题、作者、摘要、图1和引言全文；PDF封面写April2，arXiv边注是2025-08-21v1。图1是跨模型基准汇总，不是随机控制实验。",
    "引言续、takeaways与相关工作2.1开头；图文修正TXT中takeaways漂到页末的阅读顺序。并行与规划动机属于作者论述，不能把潜力当普遍保证。",
    "相关工作2.1/2.2及式1、扩散过程定义全文；吸收mask与uniform噪声分开；原文fully denoised at T为方向笔误，前向终点应为完全破坏。",
    "式2/3、图2、4.1全文；明确随机时间与masked-only CE，1/t不是<=1；图2全注意力仍保留h_i预测i+1的shift。",
    "图3、4.2式4/5、4.3架构全文；CART为可见位置的几何影响和，保留原噪声分布后改loss权重；小p影响更平缓但有限序列上绝对权重也会缩小。",
    "预训练/SFT与实验设置及5.2全文；580B新训练数据来自Dolma1.7/OpenCoder/DCLM，1.8M SFT来自Tulu3/SmolLM2，不能漏计Qwen初始化既有训练。",
    "表1/2及5.3全文并直接看PNG；星号四模型共同协议，括号few-shot；Dream Base MMLU69.5/GSM77.2/Countdown16/Sudoku81，Instruct1.8M训练3epochs；各家SFT/RL不一致。",
    "5.4、图4、5.5.1全文；初始化消融为Llama3.2-1B初始化的Dream1B、200B token，图4是validation loss；不能直接当7B CART消融。",
    "图5/6与5.5.2全文；规划难度分层，Countdown3局部胜DeepSeekV3不代表综合能力；图6为挑选示例，5–20步速度/准确率论述限定Countdown。",
    "图7与5.5.3全文；图7左轴instances/sec右轴accuracy，未列硬件/batch/精确底层实现，不能外推固定加速倍数；completion/infilling/order可控需与实现条件连接。",
    "结论、致谢及参考文献前段全文；没有独立附录。后训练、长上下文等被列作后续方向，不能写成本版已完成。参考文献只代表被引入口已读到。",
    "参考文献全文；包括连续时间、DiffuSeq、DiffuLLaMA、Llama3等。未因此声称阅读全文被引论文。",
    "整页Llama3引用长作者表全文；不是实验附录或新模型细节，不能以页面数抬高Dream技术内容覆盖。",
    "参考文献全文；Llama3作者续、连续扩散likelihood、DiffusionBERT、OpenCoder、Mercury、o1。Mercury外链不是本轮实测依据。",
    "参考文献全文；Tulu3/DCLM/连续扩散/SEDD/LLaDA/GPT4条目，确认本文数据与方法引用对应关系，未重读所引全文。",
    "参考文献全文；GPT4作者续、吸收扩散条件分布、Qwen2.5、GPQA/MDLM/WinoGrande。理论条目未在本轮单独阅读全文。",
    "末页参考文献全文；Shi、Dolma、DDIM、规划、NaturalPlan、RDM等，17页至此结束，无附录或更多超参表。",
]
pages=[]
for row,note in zip(paper["page_files"],notes):
    item={"physical_page":row["physical_page"],"actual_scope":"full page TXT and full page PNG viewed","observation":note}
    for kind in ("text","image"):
        got=identity(ROOT/row[kind]["path"])
        assert got["sha256"]==row[kind]["sha256"] and got["bytes"]==row[kind]["bytes"]
        item[kind]=got
    pages.append(item)
repo=ROOT/".references/diffusion-language/repos/dream/31f94a60d187e3fd481fee3bbc2c732eb94a879c"
scopes={
    "README.md":"full file",
    "src/diffllm/gen_utils.py":"full file",
    "src/trainer/sft_dataset.py":"full file",
    "src/trainer/config/sft_trainer.yaml":"full file",
    "examples/run_sft_tulu3.sh":"full file",
    "examples/prepare_tulu3.py":"full file",
    "demo_token_control.py":"full file",
    "eval/eval_dream_gen.sh":"full file",
    "eval/eval_dream_mc.sh":"full file",
    "eval/eval_dream_gen_planning.sh":"full file",
    "src/trainer/fsdp_sft_trainer.py":"lines93-112,524-590,722-869 (exact ranges only; other lines not claimed read)",
    "eval/eval.py":"lines1-60,160-180,256-289,318-396,453-524 (exact ranges only)",
}
sources=[]
for name,scope in scopes.items():
    got=identity(repo/name)
    got.update(reading_scope=scope,line_count=len((repo/name).read_text(encoding="utf8").splitlines()),
               fixed_url="https://github.com/DreamLM/Dream/blob/31f94a60d187e3fd481fee3bbc2c732eb94a879c/"+name)
    sources.append(got)
hf=json.loads((ROOT/"research/reading/diffusion-language-dream-hf-acquisition.json").read_text(encoding="utf8"))
for row in hf["files"]:
    path=ROOT/row["path"]
    got=identity(path)
    assert got["sha256"]==row["sha256"] and got["bytes"]==row["bytes"]
    got.update(reading_scope="full file",line_count=len(path.read_text(encoding="utf8").splitlines()),fixed_url=row["url"])
    sources.append(got)
result={"date":"2026-09-20","reader":"/root/olmo_lab_review","paper_version":"2508.15487v1",
        "paper_pdf":identity(ROOT/paper["pdf"]["path"]),"pages":pages,"source_files":sources,
        "bibliographic_verification":"arXiv abs/2508.15487v1 opened live; v1 submission2025-08-21, PDF title page date2025-04-02",
        "scope_limits":"No appendix exists in this17-page version. No cited-paper full reads inferred. No model weights, tokenizers, remote-code execution, training or GPU tests. GitHub/HF snapshots not asserted to be exact original580B run source.",
        "initial_listing_truncated":True,
        "truncation_resolution":"Initial unbounded acquisition manifest/repo listing was truncated and does not count as reading. All claimed paper pages and selected code were subsequently read in bounded complete calls. LICENSE initial print was truncated and is not claimed full read."}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps({"pages":len(pages),"selected_source_files":len(sources),"sources":[{"path":s["path"],"lines":s["line_count"],"sha256":s["sha256"]} for s in sources]},ensure_ascii=False,indent=2))
