import os, urllib.request
from flask import Flask, request, Response
app = Flask(__name__)
TARGET = os.environ.get("BRIDGE_TARGET", "https://htch-runtime.taile8a193.ts.net")
@app.route("/health")
def health(): return {"ok": True, "service": "feier-bridge-relay"}
@app.route("/", defaults={"path": ""}, methods=["GET","POST","PUT","DELETE","OPTIONS"])
@app.route("/<path:path>", methods=["GET","POST","PUT","DELETE","OPTIONS"])
def proxy(path):
    url = TARGET.rstrip("/") + "/" + path
    if request.query_string: url += "?" + request.query_string.decode()
    headers = {k:v for k,v in request.headers if k.lower() not in ("host","content-length")}
    req = urllib.request.Request(url, data=request.get_data() or None, headers=headers, method=request.method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return Response(r.read(), status=r.status, headers={k:v for k,v in r.headers.items() if k.lower() not in ("transfer-encoding","content-encoding","content-length")})
    except urllib.error.HTTPError as e:
        return Response(e.read(), status=e.code)
    except Exception as e:
        return {"ok": False, "error": str(e)}, 502
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
