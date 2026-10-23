from pathlib import Path
from runtime import canonical,digest,file_sha,read,write,require,integer,source_identity as training_identity
HERE=Path(__file__).resolve().parent
FILES=['online_common.py','online_contracts.py','online_roles.py','online_engine.py','online_training.py','train-online-roles.py','prepare-online-roles.py','search-online.py','evaluate-online.py']
def online_identity():return digest({'training_source':training_identity(),'online':{name:file_sha(HERE/name) for name in FILES}})
def request_seed(seed,rid):return int(digest([seed,rid])[:15],16)
def envelope(payload):return {'payload':payload,'sha256':digest(payload)}
def save_checkpoint(path,payload):
 path=Path(path);require(not path.exists(),'Checkpoint exists');temp=path.with_suffix('.writing');write(temp,envelope(payload));temp.rename(path)
