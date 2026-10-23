from acquire import batch
batch([(n+'/github-head.json','https://api.github.com/repos/MiniMax-AI/MiniMax-'+v+'/commits/main') for n,v in [('m21','M2.1'),('m25','M2.5'),('m27','M2.7')]]+[('python311-typing.html','https://docs.python.org/3.11/library/typing.html')],'github-head-acquisition')
