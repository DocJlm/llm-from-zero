from pathlib import Path
from html.parser import HTMLParser
import hashlib, json

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
S = R/'.references/mistral-intake-v1'

def rec(p):
    b = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

def save(p, x):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(x, f, ensure_ascii=False, indent=2)
        f.write('\n')

notes = {
 'mistral7b-v1': [
  '摘要定位7B v0.1、GQA与SWA；arXiv日期2023-10-10晚于9-27发布博客。“任意长度”不能替代训练上下文或长程任务实测。',
  '图1窗口含当前共W个位置，正文[i-W,i]字面为W+1；表1训练context8192、window4096、32层。131K是跨层传播范围，不是直接KV长度；图2正文说W3而下一页图为W4。',
  '图2循环槽位不等于时间顺序；图3第三块4×12掩码每行4个可见位置，须合并旧cache与当前块的因果可见性。评测GSM8K用maj@8、MATH用maj@4。',
  '表2 NQ为28.8对29.0，故不能照抄全部指标领先；表3聊天评估与预训练评估分开。5020/4143为当时两方偏好次数，未披露平局/用户独立性，不作总体置信保证。',
  '图5等效模型规模是按特定曲线插值，不能当普适显存或速度倍数。175个unsafe样本全拒绝不是普遍安全证明；表4±为10次MT-Bench标准差，非置信区间。',
  '表5系统提示Linux进程案例是过度拒绝展示，不执行其中命令。自反分类把acceptable作正类，precision99.4/recall95.6不等于恶意内容召回率；完整数据与训练配方未披露。',
  '原图6偏好界面、两段回答已看，是选出的量子物理书案例；不独立核书目事实，不把一个展示当总体质量证据。',
  '参考1–16元数据已读：GQA、稀疏注意力、FlashAttention等是来源链；引用条目本身不领取全文信用。',
  '参考17–29元数据已读，包含PagedAttention/xFormers/Llama/CodeLlama等；本批没有运行或通读这些框架。'
 ],
 'mixtral-v1': [
  '摘要与引言把稀疏总参数47B、每token激活13B区分；专家为每层FFN，不是八个完整聊天模型。性能历史范围限定2023/2024发布时期。',
  '图1与表1确认8专家选2、32层、8KV头；正文明确32K fully dense context，与7B滑窗不同。TopK先将未选logit置负无穷再softmax，选中权重归一。',
  '所有FFN替换SwiGLU专家；EP的路由与返回通信及负载均衡不能省略。不同评测的shot、majority vote和代码协议分别记录，图2概括并非每个表格列都领先。',
  '表2 Mixtral在HellaSwag/WinoGrande/TriviaQA低于70B；同名Mistral7B行与旧报告多处不一致，不能跨表拼提升。47B tokens是正文单位误写；激活参数账不包含全部驻留与路由成本。',
  '表3相同任务也改用10/25/5-shot、GSM8K5-shot和Instruct MT-Bench，不能同表2混用；多语表4限定四种语言。passkey100%限该合成试验，不等价任意长文推理。',
  '图5形式是表格，正文误指Table5；BOLD只有两类std降低、三类升高，宗教均值降低而种族相同。图6是2023-12-22快照，Elo1121不代表当前排名或显著优势。',
  '图7域分配未见明显语义专长，DM数学略异；either-choice纵轴1/8更像按路由次数归一，不能误作单token包含某专家的概率2/8。未读取原统计实现，保留分母待核。',
  '表5一选重复随机基线1/8，两集合至少相交基线13/28；不等于两专家集合完全相同1/28。图8按色块观察语法与邻接，不把嵌入的示例代码记为源码通读或执行。',
  '致谢和参考1–15元数据已读；Megablocks/稀疏专家综述/卸载工作仅是后续机制来源，不重复扩张成本批全文。',
  '参考16–33含Mistral7B、GShard、DPO和MT-Bench，已读元数据；与本项目既有原文的重复需按各原台账处理。',
  '参考34–35读完；expert-choice属于引用路线，不意味着当前Mixtral采用该路由。',
  '附录图9分开第一/第二/either选择；第一与第二的差异会被合并平均掩盖。仅按原图作定性观察，没有从柱高虚构原始数值。',
  '附录图10逐层邻接重复曲线；DM数学在个别层的either重复低于均匀基线，不能写所有层都更高。未数字化整条曲线。'
 ]}
