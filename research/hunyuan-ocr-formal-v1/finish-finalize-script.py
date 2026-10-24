from pathlib import Path
p=Path(__file__).resolve().parent/'finalize.py';s=p.read_text(encoding='utf8')
assert "'builds':2" in s
s=s.replace("'builds':2","'builds':3").replace('369测试/两构建','369测试/三构建')
s=s.replace('PNG_retained_final','PNG_retained_browser_series')
s=s.replace("'PNG_viewed_final':view['final_viewed']","'PNG_viewed_browser_series':view['viewed_browser_series'],'PNG_viewed_build_v3':view['viewed_build_v3']")
marker="put(R/'research/hunyuan-ocr-formal-acceptance-v1.json',accept)"
assert s.count(marker)==1
s=s.replace(marker,"accept.update(expanded_mask_layouts=16,mask_cells_checked=800,dynamic_mobile_edge_states=3,browser_test_builds={'build-v2':'288/36/96 numeric DOM, default layouts, reading, search, early visual inspection; expanded mask layout failed visual review','build-v3':'CSS-only fix; expanded mask bounds/values, dynamic edge visual, interlinks/copy/download/mobile navigation'})\n"+marker)
assert 'final_viewed' not in s and 'PNG_retained_final' not in s
p.write_text(s,encoding='utf8',newline='\n')
