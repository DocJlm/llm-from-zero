"""Check the teaching arithmetic separately from the seven source judgments."""
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest,unpack,refuse_overwrite


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def main():
    with TemporaryDirectory(prefix='reading116-') as tmp:
        root=Path(tmp)
        lab,package=unpack('116-evidence-reading',root,'test_arithmetic_v1.py')
        code=lab/'check_arithmetic_v1.py'
        cases=read(lab/'reading-task-v1.json')
        judged=read(lab/'reference-judgments-v1.json')['judgments']
        assert [x['id'] for x in cases['claims']]==[x['claim_id'] for x in judged]==[f'C{i}' for i in range(1,8)]
        refs=ROOT/'.references'
        papers=[refs/'adaptation-primary/lora-v2/source.pdf',
                refs/'adaptation-primary/microsoft/LoRA/loralib/layers.py',
                refs/'research-methods/pineau-2021/paper.pdf']
        sources={}
        for item,path in zip(cases['sources'],papers,strict=True):
            assert digest(path)==item.get('pdf_sha256',item.get('sha256'))
            sources[item['id']]=dict(sha256=digest(path),bytes=path.stat().st_size)
        data=lab/'numeric-inputs-v1.json'
        dest=root/'arithmetic'
        command=[sys.executable,'-B','-S','-X','utf8',code,'--input',data,'--output',dest]
        subprocess.run(command,cwd=root,check=True,capture_output=True)
        result=read(dest/'report.json')
        assert result==read(lab/'results/reference-v1/arithmetic/report.json')
        assert digest(data)==digest(dest/'input.json')==result['input_sha256']
        assert digest(code)==digest(dest/code.name)
        assert result['rates']['throughput_relative_increase']==str(F(431,325)-1)
        assert result['rates']['fixed_work_time_relative_reduction']==str(1-F(325,431))
        assert result['table5_second_minus_first_percentage_points']==dict(WikiSQL='0',MultiNLI=str(F(917-913,10)))
        assert result['actual_model_results'] is None and not result['upstream_model_execution']
        formula=runpy.run_path(str(code))['formula_comparison']
        basis=[]
        for p in (1,2):
            for name,a,b in [('same',1,0),('tilted',F(3,5),F(4,5)),('orthogonal',0,1)]:
                U=[[int(i==j) for i in range(4)] for j in range(p)]
                V=[[a*int(i==j)+b*int(i==j+2) for i in range(4)] for j in range(p)]
                for M in [U,V]:
                    assert all(dot(x,y)==int(i==j) for i,x in enumerate(M) for j,y in enumerate(M))
                # Here the cross-Gram matrix is diagonal with nonnegative entries.
                G=[[dot(x,y) for y in V] for x in U]
                assert all(G[i][j]==a*int(i==j) for i in range(p) for j in range(p))
                S=sum(val**2 for row in G for val in row)
                record=formula(p,str(S))
                assert F(record['from_definition'])==F(record['derived_expression'])==a*a
                assert F(record['printed_expression'])==a*a-F(p-1,p)
                basis.append(dict(p=p,relation=name,result=record))
        # Exact grid inside the admissible bound; this checks arithmetic, not a source's implementation.
        count=0
        for p in range(1,65):
            for k in range(26):
                row=formula(p,str(F(k*p,25)))
                assert F(row['from_definition'])-F(row['printed_expression'])==F(p-1,p)
                assert row['printed_matches_definition_for_this_case']==(p==1)
                count+=1
        out=dict(script=digest(Path(__file__)),archive=package,sources=sources,cli=result,
                 duplicate_output_declined=refuse_overwrite(command,root,dest),orthonormal_cases=basis,
                 rational_checks=count,scope='Source locations manually checked separately. No model calls or estimated throughput.')
        write(HERE/'part17-lab116-audit.json',out)
        print('six basis pairs,',count,'exact arithmetic checks')


if __name__=='__main__':
    main()
