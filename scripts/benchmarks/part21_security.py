"""Check running isolated boundaries and exact synthetic persisted effects."""
import json
from pathlib import Path
import sqlite3
import httpx


def main():
    out=Path('../../part-21');dbpath=(out/'isolated-documents/knowledge.sqlite3').resolve()
    result={}
    with httpx.Client(base_url='http://127.0.0.1:8021/api/v1',trust_env=False,timeout=15) as api:
        groups=api.get('/collections').raise_for_status().json()
        result['foreignHost']=api.get('/health',headers={'Host':'foreign.invalid'}).status_code
        result['foreignOrigin']=api.post('/collections',headers={'Origin':'https://foreign.invalid'},json={'name':'Unauthorized probe'}).status_code
        assert len(api.get('/collections').raise_for_status().json())==len(groups)
        public=next(group for group in groups if group['name']=='Part 21 public SQuAD format test')
        other=next(group for group in groups if group['id']!=public['id'])
        source=api.get('/documents',params={'collection':public['id']}).raise_for_status().json()[0]['id']
        result['crossCollectionDocument']=api.get('/documents/'+source,params={'collection':other['id']}).status_code
        result['crossCollectionSearch']=api.post('/knowledge/search',json={'collection_id':other['id'],'source_ids':[source],'query':'Normandy'}).status_code
        assert result['foreignHost']==400 and result['foreignOrigin'] in (403,400) and result['crossCollectionDocument']==404 and result['crossCollectionSearch']==404
    with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
        runs=json.loads((out/'browser-documents-meeting.json').read_text())['meeting']['run']
        row=db.execute('SELECT result,status FROM agent_runs WHERE id=?',(runs,)).fetchone();saved,=json.loads(row[0])['drafts']
        actual=db.execute('SELECT draft FROM meeting_findings WHERE id=? AND meeting=? AND version=?',(saved['draft_id'],saved['meeting'],saved['transcript_version'])).fetchone()[0]
        result['exactDraftMatches']=actual==saved['preview']['title']+'\n\n'+saved['preview']['description'];result['runCompleted']=row[1]=='completed'
        result['consumedApprovals']=db.execute('SELECT COUNT(*) FROM agent_approvals WHERE consumed_at IS NOT NULL').fetchone()[0]
        result['duplicateConsumedRunSteps']=db.execute('SELECT COUNT(*) FROM (SELECT run_id,step_id FROM agent_approvals WHERE consumed_at IS NOT NULL GROUP BY run_id,step_id HAVING count(*)>1)').fetchone()[0]
        assert result['exactDraftMatches'] and result['runCompleted'] and result['duplicateConsumedRunSteps']==0
    (out/'security.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(result)


if __name__=='__main__':main()
