"""Real accepted-S1 export -> candidate-S2 upgrade, credentials retained only in RAM.

The browser continuation is a separate same-origin UI scenario. This driver establishes
the actual old-state provenance and exact retry responses before testing the browser.
"""
import argparse
import json
from types import SimpleNamespace
from http_base import Review, FIXTURE
from selection_oracle import FIELDS, select, value_key

def imported_candidates(previous, researched_at):
    """Refined D2-4: field-local (value,URL), first stored citation wins."""
    seen=set();candidates=[]
    for citation in previous['citations']:
        identity=(value_key(previous['value']),citation['url'])
        if identity in seen:continue
        seen.add(identity)
        candidates.append({'value':previous['value'],**citation,'kind':None,
                           'published_at':None,'retrieved_at':researched_at})
    return candidates

def main(args):
    common={'expected':args.expected,'mock':args.mock,'sha':args.sha}
    old=Review(SimpleNamespace(**common,service=args.stage1,out=args.out+'.old-unused'))
    new=Review(SimpleNamespace(**common,service=args.stage2,out=args.out))
    old.reset()
    original,ready,_=old.build(args.domain,key='upgrade-create-lost')
    token=old.token
    # Stage1 is the accepted unchanged image. No full export is persisted.
    exported=old.expect('GET','/_test/export',200,token=False)
    before=len(old.calls())
    new.expect('POST','/_test/import',204,exported,token=False)
    new.token=token
    imported=new.expect('GET','/dossiers/'+args.domain,200)
    for key in ('dossier_id','domain','state','researched_at','spent_units'):
        new.record('S2 upgrade/S1§10','preserve '+key,imported[key]==ready[key])
    for field in FIELDS:
        previous=ready['fields'][field]
        candidates=imported_candidates(previous,ready['researched_at'])
        expected=select(candidates)
        new.record('S2 upgrade/D2-4',field+' candidates and independent reselection',imported['fields'][field]==expected,imported['fields'][field],expected)
    replay=new.expect('POST','/dossiers',200,{'domain':args.domain},key='upgrade-create-lost')
    new.record('S1§7/S2 upgrade','old lost-response retry exactly preserved',replay==original,replay,original)
    new.record('S2 upgrade/S1§10','import/read/replay no calls',len(new.calls())==before)
    new.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)
    stage2_export=new.expect('GET','/_test/export',200,token=False)
    new.expect('POST','/_test/import',204,stage2_export,token=False)
    repeated=new.expect('GET','/dossiers/'+args.domain,200)
    new.record('S1§10','stage2 export roundtrip preserves candidates',repeated==imported)
    new.artifacts['upgrade']={'stage1_sha':'a20e6fafc265b91862675e2b3ca908c47de09d6e','old_dossier':ready,'imported_dossier':imported,'original_response':original,'replay_response':replay}
    new.save()
    return int(any(not row['ok'] for row in new.rows))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ('stage1','stage2','mock','expected','out','sha','domain'):parser.add_argument('--'+key,required=True)
    args=parser.parse_args()
    if len(args.sha)!=40:parser.error('Full integrated SHA required')
    raise SystemExit(main(args))
