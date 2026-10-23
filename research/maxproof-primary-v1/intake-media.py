from acquire import batch,D
import json
r=json.loads((D/'extraction.json').read_bytes())
batch([('blog/images/'+str(i+1).zfill(2)+'.png',x['src']) for i,x in enumerate(r['blog']['media'])], 'blog-media-acquisition')
