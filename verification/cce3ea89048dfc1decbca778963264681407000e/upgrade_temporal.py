"""Real accepted S1/S2 upgrades and fixed-source S1 feed reproducibility.

Source exports/tokens remain memory-only. Expected post-refresh evidence comes from
the actual rendered wire texts, independently parsed before comparison.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode
import urllib.request

from http_base import Review,FIXTURE
from temporal_oracle import Timeline,page_version,FIELDS
from selection_oracle import timestamp
from temporal_review import canonical

ROOT=Path(__file__).resolve().parent
common=dict(mock='http://127.0.0.1:18932',expected=str(ROOT/'expected-epoch0.json'))
new=Review(SimpleNamespace(**common,service='http://127.0.0.1:18931'))
domains=sorted(new.expected['companies'])
artifacts={}

def audit(reset=False):
    request=urllib.request.Request('http://127.0.0.1:18933/_audit/'+('reset' if reset else 'log'),method='POST' if reset else 'GET')
    with urllib.request.urlopen(request,timeout=5) as response:return json.load(response).get('calls',[])

def eq(label,actual,expected):
    new.record('S3 Upgrades / §10',label,canonical(actual)==canonical(expected),actual,expected)

def imported_pages(dossier,stage):
    by_url={}
    for field in FIELDS[:-1]:
        result=dossier['fields'][field]
        if stage==1:
            found=[];seen=set()
            for cite in result['citations']:
                if cite['url'] in seen:continue
                seen.add(cite['url']);found.append(dict(value=result['value'],**cite,kind=None,published_at=None))
        else:found=result['candidates']
        for item in found:
            pub=timestamp(item['published_at'])
            start=pub.date().isoformat() if pub else None
            c={k:deepcopy(item[k]) for k in ('value','url','excerpt','provider','kind','published_at')}
            c.update(field=field,true_from=start)
            version=by_url.setdefault(c['url'],dict(url=c['url'],true_from=start,candidates=[]))
            version['candidates'].append(c)
    return list(by_url.values())

try:
    for stage,port,chosen,rounds in [(1,18934,domains,2),(2,18935,['larkspur-health.test'],1)]:
        old=Review(SimpleNamespace(**common,service=f'http://127.0.0.1:{port}'))
        old.reset();source={};original={}
        for domain in chosen:
            original[domain]=old.expect('POST','/dossiers',202,{'domain':domain},key='source-'+domain)
            source[domain]=old.terminal(domain,timeout=30)
        exported=old.expect('GET','/_test/export',200,token=False)
        digest=hashlib.sha256(json.dumps(exported,sort_keys=True).encode()).hexdigest()
        histories=[];feeds=[];wire_sets=[]
        for repeat in range(rounds):
            new.expect('POST','/_test/reset',204,FIXTURE,token=False)
            new.expect('POST','/_test/import',204,exported,token=False)
            new.token=old.token
            new.expect('POST','/_mock/reset',204,{'epoch':1},admin=True,token=False)
            audit(True)
            models={}
            for domain in chosen:
                previous=source[domain];m=Timeline(domain)
                m.add(previous['researched_at'],imported_pages(previous,stage),previous['spent_units'])
                models[domain]=m
                current=new.expect('GET','/dossiers/'+domain,200)
                eq(f'S{stage} import {domain} fields',current['fields'],m.current)
                for k in ('dossier_id','researched_at','spent_units'):
                    eq(f'S{stage} preserve {domain} {k}',current[k],previous[k])
                eq(f'S{stage} initial history {domain}',new.expect('GET',f'/dossiers/{domain}/history',200)['fields'],m.history)
                eq(f'S{stage} retry {domain}',new.expect('POST','/dossiers',200,{'domain':domain},key='source-'+domain),original[domain])
                snap=new.expect('GET',f'/dossiers/{domain}?'+urlencode({'as_of':previous['researched_at']}),200)
                eq(f'S{stage} snapshot fields {domain}',snap['fields'],m.current)
                new.expect('GET',f'/dossiers/{domain}?as_of=2026-02-28T00:00:00Z',404,code='not_found')
            eq(f'S{stage} imported feed empty',new.expect('GET','/changes',200),{'changes':[],'has_more':False})
            eq(f'S{stage} import/read/replay no provider calls',len(new.calls()),0)
            now='2026-03-02T09:00:00Z'
            new.expect('POST','/_test/clock',204,{'now':now},token=False)
            expected_feed=[];gathered={}
            for domain in chosen:
                start=len(audit());call_start=len(new.calls())
                new.expect('POST',f'/dossiers/{domain}/refresh',202,key=f'after-upgrade-{domain}')
                current=new.terminal(domain,timeout=30)
                wire=audit()[start:];pages={}
                for call in wire:
                    for item in call.get('browser_texts',[]):
                        pages[item['url']]=page_version(domain,item['url'],item['text'],call['provider'])
                gathered[domain]=list(pages.values())
                spend=sum(c['cost'] for c in new.calls()[call_start:])
                models[domain].add(now,list(pages.values()),spend)
                eq(f'S{stage} refresh fields {domain}',current['fields'],models[domain].current)
                eq(f'S{stage} refresh history {domain}',new.expect('GET',f'/dossiers/{domain}/history',200)['fields'],models[domain].history)
                for row in models[domain].feed:
                    expected_feed.append({**row,'seq':len(expected_feed)+1})
            feed=new.expect('GET','/changes?limit=200',200)
            eq(f'S{stage} every selected change exactly once round{repeat}',feed,{'changes':expected_feed,'has_more':False})
            feeds.append(feed);wire_sets.append(gathered)
            # Own-export import must preserve answers, history and feed without replaying work.
            saved=new.expect('GET','/_test/export',200,token=False)
            for _ in range(2):new.expect('POST','/_test/import',204,saved,token=False)
            eq('S3 export/import feed identical',new.expect('GET','/changes?limit=200',200),feed)
            for domain in chosen:
                eq('S3 roundtrip historical fields '+domain,new.expect('GET',f'/dossiers/{domain}?as_of=2026-03-01T09:00:00Z',200)['fields'],models[domain].snapshot(FIXTURE['now'])['fields'])
                for day in ('2020-01-01','2025-06-01','2027-01-01'):
                    eq('S3 roundtrip values '+domain+day,new.expect('GET',f'/dossiers/{domain}/values?true_at='+day,200)['fields'],models[domain].values(day,now))
        if rounds>1:
            normalized=lambda groups:{d:{p['url']:p for p in pages} for d,pages in groups.items()}
            eq('fixed S1 source export served page sets repeat',normalized(wire_sets[1]),normalized(wire_sets[0]))
            eq('fixed S1 source export feed repeat',feeds[1],feeds[0])
        artifacts['stage'+str(stage)]={'source_export_sha256':digest,'source_dossiers':source,'feeds':feeds,'rendered_versions':wire_sets}
finally:
    (ROOT/'upgrade-temporal.json').write_text(json.dumps({'candidate_sha':'cce3ea89048dfc1decbca778963264681407000e','checks':new.rows,'artifacts':artifacts},indent=2)+'\n')
print(json.dumps({'checks':len(new.rows),'failed':[r['check'] for r in new.rows if not r['ok']]}))
