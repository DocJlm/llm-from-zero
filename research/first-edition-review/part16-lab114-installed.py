"""Run a real installed app on loopback. Keep connection files, paths and workspaces out of receipts."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
from tempfile import mkdtemp
import time

from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT/'.references/part16-evidence'
HOME = Path((WORK/'latest.txt').read_text(encoding='utf8'))
EXE = HOME/'install/.venv-evidence/Scripts/llm-evidence.exe'
SHOTS = ROOT/'output/playwright/part16-evidence'
SITE = ROOT/'docs/.vitepress/dist/labs/114-evidence'
QUESTION = '为什么 6/9 和 6/12 都可以成立？'
ANSWER = '6/9 只看九道已有回答的题，6/12 还包括三道没有回答的题。'
NOTES = ['先核对原页上的两个分母。','有依据的回答仍是六个，比较的集合变了。']
TITLE = '六个回答，两种分母'
BOX = [64,560,968,1080]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())


def env():
    e = {k:v for k,v in os.environ.items() if k.upper() not in ['PYTHONPATH','PYTHONHOME']}
    e.update(PYTHONUTF8='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
             HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    return e


@contextmanager
def serve(root, session, *options):
    connection = root/f'session-{session}.json'
    stop = root/f'stop-{session}'
    assert not connection.exists() and not stop.exists()
    cmd = [EXE,'serve','--workspace',root/'study','--connection-file',connection,'--stop-file',stop]
    if session == 1:
        cmd += ['--initialize']
    with (root/f'service-{session}.log').open('xb') as log:
        p = subprocess.Popen(cmd+list(options),cwd=root,env=env(),stdout=log,stderr=subprocess.STDOUT,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline = time.monotonic()+35
            while time.monotonic() < deadline and p.poll() is None:
                if connection.exists():
                    try:
                        info = read(connection)
                        break
                    except json.JSONDecodeError:
                        pass
                time.sleep(.1)
            else:
                raise RuntimeError('local service did not start')
            assert info['origin'].startswith('http://127.0.0.1:')
            yield info
        finally:
            stop.touch()
            try:
                p.wait(timeout=40)
            except subprocess.TimeoutExpired:
                p.terminate()
                p.wait(timeout=15)
                raise
            finally:
                if p.poll() is not None:
                    connection.unlink(missing_ok=True)
            assert p.returncode == 0


def btn(page,label):
    return page.get_by_role('button',name=label,exact=True)


def fill(page,label,text):
    page.get_by_label(label,exact=True).fill(text)


def connect(browser,info,width,errors):
    page = browser.new_page(viewport={'width':width,'height':940},locale='zh-CN')
    page.set_default_timeout(12000)
    page.on('pageerror',lambda err:errors.append(type(err).__name__))
    page.goto(info['origin'])
    fill(page,'连接令牌',info['capability'])
    btn(page,'连接工作库').click()
    btn(page,'创建任务').wait_for()
    assert page.url == info['origin']+'/'
    return page


def check_width(page):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')


def capture(page,selector,name):
    check_width(page)
    SHOTS.mkdir(parents=True,exist_ok=True)
    path = SHOTS/name
    page.locator(selector).screenshot(path=path,animations='disabled')
    return digest(path)


def view_box(page):
    rect = page.locator('.selection-box')
    rect.wait_for()
    x,y,w,h = [int(rect.get_attribute(attr)) for attr in ('x','y','width','height')]
    return [x,y,x+w,y+h]


def create(page, evidence):
    fill(page,'新任务','弄清楚分母的含义')
    btn(page,'创建任务').click()
    page.locator('.task-heading h2').get_by_text('弄清楚分母的含义').wait_for()
    page.locator('input[type=file]').set_input_files(SITE/'page-summary.png')
    page.locator('.image-stage svg').wait_for()
    page.locator('.view-option input').check()
    fill(page,'我想弄清楚',QUESTION)
    btn(page,'准备这次材料').click()
    page.get_by_label('观察内容',exact=True).wait_for()
    assert btn(page,'用本地模型回答').is_disabled()
    page.locator('.media-reader summary').click()
    for label, value in zip(('左','上','右','下'),BOX,strict=True):
        fill(page,label,str(value))
    btn(page,'采用坐标范围').click()
    assert view_box(page)==BOX
    fill(page,'观察内容',ANSWER)
    btn(page,'记录我的观察').click()
    page.locator('.answer-block').wait_for()
    btn(page,'使用整张视图').click()
    assert view_box(page)==[0,0,1200,1600]
    page.locator('.claim .source-link').click()
    assert view_box(page)==BOX
    page.locator('.media-reader summary').click()
    evidence['screenshots']['citation'] = capture(page,'.media-reader','citation-1280.png')
    fill(page,'笔记标题',TITLE)
    fill(page,'我的注释',NOTES[0])

    # Deliver a real request, await a committed server reply, then drop only the browser response.
    intercepted = []
    def drop(route):
        reply = route.fetch()
        intercepted.append((route.request.post_data_json,reply.status,reply.json()))
        route.abort('failed')
    page.route('**/api/save',drop)
    btn(page,'保存学习笔记').click()
    page.locator('.error.banner').wait_for()
    assert len(intercepted)==1
    req, status, first = intercepted[0]
    assert status==200 and first['outcome']=='committed' and first['result']['revision']==1
    assert page.get_by_label('我的注释',exact=True).is_disabled()
    page.unroute('**/api/save',drop)
    with page.expect_response(lambda r:'/api/operation?' in r.url) as op:
        btn(page,'查询这次保存的回执').click()
    found = op.value.json()
    assert found['result']==first['result'] and found['outcome']=='committed'
    expect(page.locator('.saved-confirmation strong')).to_have_text('已保存 · 修订 1')
    expect(page.locator('.saved-confirmation p')).to_have_text('语义待审')
    evidence['first'] = dict(operation=req['operation_id'],revision=first['result']['revision'],
                             committed_before_drop=True, matched_query=True, snapshot='unreviewed')
    page.locator('.review-section fieldset select').select_option('supported')
    fill(page,'判断理由','原图在 6/9 下说明只计已回答的题，在 6/12 下说明三道未答题仍在分母。')
    btn(page,'保存逐句审核').click()
    expect(page.locator('.answer-block .origin-label')).to_have_text('操作者观察 · 支持')
    expect(page.locator('.saved-confirmation p')).to_have_text('语义待审')
    btn(page,'编辑下一修订').click()
    fill(page,'我的注释',NOTES[1])
    pending=[]
    sent=[]
    def observe_note(request):
        if '/api/note?' in request.url:
            sent.append(True)
    page.on('request',observe_note)
    def block_refresh(route):
        try:
            if page.locator('.saved-confirmation strong').count() and not pending:
                button=btn(page,'重新打开这份笔记')
                disabled=button.is_disabled()
                if not disabled:
                    button.click()
                    page.wait_for_timeout(180)
                pending.append(dict(reopen_disabled=disabled, next_revision_disabled=btn(page,'编辑下一修订').is_disabled(),
                                    ignored_enabled_click=not disabled and not sent))
        finally:
            route.continue_()
    page.route('**/api/library?*',block_refresh)
    with page.expect_response('**/api/save') as op:
        btn(page,'保存学习笔记').click()
    saved = op.value.json()
    assert saved['outcome']=='committed' and saved['result']['note_id']==req['note_id']
    expect(page.locator('.saved-confirmation strong')).to_have_text('已保存 · 修订 2')
    expect(page.locator('.saved-confirmation p')).to_have_text('支持')
    evidence['second'] = dict(revision=saved['result']['revision'],snapshot='supported',
                              same_note=True, selected_region=BOX)
    assert saved['result']['revision']==2
    expect(btn(page,'创建任务')).to_be_enabled()
    page.unroute('**/api/library?*',block_refresh)
    assert len(pending)==1
    evidence['refresh_pending']=pending[0]
    expect(btn(page,'重新打开这份笔记')).to_be_enabled()
    btn(page,'重新打开这份笔记').click()
    expect(page.locator('.note-page h2')).to_have_text(TITLE)
    check_width(page)
    btn(page,'断开').click()
    btn(page,'连接工作库').wait_for()
    page.close()
    return req,first


def reopen(page, evidence):
    page.locator('.tabs button').nth(1).click()
    page.locator('.item-list button').filter(has_text=TITLE).click()
    versions = page.locator('.note-meta select')
    expect(versions.locator('option')).to_have_count(2)
    for index in [2,1]:
        opt = versions.locator('option').filter(has_text=f'第 {index} 版')
        versions.select_option(opt.get_attribute('value'))
        expect(page.locator('.note-meta .badge')).to_have_text(['语义待审','支持'][index-1])
        expect(page.locator('.annotation p')).to_have_text(NOTES[index-1])
        expect(page.locator('.saved-claim p')).to_have_text(ANSWER)
        evidence['screenshots'][f'v{index}'] = capture(page,'.note-page',f'note-{index}-360.png')
    bodies=[]
    def capture_original(route):
        reply=route.fetch()
        bodies.append(reply.body())
        route.fulfill(response=reply)
    page.route('**/api/media?*',capture_original)
    btn(page,'打开依据与编辑入口').click()
    page.locator('.claim .source-link').click()
    assert view_box(page)==BOX
    pixels = digest(SITE/'page-summary.png')
    assert bodies and all(sha256(body).hexdigest()==pixels for body in bodies)
    rendered=page.locator('.image-stage image').evaluate("""async el=>{
      const img=new Image()
      img.src=el.href.baseVal
      await img.decode()
      const c=document.createElement('canvas')
      c.width=img.naturalWidth
      c.height=img.naturalHeight
      const ctx=c.getContext('2d')
      ctx.drawImage(img,0,0)
      const rgba=ctx.getImageData(0,0,c.width,c.height).data
      const rgb=new Uint8Array(c.width*c.height*3)
      for(let j=0,i=0;j<rgba.length;j+=4){
        if(rgba[j+3]!==255)throw Error('alpha')
        rgb[i++]=rgba[j];rgb[i++]=rgba[j+1];rgb[i++]=rgba[j+2]
      }
      return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',rgb)),v=>v.toString(16).padStart(2,'0')).join('')
    }""")
    source=read(ROOT/'labs/114-multimodal-evidence/results/material-b-bundle-v1/catalog.json')
    assert rendered==next(a for a in source['assets'] if a['asset_id']=='B1')['identity']['decoded']['payload_sha256']
    evidence['reopened'] = dict(revisions=2, both_annotations_and_claims=True, exact_boxes=True,
                                original_sha256=pixels,decoded_rgb_sha256=rendered)
    check_width(page)
    btn(page,'断开').click()
    btn(page,'连接工作库').wait_for()
    page.close()


def main():
    root = Path(mkdtemp(prefix='web-',dir=HOME))
    evidence = dict(script_sha256=digest(Path(__file__)), install_sha256=digest(HERE/'part16-lab114-install.json'),
                    errors=[],screenshots={},source='operator_supplied', synthetic_review=True, model_execution=False)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        evidence['chromium']=browser.version
        with serve(root,1) as info:
            req,first=create(connect(browser,info,1280,evidence['errors']),evidence)
        with serve(root,2) as second:
            assert info['capability']!=second['capability']
            reopen(connect(browser,second,360,evidence['errors']),evidence)
        browser.close()
    assert not evidence['errors']
    # Reuse the original UI request after revision 2, then check the latest revision through a fresh CLI.
    def run(command,body):
        path=root/(command+'.json')
        write(path,body)
        out=subprocess.check_output([EXE,'workspace',command,'--workspace',root/'study','--request',path],
                                    cwd=root, env=env(), timeout=30)
        return json.loads(out)['result']
    replay=run('save',req)
    assert replay['outcome']=='committed' and replay['result']==first['result']
    latest=run('note',dict(note_id=req['note_id'],revision_id=None))['note']
    assert latest['revision']==2 and latest['annotation']==NOTES[1]
    evidence['replayed_first_after_second']=dict(same_result=True, latest_revision=2,
            saved_review=latest['review_snapshot']['overall'])
    assert latest['review_snapshot']['overall']=='supported'
    version=read(HERE/'part16-lab114-install.json')['installed']['llm-evidence-assistant']['version']
    evidence['version']=version
    old=version=='0.1.0.dev1'
    assert evidence['refresh_pending']==dict(reopen_disabled=not old,next_revision_disabled=not old,
                                             ignored_enabled_click=old)
    write(HERE/('part16-lab114-installed-dev1.json' if old else 'part16-lab114-installed.json'),evidence)
    print(evidence)


if __name__=='__main__':
    main()
