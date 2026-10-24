from fetch_primary import *
ids=read(D/'acquisition-source.json')['identities'];obj=ids['video15'];names=['hyvideo/models/transformers/modules/embed_layers.py','hyvideo/models/transformers/modules/activation_layers.py','hyvideo/models/transformers/modules/posemb_layers.py','hyvideo/models/transformers/modules/norm_layers.py','hyvideo/models/transformers/modules/mlp_layers.py']
save('acquisition-components.json',batch([('video15/'+name,'https://raw.githubusercontent.com/'+obj['repo']+'/'+obj['sha']+'/'+name) for name in names]))
