"""Rescore saved observations after static_text oracle correction; no new provider use."""
import json
from types import SimpleNamespace
from review import Review

args=SimpleNamespace(expected='expected-epoch0.json',out='rescore-r1.json',sha='9ef5e42777591712367da9ba59a7cd1710ad55d6')
r=Review(args)
saved=json.load(open('results-r1-docker-c.json'))
totals=[]
for domain in sorted(r.expected['companies']):
    data=saved['artifacts'][domain]
    correct=r.citation_checks(domain,data['dossier'],data['calls'])
    units=r.cost_checks(domain,data['dossier'],data['calls'])
    totals.append({'domain':domain,'correct_fields':correct,'units':units})
r.artifacts={'comparison':{'companies':totals,'correct_fields':sum(x['correct_fields'] for x in totals),'units':sum(x['units'] for x in totals),'metric':'local proxy: units per independently correct field'},'correction':'Original oracle used text, but mock search/extract use static_text when provided. Same corpus hashes, same captured results, no changed pricing or workload.'}
r.save()
print(json.dumps(r.artifacts,indent=2))
