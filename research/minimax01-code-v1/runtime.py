"""Reuse the pinned, previously acquired Transformers checkout; offline execution."""
from pathlib import Path
import os,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/glm53-pipeline-v1'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HOME=str(R/'.references/minimax01-code-v1/empty-hf-home'))
sys.path[:0]=[str(C/'source/src'),str(C/'runtime-deps'),str(R/'.references/minimax01-code-v1/runtime-deps')]
