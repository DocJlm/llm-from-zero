"""Refresh the repository receipt for the reader's CPU partition comparison."""
import sys
from part17_reader_zip import HERE, ROOT, write
sys.path.insert(0,str(ROOT/"labs/198-answer-windows"))
from check_batch_weights import measure


if __name__=="__main__":
    result=measure()
    write(HERE/"answer-windows-partitions.json",result)
    print(result["partitions"],result["tensor_payload_bytes"])
