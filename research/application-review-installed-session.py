"""Copied outside the checkout; run only with the newly installed package."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import llm_study_assistant
from llm_study_assistant.cli import display
from llm_study_assistant.jsonio import obj
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.server import HTTPService


def main():
    p = argparse.ArgumentParser()
    for name in ['work', 'out', 'browser', 'reviewed']: p.add_argument('--'+name, required=True, type=Path)
    p.add_argument('--save-check', action='store_true')
    a = p.parse_args(); assert Path(llm_study_assistant.__file__).is_relative_to(Path(sys.prefix))
    app = Runtime(a.work, writable=True, initialize=True); service = None; sequence = 0
    secret = ''
    def emit(value):
        text = json.dumps(value, ensure_ascii=False)
        if secret: text = text.replace(secret, '[REDACTED]')
        with (a.out/'actions.jsonl').open('a', encoding='utf-8') as f: f.write(text+'\n')
        print(text, flush=True)
    def browser(command, sensitive=False):
        nonlocal sequence
        sequence += 1
        options = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if command[0] == 'open' else dict(capture_output=True)
        result = subprocess.run([str(a.browser), '--session', 'lab96-review', *command], **options,
            text=True, encoding='utf-8', errors='strict', timeout=45,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        emit({'sequence': sequence, 'command': ['fill', 'capability', '[REDACTED]'] if sensitive else command,
              'exit_code': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr})
        return result
    def checkpoint(label):
        with app.store.snapshot() as con:
            attempts = app.store.all(con, 'attempts')
        notes = app.notes()['items']
        value = dict(attempts=[app.read_attempt(x['attempt_id']) for x in attempts], notes=notes)
        text = json.dumps(value, ensure_ascii=False, indent=2); assert secret not in text
        (a.out/(label+'.json')).write_text(text+'\n', encoding='utf-8')
        emit({'checkpoint': label, 'attempts': len(attempts), 'notes': len(notes),
              'request_ids': [x['request_id'] for x in attempts]})
    try:
        for task, title in [('review-a', '复核任务 A'), ('review-b', '复核任务 B')]:
            app.create_task(obj('task_create', operation_id='create-'+task, task_id=task, title=title))
        views = []
        for suffix, task, query in [('a1', 'review-a', '为什么要查询原来的保存回执？'),
                                    ('a2', 'review-a', '没有更新次数时怎样保留未知？'),
                                    ('b1', 'review-b', '什么是可追溯的材料与原文？')]:
            views.append(app.ask_wait(obj('ask', request_id='review-'+suffix, task_id=task,
                        query=query, collections=['course'], top_k=3, mode='extract')))
            assert views[-1]['draft']
        receipt = app.save_note(obj('save_note', operation_id='review-save-b', task_id='review-b',
                    draft_id=views[-1]['draft']['draft_id'], note_id='review-note-b', expected_revision=0,
                    title='B 的已有笔记', annotation='跨任务编辑的作者检查输入'))
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            display(json.loads(a.reviewed.read_bytes()), False)
            display(app.read_attempt(views[-1]['attempt']['attempt_id']), False)
        text = buffer.getvalue(); (a.out/'installed-cli-display.txt').write_text(text, encoding='utf-8')
        assert '审核：supported' in text and '尚未保存为笔记' not in text
        service = HTTPService(app, port=0); secret = service.capability; service.start()
        emit({'origin': service.origin, 'package_manifest': app.code_sha, 'module': llm_study_assistant.__file__,
              'seed_attempts': [{'attempt_id': v['attempt']['attempt_id'], 'request_id': v['attempt']['request_id'],
                                 'task_id': v['attempt']['task_id'], 'query': v['attempt']['request']['query']} for v in views],
              'receipt': receipt, 'models': 0})
        for cmd in [['open', service.origin+'/'], ['wait', '--load', 'networkidle'], ['set', 'viewport', '1440', '1000'],
                    ['snapshot', '-i'], ['screenshot', str(a.out/'installed-connect.png')], ['errors'], ['console']]:
            assert browser(cmd).returncode == 0
        if a.save_check:
            def checked(command, sensitive=False):
                result = browser(command, sensitive)
                assert result.returncode == 0, result.stderr
                return result
            checked(['fill', '#capability', secret], True)
            for command in [
                ['focus', '.connect-card button'], ['press', 'Enter'], ['wait', '.workspace-layout'], ['snapshot', '-i'],
                ['focus', '.nav-list li:last-child button'], ['press', 'Enter'], ['wait', '#question'], ['snapshot', '-i'],
                ['fill', '#question', 'A中尚未提交的问题，不应进入B的笔记'],
                ['focus', '.sidebar-tabs button:last-child'], ['press', 'Enter'], ['wait', '.nav-list small'], ['snapshot', '-i'],
                ['focus', '.nav-list button'], ['press', 'Enter'], ['wait', '.saved-note'], ['snapshot', '-i'],
                ['focus', '.saved-note button.secondary'], ['press', 'Enter'], ['wait', '#annotation'], ['snapshot', '-i'],
                ['eval', "(() => {const r={task:document.querySelector('h1').textContent,query:document.querySelector('#question').value,title:document.querySelector('#note-title').value};if(r.task!=='复核任务 B'||r.query!==''||r.title!=='B 的已有笔记')throw Error('wrong edit binding');return r})()"],
                ['fill', '#annotation', 'v7独立复核：从任务A切到B后，仅更新B的笔记。'],
                ['focus', '.save-section button.primary'], ['press', 'Enter'], ['wait', '.receipt'], ['snapshot', '-i'],
                ['eval', "(() => {const r={receipt:document.querySelector('.receipt').textContent,task:document.querySelector('h1').textContent};if(!r.receipt.includes('修订 2')||!r.receipt.includes('review-note-b')||r.task!=='复核任务 B')throw Error('wrong saved binding');document.querySelector('.receipt').scrollIntoView({block:'center'});return r})()"],
                ['screenshot', str(a.out/'saved-b-revision-2.png')], ['errors'], ['console'],
            ]: checked(command)
            checkpoint('saved-b-revision-2')
            note = app.read_note('review-note-b')['note']
            assert note['revision'] == 2 and note['task_id'] == 'review-b'
            assert note['draft_id'] == views[-1]['draft']['draft_id']
            assert note['annotation'] == 'v7独立复核：从任务A切到B后，仅更新B的笔记。'
            emit({'save_check_passed': True, 'task_id': note['task_id'], 'note_id': note['note_id'], 'revision': note['revision']})
            return
        for line in sys.stdin:
            request = json.loads(line)
            if request.get('action') == 'close': break
            if request.get('action') == 'fill_capability': browser(['fill', request['ref'], secret], True)
            elif request.get('action') == 'checkpoint': checkpoint(request['label'])
            else: browser(request['browser'])
    finally:
        browser(['close'])
        try:
            if service:
                service.close()
                emit({'http_closed': not service.thread.is_alive(), 'scheduler_closed': not service.scheduler.thread.is_alive()})
                checkpoint('final')
        finally:
            app.close()


if __name__ == '__main__': main()
