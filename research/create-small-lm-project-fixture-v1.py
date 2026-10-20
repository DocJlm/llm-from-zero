from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'labs/121-small-lm-project/data/author-v1';OUT.mkdir(parents=True,exist_ok=False)
(OUT/'raw').mkdir()
groups=[
('train','tea',[
'清晨，阿宁先把杯子排在窗边，再把温水倒进壶里。桌上的纸条写着 Café。\n她发现同一段记录抄了四遍，于是保留原稿，另外列出副本的位置。',
'泡茶时，水温、叶片和等待时间都可能改变味道。阿宁只改变等待时间，其余条件照旧。她先写下比较办法，再邀请同伴品尝。']),
('train','bridge',[
'小桥旁有两条通向学校的路。近路经过集市，远路经过河堤。小林连续几天记录出门和到达的时间，没有把下雨那天的记录删掉。',
'修桥的人先检查木板，再检查绳索。木板完好不能证明绳索也牢固。他们把每一步看到的现象写在不同栏里，没有只画一个完成标记。']),
('train','garden',[
'花园里有三排幼苗。园丁给每排贴上来源标签，把同一包种子分出的苗放在同一组。比较浇水方案时，她没有把同组的苗当成互不相关。',
'一场大风折断了两株幼苗。园丁保留失败的位置和天气记录，说明哪些测量已经完成，哪些再也无法取得。空白格没有被补成零。']),
('train','library',[
'图书馆收到一箱旧笔记。有些封面不同，里面却是相同的文章。管理员先核正文，再决定哪些是副本，封面名字只用来帮助找到原件。',
'读者借书时留下借出日期，归还时再写归还日期。没有归还记录，不等于书在当天已经回来。管理员先查询旧借阅号，没有新建一次归还。']),
('train','weather',[
'窗外的雨从细线变成水帘。观察者每隔十分钟记一次雨量，记录中的最大值只代表这些时点。两次记录之间是否下得更大，还不能知道。',
'山上的温度和城里的温度来自不同仪器。记录者保留单位、地点和观察时刻。比较之前，他先确认刻度，没有把两个数字直接相减。']),
('train','workshop',[
'木工先画好桌面尺寸，再逐块检查木料。相同长度不代表纹理和含水量相同。他把尺寸误差与表面裂纹分开记录，避免一个合格字样掩盖差别。',
'机器在第十次切割后停下。重新启动前，工人确认已经完成的数量和当前刀具位置。只把开关打开，并不能保证下一次从正确位置继续。']),
('train','market',[
'摊主把当天售出的水果按种类登记。苹果和梨的个数可以各自核对，但不能用一个总数说明两种水果的重量。称重记录使用另一栏。',
'周末客人多，摊主准备了更多零钱。最后一次顺利找零之前，还有一次计算失误。她保留两次记录，既核余额，也核付出的时间。']),
('train','music',[
'排练时，鼓手和笛手有一段同时演奏。把两人的演奏时间相加，会重复计算重叠部分。指挥另记整段开始和结束，回答不同的问题。',
'小乐每天练同一页曲谱。练了十遍不等于学了十页新谱。他记录新的小节和重复练习次数，听录音时也保留没有吹顺的那一次。']),
('validation','map',[
'旅行者在地图上标出渡口与车站。地图的旧版本没有新修的小路。她保留所用版本和实际经过的位置，没有把后来得到的信息写成当时已经知道。',
'两张地图的比例不同，同样长的线段可能代表不同距离。旅行者先读比例尺，再比较路程。发现标记缺失时，她留下疑问，没有猜一个数填进去。']),
('validation','kitchen',[
'厨师试做面包，先记录面粉、水和发酵时间。一次面团没有发起来，她检查温度计和原料批次。失败让下一步检查更具体，却没有证明所有配方都无效。',
'烤箱提示结束后，厨师还要确认面包中心熟透。计时完成与食物达到要求是不同的判断。她把温度读数、外观和切开后的观察分别保存。']),
('test','harbor',[
'港口里，两艘小船先后离岸。岸上的钟记录启程，船上的钟记录途中事件。若两只钟没有对应关系，就不能直接用一个读数减去另一个读数。',
'船长收到一份航线摘要，却仍需要原来的海图和天气记录。摘要指出要复查的位置，并不代替全部依据。新的观察另写日期，不覆盖昨天的记录。']),
('test','museum',[
'博物馆给展品留下编号和来源说明。相同名称可能指不同物件，相同照片也可能来自不同拍摄活动。管理员把物件身份与观察记录分别登记。',
'讲解员发现说明牌上有一个字写错了。她保留旧牌照片，写明修改理由，再换上新牌。更正让内容更准确，但不能让旧版本从历史中消失。'])
]
records=[]
def add(identifier,group,split,text,variant='base'):
    raw=text.encode('utf-8');path='raw/'+identifier+'.txt';(OUT/path).write_bytes(raw)
    records.append({'id':identifier,'source_group':group,'split':split,'path':path,'raw_sha256':hashlib.sha256(raw).hexdigest(),
                    'source_ref':'original-book-fixture:'+group,'license':'CC-BY-NC-SA-4.0','provenance':'author_written_engineering_fixture','variant':variant})
for split,group,texts in groups:
    for i,text in enumerate(texts,1):add(group+str(i),group,split,text)
for i in range(1,4):
    for j,text in enumerate(groups[0][2],1):
        variant=text if i==1 else (text.replace('Café','Cafe\u0301') if i==2 else text.replace('\n','\r\n'))
        add(f'tea{j}-copy{i}','tea','train',variant,'intentional_duplicate_'+str(i))
with (OUT/'records.jsonl').open('x',encoding='utf-8',newline='\n') as f:
    for row in records:f.write(json.dumps(row,ensure_ascii=False)+'\n')
card={'provenance':'author_written_engineering_fixture','unique_texts':24,'raw_records':30,'intentional_training_copies':6,
      'groups':12,'group_splits':{'train':8,'validation':2,'test':2},'purpose':'exercise provenance, normalization, exact duplicates, reversible byte encoding and target accounting',
      'not_evidence_of':['general language competence','deduplication improves held-out scores','independent unseen scientific test data'],
      'note':'The author wrote and inspected every fixture, including test-role documents. Test here names an engineering role; public-data research requires its own frozen protocol.'}
(OUT/'dataset-card.json').write_text(json.dumps(card,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'records':len(records),'unique_texts':24,'training_copies':6,'model_results_created':False}))
