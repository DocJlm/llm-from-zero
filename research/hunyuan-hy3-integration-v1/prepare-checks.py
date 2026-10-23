from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1];old=R/'research/hunyuan-hy3-code-v1'
s=(old/'check-candidates.mjs').read_text(encoding='utf8');(D/'check-candidates.mjs').write_text(s.replace('hunyuan-hy3-code-v1','hunyuan-hy3-integration-v1'),encoding='utf8')
s=(old/'check-preservation.py').read_text(encoding='utf8')
s=s.replace("C=R/'.references/hunyuan-hy3-code-v1'","C=R/'.references/hunyuan-hy3-integration-v1'")
s=s.replace("read(R/'research/hunyuan-hy3-primary-v1/preservation-check.json')['old_cache']+[{'batch':'hunyuan-hy3-primary-v1','files':253}]","read(R/'research/hunyuan-hy3-code-v1/preservation-check.json')['old_cache']+[{'batch':'hunyuan-hy3-code-v1','files':51}]")
s=s.replace('assert total==2197','assert total==2248').replace("'hunyuan-hy3-primary-v1']:","'hunyuan-hy3-primary-v1','hunyuan-hy3-code-v1']:").replace('eleven_previous_candidate_locks','twelve_previous_candidate_locks').replace('new_cache_includes_tokenizer_copies_and_synthetic_precedence_fixture','new_cache_contains_only_acquired_source_files_and_tree')
(D/'check-preservation.py').write_text(s,encoding='utf8')
s=(old/'check-staged.py').read_text(encoding='utf8').replace('hunyuan-hy3-code-v1','hunyuan-hy3-integration-v1').replace('hunyuan-hy3-code-acceptance-v1','hunyuan-hy3-integration-acceptance-v1').replace('hunyuan-hy3-code-files-v1','hunyuan-hy3-integration-files-v1')
(D/'check-staged.py').write_text(s,encoding='utf8')
print('Prepared candidate, preservation and staging checks')
