"""Original educational fixtures. Candidates are authored, not model outputs."""
RECORDS = [
    dict(id='note-a1',lesson='A',revision=1,text='先看例子，再记定义。'),
    dict(id='note-b2',lesson='B',revision=2,text='把矩阵乘法的内侧维度对齐。'),
    dict(id='note-c1',lesson='C',revision=1,text='用固定开发集比较两次训练。'),
    dict(id='note-d1',lesson='D',revision=1,text='记录请求的首字时间与结束时间。'),
    dict(id='note-b1',lesson='B',revision=1,text='矩阵只需要看行数。'),
    dict(id='note-a2',lesson='A',revision=2,text='算完一个例子，再用反例检查定义。'),
    dict(id='note-c2',lesson='C',revision=2,text='固定开发集，还要固定评分规则。'),
    dict(id='note-x1',lesson='X',revision=1,text='周五借阅两本书。'),
]

# All records deliberately illustrate specified failure modes. Not a sampled benchmark.
VALIDATION = [
    dict(id=f'v{i}',split='validation',gold=g,greedy=a,votes=list(v))
    for i,(g,a,v) in enumerate([
        ('A','B','AAAA'), ('B','A','BBBA'), ('C','C','AABC'), ('D','D','BBCD'),
        ('B','B','BBBC'), ('A','A','DDDD'), ('C','B','CCCC'), ('D','D','CCDA'),
    ],1)
]
TEST = [
    dict(id=f't{i}',split='test',gold=g,greedy=a,votes=list(v))
    for i,(g,a,v) in enumerate([
        ('A','C','AAAB'), ('B','B','CCCC'), ('C','A','BBCA'), ('D','D','AABD'),
    ],1)
]
BINARY_ATTEMPTS = [[1,0,0,0],[1,1,1,1],[0,0,0,0]]
PARTIAL_ATTEMPTS = [[0,.5,1],[.5,.5,.5],[0,0,0],[1,0,0]]
