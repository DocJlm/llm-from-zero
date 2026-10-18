"""Freeze sections7-8 and learner entry evidence, without promoting model runtime gates."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def ident(path):
    b=(ROOT/path).read_bytes()
    return {'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def read(path):return json.loads((ROOT/path).read_text('utf8'))


def new_json(path,data):
    with (ROOT/path).open('x',encoding='utf8',newline='\n') as f:
        f.write(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def prepend(path,text):
    p=ROOT/path;b=p.read_bytes();cut=b.index(b'\n')+1
    p.write_bytes(b[:cut]+('\n'+text+'\n').encode()+b[cut:])


def main():
    parent='18ea0165078e98c29b31b4645165ecbeaa21e50f'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==parent
    prior_path='research/flow-d-design-acceptance-v1.json';prior=read(prior_path)
    receipt='research/flow-section8-acceptance-v1.json'
    note='research/reading/multimodal-flow-section8-v1.md'
    ledger='research/reading/multimodal-flow-section8-v1-ledger.json'
    author='research/reading/multimodal-flow-section8-author-review-v1.json'
    for p in (receipt,note,ledger,author):assert not (ROOT/p).exists(),p
    candidate='research/reading/multimodal-flow-course-candidate.md'
    static=read('research/flow-candidate-static-v4-reviewed.json')
    assert static['candidate']==ident(candidate)
    assert static['completed_sections']==8 and static['subsections']==131 and static['math']==630
    interface=read('labs/111-flow-matching/results/reader-interface-v1/report.json')
    assert len(interface['checks'])==13 and all(c['passed'] for c in interface['checks'])
    assert interface['historical_reports_before']==interface['historical_reports_after']
    for row in interface['historical_reports_after']:assert ident(row['path'])==row
    marker='下方保留历史迁移记录。'.encode()
    history=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
    assert {'bytes':len(history),'sha256':hashlib.sha256(history).hexdigest()}==prior['handoff_history']
    assert len(history)==12558 and hashlib.sha256(history).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
    original_log=subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT)
    assert (ROOT/'research/implementation-log.md').read_bytes()==original_log
    mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
             'research/reading/multimodal-flow-intake-v1.md','labs/111-flow-matching/README.md',candidate}
    preserved={r['path']:r for r in prior['prior_bound_files_preserved']+prior['files']+[ident(prior_path)] if r['path'] not in mutable}
    for name,row in preserved.items():assert ident(name)==row,name
    guide_files=['labs/111-flow-matching/A_GUIDE_V1.md','labs/111-flow-matching/README.md']
    links=[]
    for p in guide_files:
        for target in re.findall(r'\]\(([^)]+)\)',(ROOT/p).read_text('utf8')):
            if target.startswith(('https:','http:','#')):continue
            resolved=(ROOT/p).parent/target.split('#')[0];assert resolved.exists(),(p,target)
            links.append({'from':p,'target':target})
    page_specs=[
        ('FM2210.02747v2','.references/multimodal-flow/primary-v1/paper',[7,8,9,20,21],[8,9,20,21],
         'CIFAR table1 rows, DOPRI5 tolerance, training exposures, dequantization K, 1000NFE same-field reference',
         ['d3dbf1','619d53','view_image page8/20/21 before compaction','view_image page9 after4475e1']),
        ('RF2209.03003v1','.references/multimodal-flow/rf-guide-v1/rectified-flow-v1',[23,24,25,37],[24,37],
         'table1(a) parentheses are distilled students; lower one-step FID can coexist with worse fine RK45; 4M pairs, 300k finetuning, LPIPS k1',
         ['8f367f','dd12cb','view_image page24 before compaction','view_image page37 after4475e1']),
        ('SD3PMLR2024','.references/multimodal-flow/sd3-solvers-v1/sd3-pmlr2024',[6,7],[6,7],
         'mean nondominated ranks vs metric scores, CLIP/FID tradeoff, reconstruction FID, caption aggregate vs subgroup scores',
         ['bb70f0','dd12cb page5 last40 lines only','view_image page6/7 before compaction'])]
    sources=[]
    for name,folder,text_pages,image_pages,observation,refs in page_specs:
        sources.append({'source':name,'status':'targeted_reread_of_previously_full_read_paper',
                        'full_page_text_reread':text_pages,'page_images_revisited':image_pages,
                        'partial_text_reread':{'5':'last40 lines'} if name=='SD3PMLR2024' else {},
                        'observation':observation,'tool_refs':refs,
                        'artifacts':[ident(f'{folder}/page-{n:02d}.txt') for n in text_pages]+[ident(f'{folder}/page-{n:02d}.png') for n in image_pages]})
    note_text='''# 1615第7—8节：研究证据与读者实验入口

本轮把候选从六节96小节补到八节131小节。前六节正文83131字节严格保留；新增第7节16小节与第8节19小节。六题、交互、全章复读、正式VitePress接入与页面验收仍待。来源采用固定版本，原论文已有全文阅读，本次只是指定表格与协议复读，不新增全文/新页/Datawhale通读信用。

## 采用的表格与解释

FM v2复读第7、8、9、20、21页文字和8、9、20、21页图。CIFAR表1采用DDPM 3.12/7.48/274、FM-diff 3.10/8.06/183、FM-OT 2.99/6.35/142（NLL/FID/平均NFE）；142对183约少22.4%调用，不推出同幅耗时改善。IN128训练预算用500000×1536与4360000×256，分别约7.68亿与11.16亿次呈现，不用取整batch误报精确百分比，也不称相同计算。第21页CIFAR多次去量化K1/20/50对应FM-OT 3.11/3.01/2.99；核心是log(mean density)，不是mean(log density)。第9页图7的256噪声、1000 NFE参考是同场数值参照，不能当真实图片。

观察到未采用的ImageNet32条目差异：表1的SM3.56、FMdiff3.54与表4最大K的3.57、3.56并非完全一致，原因未确认，不自行修表或编解释；正文此处选用一致的CIFAR行。第9页超分表2仅作为复读观察，未加入正文的新结果表。

RF v1复读第23—25、37页文字和24、37页图；第38页只看开头17行且未采用到正文。第24页逐行保留未蒸馏/蒸馏：RK45 FID2.58/3.36/3.96，NFE127/110/104；一步未蒸馏378/12.21/8.15，蒸馏6.18/4.85/5.21，对应Recall.45/.50/.51。二阶段4.85用表格Recall.50，不拼上三阶段或摘要的.51。表注把NFE与步数相同的泛称不能用于RK45。附录4M教师配对、300k更新与k1的LPIPS是前置成本；本书B普通L2小模型设计不称LPIPS图像复现。

SD3用PMLR2024正式版本，复读第6—7页文字/图及第5页末40行。表1 lognorm(0,1)全/5步/50步名次1.54/1.25/1.50，lognorm(.5,.6)为2.71/8.50/1.00；名次不是FID。表2采用ImageNet训练25步的uniform .247/49.70、lognorm(.5,.6) .256/80.41、lognorm(0,1) .250/45.78；CLIP-FID与FM CIFAR不可跨协议排行。表3的2.41/1.56/1.06是4/8/16通道重建FID；表4总体43.27→49.78与颜色71.54→68.09、单物体95→93.75并存。作者复读后去掉可能把重建分数暗示成生成质量严格上限的措辞。

## 新读者入口与实际检查

`a_playground.py`是原创标准库计算器，pair给定端点，gaussian使用准确独立高斯边缘场，budget按各方法相同NFE计实际调用。RK4使用3/8规则。人为bias只加到第一坐标，准确偏移为b*sqrt(2)*asinh(1)，不是训练模型偏差。默认16 NFE的Euler/中点/RK4终点误差约.109313/.000383421/.0000893942；64 NFE、bias.2时同场误差约2.68644e-7，场偏差.249290096。无网络请求、Torch或优化器，默认stdout，指定文件用独占创建拒绝覆盖。

`a_read_evidence.py`按新索引核12份旧报告的SHA/字节，显示110历史记录（109通过/1失败），不导入原生产脚本。d16680的新13项端到端检查通过，包括默认数学值、无效参数、实际NFE、最大预算轨迹抽稀、保存防覆盖、历史失败/FP32补核分离，以及不带上游缓存的临时副本读取和修改副本后的身份拒绝。12份原报告前后身份完全相同。没有重跑旧110项，不把杂合记录数称模型运行次数。

第8节的B/C/D叙述复用已经冻结的规格和实际小例子：完整64点指派先于rank分片；P内部区间用p_.02起始；教师128/256步收敛门槛不证明教师质量；32槽TV例子明确为假设算术；W/B梯度分母、AMP成功步时钟、原s_in dtype、整批自适应控制器和数组载荷边界各自解释。B/C/D模型、生成、质量及设备作业均继续not_started/null/runtimefalse。

## 审校范围

74f0d6/1cb076全文读回第7节，21e4d2/42e190全文读回第8节；4475e1全文读回A指南与静态脚本。6aa02a读回三处修订：重建FID措辞、asinh的log表达、指南中的可复制中点命令。f7ae01首轮静态629公式通过，修订后18fed2为630公式/80显示/8表/15来源、8节131小节，无警告；两份报告都保留。582e52核指南/README的49个相对链接，无缺失。此为作者审校，不称独立代理审阅；本批未执行前端构建或浏览器验收。

13b761核仓库PRIVATE，继续有意义批次commit/push。完整书首版尚未验收，不公开仓库或Pages。下一步为六份完整解答与六项机制交互，再作者全章复读和正式1615接入；Guide仍只读23/83页，剩余60页及Multisample正文、Datawhale/家族/后续单元队列保持。
'''
    with (ROOT/note).open('x',encoding='utf8',newline='\n') as f:f.write(note_text)
    new_json(ledger,{'created_at':datetime.now(timezone.utc).isoformat(),'baseline':parent,'sources':sources,
                     'new_paper_pages':0,'new_full_papers':0,'new_Datawhale_credit':False,
                     'reused_C_D_sources':[ident('research/reading/multimodal-flow-c-sources-v1-ledger.json'),ident('research/reading/multimodal-flow-d-resources-v1-ledger.json')],
                     'RF_page38_scope':'first17 text lines only; not adopted; not full-page reread',
                     'discrepancies_retained':['FM IN32 table1 vs table4 values not reconciled','RF abstract recall .51 vs adopted table row .50','RK45 NFE is not accepted-step count'],
                     'note':ident(note)})
    new_json(author,{'review_type':'author full review of new sections7-8 and learner guide; not independent or whole chapter',
                     'candidate':ident(candidate),'guide':ident(guide_files[0]),
                     'full_readback_tools':['74f0d6','1cb076','21e4d2','42e190','4475e1'],'revision_readback':'6aa02a',
                     'revisions':['avoid reconstruction FID as strict generation quality upper bound','define asinh(1) by log(1+sqrt2)','copyable midpoint command'],
                     'before_revision':read('research/flow-candidate-static-v4.json')['candidate'],
                     'final_static':ident('research/flow-candidate-static-v4-reviewed.json'),'new_interface_check':ident('labs/111-flow-matching/results/reader-interface-v1/report.json'),
                     'relative_links':links,'new_independent_agent':False,'old_completed_checks_rerun':False,
                     'pending':['six complete answers','six mechanisms widgets','whole chapter author review','formal integration/build/browser']})
    progress='> 2026-10-18 1615第7—8节与A入口：候选8节131小节124512B/SHA69a7258ff2fc1ce4a49773aaf18bc08ea08351847205a45eaa3e6a95f764ab2d；前六节83131正文bytes原样。A标准库操作指南/计算器/只读索引完成，新13项检查通过；原110记录只读未重跑。18fed2严格630公式/80显示/8表/15来源通过，作者复读新35小节与指南，非独立审阅。接收flow-section8-acceptance-v1.json；下一步六完整答案/交互/全章复读/正式1615。B/C/D均设计态，239+7不变，Goal active，继续私有push。\n>\n'
    for p in ('research/curriculum-multimodal.md','research/reading/multimodal-flow-intake-v1.md'):prepend(p,progress)
    handoff=f'''> **最新续作定位（2026-10-18，1615八节与A读者入口）**：Goal active。父{parent}，4f80f3确认上轮四个新入口文件已成功落盘；上一轮与本轮均progress。接收research/flow-section8-acceptance-v1.json。13b761核PRIVATE；完整首版未完成，继续私有备份。
>
> **下一步直接六份完整解答和六项机制交互**：读research/reading/multimodal-flow-course-candidate.md、multimodal-flow-section8-v1.md、labs/111-flow-matching/A_GUIDE_V1.md；练习合同在multimodal-flow-intake-v1.md。围绕时间/条件平均/参数化/准确高斯与等NFE/配对蒸馏/分母与资源完成解答、交互，再全章作者复读、正式1615接入/静态/构建/整页浏览器。不要重做已过A入口或旧Lab检查，不默认启动完整训练、权重/图集下载、模型生成或云GPU。
>
> **候选八节**124512B/SHA69a7258ff2fc1ce4a49773aaf18bc08ea08351847205a45eaa3e6a95f764ab2d；131小节，18fed2严格630公式/80显示/8表/15来源，无警告。前六节83131正文bytes与父严格一致；维护头和来源扩充，第7—8节35小节追加。f7ae01首轮629公式报告保留，作者复读后收紧重建FID上限措辞、补asinh定义。74f0d6/1cb076、21e4d2/42e190全文读新两节，4475e1读A指南，6aa02a读修订，非全章/独立审阅。
>
> **A入口**a_playground.py只标准库，pair/gaussian/budget，无模型；NFE各方法16共48，RK4为3/8。bias只第一坐标，准确场偏差b*sqrt2*asinh1；默认bias.2误差.249290096。a_read_evidence.py只核12旧报告/110历史记录109通过1失败，缓存不必取得，不导入原脚本。d16680新13项通过，包括独占输出、无缓存副本与篡改拒绝；原报告身份不变，历史110项未重跑。A_GUIDE 9668B，README读者入口补齐，582e52核49链接。结果在results/reader-interface-v1，不覆盖旧报告。
>
> **论文复读**固定FMv2、RFv1、SD3PMLR表格与附录，见新ledger的文字/页图范围；没有新增论文页/整库/Datawhale信用。FM IN32表1/4差异未解释，正文取CIFAR一致行；RF4.85对应表格Recall.50，不混.51；SD3名次与FID、重建与生成分开。Guide仍23/83页，60页未读；Multisample仍仅摘要。B/C/D设计及旧失败全保留，所有模型/设备runtimefalse。
>
> **正式页仍不存在**，239内容+7导航不变，本批无build/browser/新代理。HANDOFF历史后缀12558B固定，implementation-log仅追加。当前无活会话待poll；完整17方向/家族/原文/Datawhale与最终首版公开范围不缩减。
>
'''
    prepend('HANDOFF.md',handoff)
    p=ROOT/'HANDOFF.md';before,hist=p.read_bytes().split(marker,1)
    before=before.replace('最新续作定位（2026-10-18，Lab111 D完整设计）'.encode(),'此前续作定位（2026-10-18，Lab111 D完整设计）'.encode(),1)
    p.write_bytes(before+marker+hist);assert hist==history
    entry=f'''

## 2026-10-18：1615研究证据、完整实验讲解与A读者入口

父{parent}，4f80f3确认已有四个新入口/索引成功保存；上一轮与本轮均progress。FM/RF/SD3固定表格和协议实际复读，具体文字/页图与疑点见multimodal-flow-section8-v1及ledger，不增加既有全读信用。第7节16、第8节19小节新写，候选共8节131小节124512B。前六节83131正文bytes保留。

新增标准库a_playground与只读a_read_evidence及A_GUIDE。d16680新13项端到端检查通过，确认四坐标/解析场/等NFE/人为bias、防覆盖与参数边界；无缓存临时副本可读旧报告，修改副本后拒绝，12原报告前后SHA不变。110旧记录109通过1失败只读，不称重跑或模型实验。没有Torch模型/optimizer/权重下载/GPU/云费用。

74f0d6/1cb076与21e4d2/42e190全文作者复读新增35小节，4475e1全文读指南，6aa02a读修订。修订重建FID上限措辞、补asinh定义、使中点命令可直接复制。f7ae01初次629公式报告保持，18fed2最终630/80显示/8表/15来源严格通过。582e52核49相对链接。无独立代理，不称全章复读；没有本批站点build/browser。239+7、正式页缺席、B/C/D设计态和原失败保持。

接收flow-section8-acceptance-v1.json，13b761核PRIVATE，继续commit/push。下一步六完整答案与六机制交互、全章审校、正式1615接入与整页验收；Guide剩余60页、Multisample正文与相关Datawhale/家族/后续多模态/第17编及全书公开范围不缩减。Goal active，未公开首版。HANDOFF历史12558B不动，旧成果身份逐一核对。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(entry.encode())
    assert (ROOT/'research/implementation-log.md').read_bytes().startswith(original_log)
    changed=subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).split(b'\0')
    new=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).split(b'\0')
    files=sorted({b.decode('utf8') for b in changed+new if b})
    allowed_prefixes=('labs/111-flow-matching/','research/reading/multimodal-flow-section8',
                      'research/record-flow-section8','research/check-flow-','research/create-flow-a-',
                      'research/flow-candidate-static-v4')
    assert all(p in mutable or p.startswith(allowed_prefixes) for p in files)
    assert not any(p.startswith(('.references/','node_modules/')) for p in files)
    assert not (ROOT/'docs/zh-cn/course/16-multimodal/flow-matching.md').exists()
    new_json(receipt,{'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'goal_status':'active',
                     'previous_goal_turn_classification':'progress','current_goal_turn_classification':'progress',
                     'scope':'candidate sections7-8 and standard-library learner entry; no formal integration or model runtime',
                     'candidate':ident(candidate),'static':ident('research/flow-candidate-static-v4-reviewed.json'),
                     'sections16_preserved':True,'sections16_bytes':83131,'completed_sections':8,'subsections':131,
                     'reader_guide':ident(guide_files[0]),'interface_report':ident('labs/111-flow-matching/results/reader-interface-v1/report.json'),
                     'new_interface_checks':13,'old_saved_records_read':110,'old_saved_passed':109,'old_saved_failed':1,
                     'old_completed_checks_rerun':False,'reading_ledger':ident(ledger),'author_review':ident(author),
                     'model_weight_downloads':0,'learned_model_runs':0,'optimizer_updates':0,'GPU_used':False,
                     'formal1615':False,'site_content_pages':239,'site_navigation_pages':7,'site_build_or_browser_rerun':False,
                     'new_independent_review':False,'new_paper_pages':0,'new_Datawhale_credit':False,
                     'private_repo_check_tool':'13b761','public_release':False,
                     'pending':['six complete answers','six mechanism widgets','whole chapter author review','formal integration/build/browser','remaining full-book goal'],
                     'handoff_history':prior['handoff_history'],'prior_bound_files_preserved':list(preserved.values()),
                     'files':[ident(p) for p in files],'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}})
    print(json.dumps({'receipt':receipt,'files_with_receipt':len(files)+1,'prior_preserved':len(preserved),
                      'candidate':ident(candidate),'relative_links':len(links),'runtime_satisfied':False},ensure_ascii=False))


if __name__=='__main__':main()
