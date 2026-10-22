from pathlib import Path
import os,sys
R=Path(__file__).resolve().parents[2]
C=R/'.references/glm53-pipeline-v1'
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
os.environ['HF_HOME']=str(C/'empty-hf-home')
sys.path[:0]=[str(C/'source/src'),str(C/'runtime-deps')]
