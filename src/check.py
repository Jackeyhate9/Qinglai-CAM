import http.client, time, json, statistics

tests = {"hours":"15:00","arrival":"发票","parking":"30元","wifi":"Qinglai-Test",
         "location":"5分钟","food":"兰州","extras":"18:00","rooms":"398",
         "projector":"同一","facilities":"禁烟","unknown":"前台","human":"微信","urgent":"120"}
times = []
def post(data, status):
    conn = http.client.HTTPConnection("127.0.0.1",8000,timeout=3)
    try:
        start = time.perf_counter()
        conn.request("POST","/lookup",data,{"Content-Type":"application/json"})
        r = conn.getresponse()
        result = r.read().decode()
        assert r.status == status, r.status
        if status == 200:
            times.append((time.perf_counter()-start)*1000)
        return result
    finally:
        conn.close()

for _ in range(5):
    for topic, expected in tests.items():
        assert expected in post(json.dumps(dict(topic=topic)),200), topic
for bad in ["{}", "null", '{"topic":[]}', "x"*513]:
    post(bad,400)
print("PASS",len(times),"lookups + 4 invalid; median %.2f ms p95 %.2f ms max %.2f ms" %
      (statistics.median(times), sorted(times)[61],max(times)))
