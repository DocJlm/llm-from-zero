"""Observe actual frames passing through the unmodified reader stage functions."""
import json
import multiprocessing
from hashlib import sha256
from pathlib import Path
import struct
import sys
import traceback

import torch


class ObservedPipe:
    def __init__(self,connection):
        self.connection=connection
        self.frames=[]

    def record(self,op,raw):
        kind,index,*values=struct.unpack("<cB6d",raw)
        self.frames.append(dict(op=op,kind=kind.decode(),index=index,frame_sha256=sha256(raw).hexdigest(),
                                values=values,payload_bytes=len(raw)-2))

    def send_bytes(self,raw):
        self.record("send",raw)
        self.connection.send_bytes(raw)

    def recv_bytes(self,limit):
        raw=self.connection.recv_bytes(limit)
        self.record("recv",raw)
        return raw

    def poll(self,timeout):
        return self.connection.poll(timeout)


def worker(rank,connection,lab,folder):
    try:
        sys.path.insert(0,str(lab))
        from run_pipeline import run_stage
        torch.set_num_threads(1)
        plan=json.loads((lab/"plan.json").read_bytes())
        rows=[]
        for name,mask in plan["masks"].items():
            for schedule in plan["schedule"]:
                for objective in plan["objectives"]:
                    transport=ObservedPipe(connection)
                    stage=run_stage(rank,transport,plan,mask,schedule,objective)
                    rows.append(dict(mask=name,schedule=schedule,objective=objective,
                                     frames=transport.frames,gradient=stage["gradient"]))
        (folder/f"wire{rank}.json").write_text(json.dumps(rows,allow_nan=False),encoding="utf8")
    except BaseException:
        (folder/f"wire-error{rank}.txt").write_text(traceback.format_exc(),encoding="utf8")
        raise
    finally:
        connection.close()


def verify(lab,folder):
    ctx=multiprocessing.get_context("spawn")
    pipes=ctx.Pipe(duplex=True)
    jobs=[]
    try:
        for rank,conn in enumerate(pipes):
            job=ctx.Process(target=worker,args=(rank,conn,lab,folder))
            job.start()
            jobs.append(job)
        for p in pipes: p.close()
        for rank,job in enumerate(jobs):
            job.join(300)
            if job.exitcode!=0:
                log=folder/f"wire-error{rank}.txt"
                raise RuntimeError(log.read_text(encoding="utf8") if log.exists() else "wire worker incomplete")
    finally:
        for p in pipes: p.close()
        for job in jobs:
            if job.is_alive(): job.terminate()
            job.join()
    reference=json.loads((lab/"results.json").read_bytes())
    stages=[json.loads((folder/f"wire{rank}.json").read_bytes()) for rank in (0,1)]
    masks=json.loads((lab/"plan.json").read_bytes())["masks"]
    packets=[]
    for ref,first,second in zip(reference["runs"],*stages,strict=True):
        keys=["mask","schedule","objective"]
        assert all(ref[k]==first[k]==second[k] for k in keys)
        for rank,row in enumerate([first,second]):
            assert row["gradient"]==ref["stages"][rank]["gradient"]
        for kind,sender,receiver in [("F",first,second),("B",second,first)]:
            sent=[f for f in sender["frames"] if f["op"]=="send"]
            received=[f for f in receiver["frames"] if f["op"]=="recv"]
            assert len(sent)==len(received)==4
            for index,(a,b) in enumerate(zip(sent,received,strict=True)):
                assert a["kind"]==b["kind"]==kind and a["index"]==b["index"]==index
                assert a["values"]==b["values"] and a["frame_sha256"]==b["frame_sha256"]
                if kind=="B":
                    for pos,keep in enumerate(masks[ref["mask"]][index]):
                        triple=a["values"][3*pos:3*pos+3]
                        assert all(v==0 for v in triple) if not keep else any(v!=0 for v in triple)
                packets.append({**{k:ref[k] for k in keys},"direction":kind,"id":index,
                               "payload":a["values"],"sha256":a["frame_sha256"]})
    return dict(frames=len(packets),payload_bytes=48*len(packets),
                empty_backward=sum(r["direction"]=="B" and not any(r["payload"]) for r in packets),
                messages=packets)


if __name__=="__main__":
    assert __debug__
    lab,folder=(Path(arg).resolve(strict=True) for arg in sys.argv[1:])
    output=verify(lab,folder)
    (folder/"verified-wires.json").write_bytes((json.dumps(output,indent=2,allow_nan=False)+"\n").encode())
    print(output["frames"],output["empty_backward"])
