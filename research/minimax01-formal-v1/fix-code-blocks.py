from pathlib import Path
import re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
for name in ['docs/zh-cn/labs/lightning-state.md','research/minimax01-formal-v1/publish-pages.py']:
 p=R/name;backup=D/'before-code-fix'/name;backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
 if name.endswith('lightning-state.md'):
  s=p.read_text(encoding='utf8');s,n=re.subn(r'^    (python .+)$',lambda m:'```bash\n'+m[1]+'\n```',s,flags=re.M);assert n==4
 else:
  s=p.read_text(encoding='utf8');needle=" s=re.sub(r'\\]\\(([^)]+)\\)',link,s)";assert needle in s
  s=s.replace(needle,needle+"\n s=re.sub(r'^    (python .+)$',lambda m:'```bash\\n'+m[1]+'\\n```',s,flags=re.M)")
 p.write_text(s,encoding='utf8')
with (D/'verification-history.md').open('a',encoding='utf8') as f:f.write('\n- v2末次截图发现Lab长命令越过正文。重开浏览器核390宽：pre client342/scroll1925、overflow visible；页面的全局横向隐藏使scrollWidth检查未暴露该问题。四条缩进命令改为站点bash代码框，命令文字保持相同；v3检查各代码框局部滚动与复制、下载/搜索。v1/v2不能作该命令排版的最终接受证据。\n')
print('converted four command blocks; raw before versions preserved')
