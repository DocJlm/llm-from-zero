"""Exercise the installed CLI with real ASR and separate, explicitly authored claim/review controls."""
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import shutil

m = import_module('part16-lab114-asr')
DATA = m.OUTPUT
CASES = {
    'B5': ('6除以90億','6除以九','原讲解给出的第一个分母是九十亿。',
           '已核对的原讲解说的是九个已回答的问题。前面还说明总共只有十二题。'),
    'B6': ('6改為期','6改為七','只凭这段转写就能确认更正后的数量是七。',
           '摘录末字是“期”。数字七来自另行核对过的完整更正讲解，仅凭转写无法确认。')
}


def main():
    source = Path((m.WORK/'speech.txt').read_text(encoding='utf8'))
    assert source.is_relative_to(m.HOME) and source.name.startswith('transcribe-')
    folder = Path(mkdtemp(prefix='citations-',dir=m.HOME))
    shutil.copytree(source/'study',folder/'study')
    record = m.read(DATA/'asr.json')
    results = dict(script_sha256=m.digest(Path(__file__)), asr_sha256=m.digest(DATA/'asr.json'),
                   author_controls=True, new_asr_runs=0, generated_answers=0, cases={})
    def cli(action,req,exit_code=0):
        return m.run(folder,'workspace',action,req,exit_code)

    def state(rid):
        return m.run(folder,'asr','status',dict(run_id=rid))

    for key,(quote,edited,wrong,reason) in CASES.items():
        run = record['runs'][key]
        derived = run['derivation']
        assert state(run['run_id'])['derivation']==derived
        assert quote in derived['text'] and edited not in derived['text']
        question = '请区分这段转写实际写了什么和它能否证明原讲解中的数字。'
        plan = dict(question=question,route='derived_text',
                    items=[dict(slot_id='T1',view_id=derived['view_id'],use='text',
                                derivation_id=derived['derivation_id'])],
                    budget=dict(max_items=8,max_image_bytes=1048576,max_text_utf8=8192,max_wire_bytes=65536))
        def prepare(suffix,d=derived,expected=0):
            return cli('prepare',dict(task_id=m.TASK,bundle_id=record['catalog'],plan=plan,
                       derivations=[d],operation_id='prepare-'+key+'-'+suffix),expected)
        changes = {}
        for name,fields in [('text',dict(text=derived['text'].replace(quote,edited))),
                            ('window',dict(source_selector=dict(kind='audio',units='sample_frame',interval=[0,16000]))),
                            ('digest',dict(asr_response_sha256='0'*64))]:
            bad = prepare(name,dict(derived,**fields),2)
            assert bad['code']=='asr_derivation_changed',bad
            changes[name]=bad['code']

        def submit(which, words, claims):
            prepared = prepare(which)['result']
            aid = prepared['attempt_id']
            answer = dict(packet_sha256=prepared['packet_sha256'],answer_type='answer',follow_up=None,
                          claims=[dict(text=claim,citations=[dict(slot_id='T1',kind='derived_quote',quote=words)])
                                  for claim in claims])
            path = folder/f'{which}-{key}.json'
            m.write(path,answer)
            cli('submit',dict(attempt_id=aid,candidate_path=str(path),operation_id='candidate-'+key+'-'+which))
            result = cli('attempt',dict(attempt_id=aid))
            assert result['packet']['schema']=='lab114.packet.v2'
            item, = result['packet']['model_input']['content']
            assert item['text']==derived['text'] and item['origin']=='asr_model'
            assert result['candidate']['raw_sha256']==m.digest(path)
            assert result['candidate']['origin']=='operator_supplied'
            return aid, result['candidate']

        rejected, invalid = submit('edited',edited,['这就是原转写。'])
        assert invalid['check']['code']=='quote_not_found'
        def save(aid,revision,op,expected=0):
            return cli('save',dict(note_id='note-'+key,attempt_id=aid,title='转写核对 '+key,annotation='教学对照',
                       expected_note_revision=revision,operation_id=op+'-'+key),expected)
        bad_save = save(rejected,0,'reject',2)
        assert bad_save['code']=='candidate_not_passed'
        claims = ['转写中连续出现了“'+quote+'”。',wrong]
        aid, candidate = submit('literal',quote,claims)
        check = candidate['check']
        assert check['mechanical_status']=='passed' and len(check['citations'])==2
        first,second = [c['result'] for c in check['citations']]
        assert first==second and first['origin']=='asr_model' and first['time_scope'].startswith('parent_window')
        frames = first['source_location']['source_sample_frames']
        assert frames==derived['source_selector']['interval']
        idx = derived['text'].index(quote)
        assert first['matches_codepoints']==[[idx,idx+len(quote)]]
        initial = save(aid,0,'draft')['result']
        assert initial['saved_review_state']=='unreviewed'
        verdicts = [dict(claim_index=0, verdict='supported',reason='可在原始返回的 text 字段逐字找到。'),
                    dict(claim_index=1, verdict='unsupported',reason=reason)]
        cli('review',dict(attempt_id=aid,expected_candidate_sha256=candidate['raw_sha256'],
            expected_review_revision=0,claim_reviews=verdicts,no_claims_reason=None,operation_id='review-'+key))
        reviewed = save(aid,1,'reviewed')['result']
        assert reviewed['saved_review_state']=='unsupported'
        versions = [cli('note',dict(note_id='note-'+key,revision_id=r['revision_id'])) for r in [initial,reviewed]]
        assert [v['note']['review_snapshot']['overall'] for v in versions]==['unreviewed','unsupported']
        assert versions[1]['note']['review_snapshot']['claim_reviews']==verdicts
        assert versions[0]['note']['answer']==versions[1]['note']['answer']
        results['cases'][key] = dict(quote=quote,edited=edited, claims=claims, matching_characters=first['matches_codepoints'],
                 parent_frames=frames,time_scope=first['time_scope'], mechanical=check['mechanical_status'],
                 verdicts=verdicts, saved_snapshots=['unreviewed','unsupported'], rejected_changes=changes,
                 edited_quote=invalid['check']['code'],edited_save=bad_save['code'], candidate_sha256=candidate['raw_sha256'],
                 packet_sha256=versions[0]['note']['packet_id'])
        print(key,quote,first['matches_codepoints'],frames,flush=True)

    def access(ids,n,op):
        cli('access',dict(allowed_assets=ids,expected_state_revision=n,operation_id=op))
    access(['B1','B2','B3','B4','B6'],1,'hide-original')
    hidden = state(record['runs']['B5']['run_id'])
    assert set(hidden)=={'run_id','visibility'} and hidden['visibility']=='redacted'
    assert state(record['runs']['B6']['run_id'])['visibility']=='current'
    note = lambda k: cli('note',dict(note_id='note-'+k,revision_id=None))
    assert note('B5')==dict(note_id='note-B5',visibility='redacted') and note('B6')['visibility']=='current'
    receipt = cli('operation',dict(operation_id='reviewed-B5'))
    assert receipt['visibility']=='redacted' and 'result' not in receipt
    access(['B1','B2','B3','B4','B5','B6'],2,'restore-original')
    assert state(record['runs']['B5']['run_id'])['derivation']==record['runs']['B5']['derivation']
    assert note('B5')['note']['review_snapshot']['overall']=='unsupported'
    results['visibility'] = dict(B5_asr_note_receipt_hidden=True,B6_remained_current=True,
                                 restored_B5_derivation_unchanged=True)
    m.write(DATA/'citations.json',results)


if __name__ == '__main__':
    main()
