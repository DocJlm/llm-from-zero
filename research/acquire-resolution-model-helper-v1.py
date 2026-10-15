"""Pin only the adopted causal-loss helper and record precise additional reading scope."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
def identity(path):
    data=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def main():
    out=ROOT/'research/manifests/multimodal-resolution-model-helper-v1.json';assert not out.exists()
    commit='47b0e478f324b54f177ea7998a0791870fdd0324'
    url=f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/src/transformers/loss/loss_utils.py'
    with urllib.request.urlopen(url,timeout=30) as response:
        data=response.read();effective=response.url;status=response.status
    installed=ROOT/'.venv-dense/Lib/site-packages/transformers/loss/loss_utils.py'
    assert data==installed.read_bytes()
    folder=ROOT/'.references/multimodal-resolution/model-protocol-source-v1';folder.mkdir(parents=True,exist_ok=True)
    path=folder/'loss_utils.py';assert not path.exists();path.write_bytes(data)
    model_dir=ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'
    repository=json.loads((model_dir.parent/'repository.json').read_text(encoding='utf-8'))
    shards=[s for s in repository['siblings'] if s['rfilename'].endswith('.safetensors')]
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),transformers_commit=commit,
        helper=dict(url=url,effective_url=effective,http_status=status,identity=identity(path),
            installed_identity=identity(installed),installed_exact_match=True,reading_status='partial_text_read',
            read_lines=[[28,67]],evidence=['ac2de2'],
            observation='Pad labels on right withignore_index, shift by1, upcast logitsFP32; optional num_items changes reduction frommean tosum divided by count. Other losses not read.'),
        reused_model_source=dict(path='modeling_qwen2_vl.py',ranges=[[1244,1287],[1350,1390],[777,831]],
            evidence=['ac2de2','eb76e4'],observation='Tiedhead/model.visual.merger path; kwargs passed to loss;3axis without packing leaves text_position_idsNone and supplied2D attention mask controls padding.'),
        license=dict(identity=identity(model_dir/'LICENSE'),reading_status='full_text_read',total_lines=202,
            evidence=['eb76e4 visible parts','492e24 repairs145-180 after combined output truncation'],
            observation='Apache2.0, Copyright2024Alibaba Cloud; preserve license/notices and mark changes. Existing acquisition/reading ledgers retain their earlier unread status.'),
        shard_metadata=dict(repository_identity=identity(model_dir.parent/'repository.json'),shards=shards,
            reading_status='machine_selected_metadata_not_tensor_content',weights_downloaded=False),
        reused_distributed_manifest=identity(ROOT/'research/manifests/connector-distributed-docs-v1.json'),
        refreshed_web_sections=[
            dict(url='https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html',
                evidence=['turn691view0','turn692view1'],scope='input assignment/gradient averaging/wrapping invariants/no_sync;not full page'),
            dict(url='https://docs.pytorch.org/docs/2.9/fsdp.html',evidence=['turn692view0'],
                scope='limitations including frozen groups, shared parameters and submodule forward;not full page')],
        context7=dict(library='/huggingface/transformers/v4.57.3',
            adopted='General multimodal apply_chat_template and decoder left-padding excerpts only; Qwen-specific label correctness verified from pinned template and actual inputs, not inferred from an Idefics2 snippet.'),
        unique_datawhale_full_reads_added=0)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(manifest=identity(out),weight_shards=len(shards),helper=identity(path)),ensure_ascii=False))


if __name__=='__main__':main()