viewed = {'mistral7b-v1': [2,3,4,5,6,7], 'mixtral-v1': [2,3,4,5,6,7,8,12,13]}
ids = {'mistral7b-v1': '2310.06825v1', 'mixtral-v1': '2401.04088v1'}
ledger = []
for name, observations in notes.items():
    for page, observation in enumerate(observations, 1):
        ledger.append({'source': name, 'version': ids[name], 'read_date': '2026-10-27',
            'state': 'page_text_read', 'page': page, 'file': rec(S/name/f'p{page:02d}.txt'),
            'original_page_viewed': page in viewed[name], 'observation': observation})
for name, scope, note in [
 ('mistral7b-blog', 'all_96_extracted_visible_lines', '发布日2023-09-27；博客cache节省一半对应8192，报告8倍对应32768，条件不同可并存。博客无moderation机制与稍晚报告系统提示实验范围不同。图像未另下载查看，原报告图表不冒充网页图片的逐一比对。'),
 ('mixtral-blog', 'all_51_extracted_visible_lines', '2023-12-11；46.7B/12.9B比报告47/13更精细。相同速度成本及6倍推理是发布方说法，缺硬件/批量条件不作实测结论。历史mistral-small别名不能映射当前Small4。网页嵌入图像未另看。'),
 ('research', 'all_172_extracted_visible_lines_index_only', '研究目录显示语言/推理/视觉/音频/代码、物理与机器人分支；目录浏览不是19篇全文，物理机器人只登记相关性。'),
 ('news', 'all_231_extracted_visible_lines_index_only', '92个条目标题可作为演进线索；未点开正文的新闻不标已读文章，产品/融资/部署新闻不自动进入课程。'),
 ('models', 'all_545_extracted_visible_lines_index_only', '同页有Mistral自研和Z.ai第三方托管，必须分开；API退役不等于开放权重消失。26.10 Large4及各许可证标签只作当前目录快照，正式采用前读各自卡片/原许可。')]:
    ledger.append({'source': name, 'read_date': '2026-10-27', 'state': 'visible_text_read', 'scope': scope,
                   'file': rec(S/(name+'-visible.txt')), 'observation': note, 'embedded_images_viewed': False})
with (R/'research/reading/mistral-intake-v1.jsonl').open('x', encoding='utf8', newline='\n') as f:
    for row in ledger: f.write(json.dumps(row, ensure_ascii=False)+'\n')
originals = []
for name, pages in viewed.items():
    for page in pages:
        suffix = str(page) if name == 'mistral7b-v1' else f'{page:02d}'
        originals.append({'source': name, 'page': page, **rec(S/name/f'original-{suffix}.png')})
save(D/'visual-reading.json', {'actually_viewed_pages': originals, 'count': len(originals),
    'numbered_figures_covered': 16, 'numbered_tables_covered': 10,
    'note': 'Mixtral Figure5 is a table-like figure and is counted only among figures. All other PDF pages were read as text; not all rendered pages were viewed.'})

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.href = None; self.parts = []; self.rows = []
    def handle_starttag(self, tag, attrs):
        if tag == 'a': self.href = dict(attrs).get('href'); self.parts = []
    def handle_data(self, data):
        if self.href: self.parts.append(data)
    def handle_endtag(self, tag):
        if tag == 'a' and self.href:
            self.rows.append({'href': self.href, 'text': ' '.join(' '.join(self.parts).split())}); self.href = None
for name in ['research','news','models']:
    parser = Links(); parser.feed((S/(name+'.html')).read_text('utf8'))
    save(S/(name+'-link-labels.json'), parser.rows)
    if name == 'research': print(json.dumps([x for x in parser.rows if 'arxiv.org' in x['href']], ensure_ascii=False))
print(json.dumps({'journal_records': len(ledger), 'full_reports': 2, 'text_pages': 22, 'original_pages': len(originals),
                  'blog_visible_lines': 147, 'index_visible_lines': 948, 'Datawhale_credit': 0}))
