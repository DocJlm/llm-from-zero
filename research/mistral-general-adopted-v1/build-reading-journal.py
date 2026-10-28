from pathlib import Path
from collections import Counter
import hashlib,json
from PIL import Image
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
def rec(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
notes=json.loads((D/'read-notes.json').read_text('utf8'))
scope_rows=json.loads((D/'protocol-scopes.json').read_text('utf8'))
scopes={x['path']:x for x in scope_rows}
full=notes['full_files'];mapped=notes['mapped_files_changes_actually_read'];maps={}
for p in (D/'shared-maps').glob('*.json'):
 m=json.loads(p.read_text('utf8'));maps[Path(m['target']).relative_to(S.relative_to(R)).as_posix()]=m
prior=R/notes['prior_exact_aliases']['hf/Mistral-Large-3-675B-Instruct-2512/processor_config.json']['canonical']
assert prior.read_bytes()==(S/'hf/Mistral-Large-3-675B-Instruct-2512/processor_config.json').read_bytes()
canonical={rec(S/k)['sha256']:k for k in full}
for k in mapped:canonical[rec(S/k)['sha256']]=k
prior_digest=rec(prior)['sha256']
figures=json.loads((D/'figure-observations.json').read_text('utf8'))['figures'];fig_map={f"card-figures/{x['model']}/{x['file']}":x for x in figures}
collections={Path(x['path']).name:x for x in json.loads((D/'collections-acquired.json').read_text('utf8'))}
embedded=json.loads((D/'embedded-template-map.json').read_text('utf8'))
embedded_notes={
 'embedded-template-3c4ad5fa60dd8c7c.jinja':'完整解码模板已读；一行用户/系统/助手序列化，拒tool；有前导空格，不能套V7 Tekken字节。',
 'embedded-template-3934d199bfe5b6fa.jinja':'完整解码模板已读；strftime_now会填日期，与现代模板字面占位符不同；只支持三角色。',
 'embedded-template-e16746b40344d6c5.jinja':'完整解码模板已读；工具ID仅长度检查，system只在最后user时拼入；工具结果直接string，不能当JSON验证器。'}
rows=[]
for p in sorted(S.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(S).as_posix();row={**rec(p),'date':'2026-10-29'}
 if rel in full:
  row.update(state='full_text_read',lines=len(p.read_text('utf8').splitlines()),observation=full[rel])
 elif rel in mapped:
  m=maps[rel];assert m['full_reconstruction_equal']
  row.update(state='shared_blocks_mapped_changes_read',lines=m['target_lines'],shared_lines=m['shared_lines'],changed_lines=m['changed_lines'],canonical=m['canonical'],observation=mapped[rel])
 elif rel in scopes:
  sc=scopes[rel];row.update(state='selected_JSON_fields_read',scope={k:sc[k] for k in ['selected_top_level_fields','selected_token_entries','catalog_container_sizes','decoded_chat_template']},observation='逐项检查BOS/EOS/PAD、backend、长度哨兵和选定特殊标记；没有全token目录通读信用。TokenizersBackend没有ID映射时不按列表位置猜ID。')
 elif row['sha256']==prior_digest:
  row.update(state='prior_exact_alias',canonical=prior.relative_to(R).as_posix(),observation='42行已读旧processor字节完全相同；沿用旧范围，重复信用0。')
 elif row['sha256'] in canonical:
  row.update(state='exact_alias',canonical=(S/canonical[row['sha256']]).relative_to(R).as_posix(),observation='逐字节SHA映射到已读同版文件；继承原范围，不重复计新通读。')
 elif rel in fig_map:
  x=fig_map[rel];row.update(state='original_figure_viewed',observation=x['observation'])
 elif p.name in collections:
  x=collections[p.name];row.update(state='collection_fields_read',scope=x['reading_scope'],model_links=x['model_links'],observation='集合型号链接与精度标签实际核查；Large4为空集合。未把HTML源和未展开内容记全文。')
 elif p.name=='metadata.json':
  m=json.loads(p.read_text('utf8'));row.update(state='metadata_fields_used',revision=m['sha'],scope=['id','sha','gated','siblings filenames'],observation='用于固定版本、门禁状态和文件清单，不算模型正文通读。')
 elif p.name in embedded:
  sources=embedded[p.name];assert p.read_text('utf8')==json.loads((S/sources[0]).read_text('utf8'))['chat_template']
  row.update(state='decoded_template_full_read',source_JSON_paths=sources,lines=len(p.read_text('utf8').splitlines()),observation=embedded_notes[p.name])
 elif p.name=='medium-config-fix.txt':row.update(state='visible_text_full_read',lines=len(p.read_text('utf8').splitlines()),observation='提交页可见文本完整读，只有config一行mscale_all_dim 1→0；作者称修复长上下文，有限CPU只复现幅度改变，不验证质量提升。')
 elif p.name=='medium-config-fix.html':row.update(state='raw_source_of_read_visible_text',observation='可见文本及diff已读，HTML/脚本不记全读。')
 elif p.name.startswith('context7-'):row.update(state='discovery_only',observation='文档检索用于定位官方实现，含不相关返回，不计采用源码通读。')
 else:row.update(state='acquired_unread',observation='已获取并固定身份，但本阶段尚未实际核读；保留为后续采用验证，不给阅读信用。')
 row['id']=f'MGA-{len(rows)+1:03d}';rows.append(row)
# Exact image-byte/pixel aliases are detected separately from actual inspection.
old_images=[]
for folder in ['mistral-general-primary-v1','mistral-successors-primary-v1']:
 for p in (R/'.references'/folder).rglob('*'):
  if p.is_file() and p.suffix.lower() in ['.png','.jpg','.jpeg','.webp']:
   im=Image.open(p).convert('RGB');old_images.append((rec(p),im.size,hashlib.sha256(im.tobytes()).hexdigest()))
image_aliases=[]
for x in figures:
 p=S/'card-figures'/x['model']/x['file'];a=rec(p);im=Image.open(p).convert('RGB');pix=hashlib.sha256(im.tobytes()).hexdigest()
 aliases=[{'path':b['path'],'same_bytes':a['sha256']==b['sha256']} for b,size,h in old_images if size==im.size and pix==h]
 image_aliases.append({**a,'size':im.size,'RGB_pixel_sha256':pix,'prior_exact_pixel_aliases':aliases,'actually_viewed_current_phase':True})
save(D/'figure-aliases.json',image_aliases)
out=R/'research/reading'/f'{D.name}-phase1.jsonl'
out.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),'utf8')
counts=Counter(x['state'] for x in rows)
stats=dict(states=dict(counts),physical_sources=len(rows),full_text_files=counts['full_text_read'],full_text_lines=sum(x.get('lines',0) for x in rows if x['state']=='full_text_read'),mapped_files=counts['shared_blocks_mapped_changes_read'],mapped_target_lines=sum(x.get('lines',0) for x in rows if x['state']=='shared_blocks_mapped_changes_read'),mapped_changed_lines=sum(x.get('changed_lines',0) for x in rows),full_code_files=sum(x['state']=='full_text_read' and x['path'].endswith('.py') for x in rows),full_code_lines=sum(x.get('lines',0) for x in rows if x['state']=='full_text_read' and x['path'].endswith('.py')),actual_card_images=12,prior_identical_pixel_images=sum(bool(x['prior_exact_pixel_aliases']) for x in image_aliases),new_papers=0,Datawhale_full_read_credit=0,model_cards_covered=18,full_token_catalog_credit=0)
save(D/'reading-counts-phase1.json',stats)
save(R/'research/manifests'/f'{D.name}-phase1.json',{'namespace':D.name,'stage':'HF_cards_configuration_and_bounded_CPU; vLLM_chain_pending','sources':[{k:x[k] for k in ['path','bytes','sha256','state']} for x in rows], 'reading_journal':rec(out),'counts':stats,'source_snapshots_committed':False})
print(json.dumps(stats,ensure_ascii=False));print(json.dumps({'unread':[x['path'] for x in rows if x['state']=='acquired_unread']},ensure_ascii=False))
