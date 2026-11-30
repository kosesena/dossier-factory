"""Idle restart helper. Kill only an explicitly supplied reviewer-owned container.

Call from a driver which has prepared a temporal sequence, token and original replay.
Tokens remain in memory; returned result contains comparisons, not credentials.
In-flight/reset/import scenarios require orchestration on the named candidate.
"""
import json
import subprocess
import time
from urllib.parse import urlencode


def observable(review, domain, times, dates):
    paths=['/dossiers',f'/dossiers/{domain}',f'/dossiers/{domain}/history','/changes?limit=200']
    paths += [f'/dossiers/{domain}?'+urlencode({'as_of':t}) for t in times]
    paths += [f'/dossiers/{domain}/values?'+urlencode({'as_of':t,'true_at':d}) for t in times for d in dates]
    return {path:review.request('GET',path)[:2] for path in paths}


def idle_restart(review, container, domain, times, dates):
    if not container.startswith('s3-verify-'):
        raise ValueError('Only an explicitly reviewer-owned s3-verify-* container is allowed')
    before=observable(review,domain,times,dates)
    inspect=subprocess.run(['/usr/local/bin/docker','inspect','--format','{{.Id}}',container],check=True,text=True,capture_output=True,timeout=5)
    exact_id=inspect.stdout.strip()
    subprocess.run(['/usr/local/bin/docker','kill','--signal=KILL',exact_id],check=True,capture_output=True,timeout=10)
    began=time.monotonic()
    subprocess.run(['/usr/local/bin/docker','start',exact_id],check=True,capture_output=True,timeout=15)
    while time.monotonic()-began<60:
        try:
            if review.request('GET','/health',token=False)[:2]==(200,{'status':'ok'}):
                break
        except (OSError,ValueError):
            pass
        time.sleep(.2)
    elapsed=time.monotonic()-began
    review.record('S3 Restarts/G9','restart healthy within60s',elapsed<=60,elapsed)
    after=observable(review,domain,times,dates)
    for path in before:
        review.record('S3 Restarts/G9','idle restart identical '+path,before[path]==after[path])
    return {'container_id':exact_id,'healthy_seconds':elapsed,'answer_count':len(before)}
