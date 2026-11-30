import time,urllib.request
end=time.monotonic()+60
while True:
    try:
        if urllib.request.urlopen('http://s1-verify-svc-r6:8081/health',timeout=2).status==200:break
    except OSError:
        if time.monotonic()>end:raise
        time.sleep(.1)
