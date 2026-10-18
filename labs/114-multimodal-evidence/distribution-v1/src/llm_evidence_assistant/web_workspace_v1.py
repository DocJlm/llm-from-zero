"""Byte-only browser operations over the existing persistent evidence workspace."""
import base64,copy,re
from .workspace_asr_v1 import ASRWorkspace
from .workspace_v3 import SQLiteBundle,revision
from .import_bundle_v1 import make_bundle
from .packet_v4 import full_selector,strict_json,identifier
from .evidence_v1 import need,exact_keys,canonical,sha
from .legacy_bridge_v1 import validate

class WebWorkspace(ASRWorkspace):
    def _bundle_description(self,con,owner,state,bid):
        need(type(bid) is str and re.fullmatch('[0-9a-f]{64}',bid),'invalid_bundle_id')
        record=self._get(con,'bundle',bid);need(record['owner_id']==owner,'bundle_scope');catalog=strict_json(self._blob(con,record['catalog_blob']),20*1024*1024)
        assets={a['asset_id']:a for a in catalog['assets']};views=[]
        for view in catalog['views']:
            aid=view['source_id'];source=assets[aid];visibility='redacted' if aid not in state['allowed_assets'] else 'current' if state['current_heads'].get(aid)==source['identity']['sha256'] else 'historical'
            entry={'view_id':view['view_id'],'source_id':aid,'visibility':visibility}
            if visibility!='redacted':entry.update(kind=source['kind'],metadata=view['identity']['decoded'],label=source.get('provenance',aid),selector=full_selector(view),source_sha256=source['identity']['sha256'])
            views.append(entry)
        return {'bundle_id':bid,'views':views}
    def bundle_detail(self,bundle_id):
        with self.store.snapshot() as con:
            owner,_,state=self._context(con);return self._bundle_description(con,owner,state,bundle_id)
    def read_attempt(self,attempt_id):
        value=super().read_attempt(attempt_id)
        with self.store.snapshot() as con:
            owner,_,state=self._context(con);a=self._attempt(con,attempt_id,owner);visibility=self._visibility(con,a['packet_id'],state)
            if visibility=='redacted':return {'attempt_id':attempt_id,'visibility':'redacted'}
            value['visibility']=visibility;run=self._get(con,'model_run',attempt_id,False);result=self._get(con,'model_result',attempt_id,False)
            value['model_status']=None if run is None else {'state':result['state'] if result else 'started_result_missing','report':result['report'] if result else None}
        return value
    def note_history(self,note_id):
        from .workspace_v3 import sid
        sid(note_id);found=[]
        with self.store.snapshot() as con:
            owner,_,state=self._context(con)
            for row in con.execute("SELECT id FROM mm_records WHERE kind='note' ORDER BY rowid DESC"):
                note=self._get(con,'note',row[0])
                if note['note_id']!=note_id or note['owner_id']!=owner:continue
                self._task(con,note['task_id'],owner);found.append({'revision_id':note['revision_id'],'revision':note['revision'],'visibility':self._visibility(con,note['packet_id'],state)})
        return {'note_id':note_id,'revisions':found}
    def _adopt_memory(self,con,owner,state,catalog,files):
        data=canonical(catalog)+b'\n';digest=sha(data);self._add_blob(con,data)
        for raw in files.values():self._add_blob(con,raw)
        if self._get(con,'bundle',digest,False) is None:self._put(con,'bundle',digest,{'owner_id':owner,'catalog_blob':digest})
        heads={a['asset_id']:a['identity']['sha256'] for a in catalog['assets']};new=copy.deepcopy(state);new['revision']+=1
        new['allowed_assets']=sorted(set(state['allowed_assets'])|(set(heads)-set(state['current_heads'])));new['current_heads'].update(heads);self._state_write(con,new)
        return {'bundle_id':digest,'state_revision':new['revision'],'assets':len(catalog['assets']),'views':len(catalog['views'])}

    def upload(self,assets,expected_state_revision,operation_id):
        revision(expected_state_revision);need(type(assets) is list and 1<=len(assets)<=16,'import_asset_count')
        inputs=[];views=[];identities=[]
        for item in assets:
            exact_keys(item,{'asset_id','kind','body_base64','sha256','provenance'})
            need(type(item['body_base64']) is str and len(item['body_base64'])<=28*1024*1024,'import_file_too_large')
            try:raw=base64.b64decode(item['body_base64'],validate=True)
            except ValueError as exc:raise ValueError('invalid_base64') from exc
            inputs.append({'asset_id':item['asset_id'],'kind':item['kind'],'raw':raw,'expected_sha256':item['sha256'],'provenance':item['provenance']})
            views.append({'view_id':item['asset_id']+'-full','source_id':item['asset_id'],'selector':{'kind':'full'}})
            identities.append({k:v for k,v in item.items() if k!='body_base64'})
        catalog,files=make_bundle(inputs,views)
        def mutate(con,owner,policy,state):
            need(state['revision']==expected_state_revision,'state_revision_conflict')
            return self._adopt_memory(con,owner,state,catalog,files),None,None
        return self._run('web_upload',operation_id,{'assets':identities,'expected_state_revision':expected_state_revision},mutate)

    def derive_view(self,bundle_id,view_id,new_view_id,selector,expected_state_revision,operation_id):
        revision(expected_state_revision);identifier(new_view_id)
        def mutate(con,owner,policy,state):
            need(state['revision']==expected_state_revision,'state_revision_conflict');bundle=SQLiteBundle(self,con,bundle_id,state)
            need(type(view_id) is str and view_id in bundle.views,'unknown_view');view=bundle.views[view_id]
            need(new_view_id not in bundle.views,'duplicate_view');source=bundle.assets[view['source_id']]
            location=bundle.resolve({'view_id':view_id,'expected_source_sha256':view['source_sha256'],'selector':selector})
            original_selector={'kind':'image','units':'pixel','box':location['source_pixel_cover']} if source['kind']=='image' else {'kind':'audio','units':'sample_frame','interval':location['source_sample_frames']}
            raw=self._blob(con,source['identity']['sha256'])
            generated,files=make_bundle([{'asset_id':source['asset_id'],'kind':source['kind'],'raw':raw,'expected_sha256':source['identity']['sha256'],'provenance':source.get('provenance','Derived from the currently adopted source')}],
                [{'view_id':new_view_id,'source_id':source['asset_id'],'selector':original_selector}])
            catalog=copy.deepcopy(bundle.catalog);catalog['views'].extend(generated['views']);need(len(catalog['views'])<=64,'import_view_count')
            return self._adopt_memory(con,owner,state,catalog,files),None,None
        return self._run('web_derive',operation_id,{'bundle_id':bundle_id,'view_id':view_id,'new_view_id':new_view_id,'selector':selector,'expected_state_revision':expected_state_revision},mutate)

    def library(self,offset=0,limit=50):
        need(type(offset) is int and offset>=0 and type(limit) is int and 1<=limit<=50,'invalid_page')
        with self.store.snapshot() as con:
            owner,policy,state=self._context(con);result={'state':state,'allow_review':policy['allow_review'],'allow_note_write':policy['allow_note_write'],'offset':offset,'more':{}}
            def ids(kind):
                rows=con.execute('SELECT id FROM mm_records WHERE kind=? ORDER BY rowid DESC LIMIT ? OFFSET ?',(kind,limit+1,offset)).fetchall();result['more'][kind]=len(rows)>limit;return [r[0] for r in rows[:limit]]
            tasks=[validate(t,'Task','record_schema') for t in self.store.all(con,'tasks') if t['owner_id']==owner];tasks.sort(key=lambda t:t['created_at_us'],reverse=True)
            result['tasks']=tasks[offset:offset+limit];result['more']['tasks']=len(tasks)>offset+limit
            bundles=[]
            for bid in ids('bundle'):
                bundles.append(self._bundle_description(con,owner,state,bid))
            result['bundles']=bundles;attempts=[]
            for aid in ids('attempt'):
                a=self._attempt(con,aid,owner);visibility=self._visibility(con,a['packet_id'],state)
                item={'attempt_id':aid,'task_id':a['task_id'],'visibility':visibility}
                if visibility!='redacted':item['question']=self._get(con,'packet',a['packet_id'])['packet']['model_input']['question']
                attempts.append(item)
            result['attempts']=attempts;notes=[]
            rows=con.execute("SELECT id,target FROM mm_heads WHERE kind='note' ORDER BY rowid DESC LIMIT ? OFFSET ?",(limit+1,offset)).fetchall();result['more']['notes']=len(rows)>limit
            for nid,key in rows[:limit]:
                note=self._get(con,'note',key);need(note['owner_id']==owner,'note_scope');self._task(con,note['task_id'],owner);visibility=self._visibility(con,note['packet_id'],state)
                item={'note_id':nid,'revision':note['revision'],'visibility':visibility}
                if visibility!='redacted':item.update(title=note['title'],review=note['review_snapshot']['overall'])
                notes.append(item)
            result['notes']=notes;asrs=[]
            for rid in ids('asr_run'):
                run=self._get(con,'asr_run',rid);need(run['owner_id']==owner,'asr_scope');visibility=self._asr_visibility(run,state)
                item={'run_id':rid,'visibility':visibility}
                if visibility!='redacted':
                    ar=self._get(con,'asr_result',rid,False);item.update(bundle_id=run['bundle_id'],view_id=run['view_id'],state=ar['state'] if ar else 'started_result_missing')
                    if ar and ar.get('derivation_id'):item['derivation']=self._get(con,'asr_derivation',ar['derivation_id'])
                asrs.append(item)
            result['asrs']=asrs;return result
