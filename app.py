import os, json, time, uuid, threading
from flask import Flask, request, Response, jsonify
app = Flask(__name__)
TOKEN = os.environ.get("TUNNEL_TOKEN", "feier-tunnel-2026")
pending = {}
results = {}
lock = threading.Lock()
@app.route("/health")
def health():
    with lock: alive = time.time() - pending.get("_last_poll", 0) < 15
    return {"ok": True, "service": "feier-bridge-relay", "vm_connected": alive}
@app.route("/poll")
def poll():
    if request.headers.get("X-Token") != TOKEN: return "", 401
    deadline = time.time() + 25
    while time.time() < deadline:
        with lock:
            pending["_last_poll"] = time.time()
            for rid, job in list(pending.items()):
                if rid.startswith("_"): continue
                if not job.get("sent"):
                    job["sent"] = True
                    return jsonify({"id": rid, "method": job["method"], "path": job["path"], "headers": job["headers"], "body": job["body"]})
        time.sleep(0.2)
    return jsonify({})
@app.route("/result/<rid>", methods=["POST"])
def result(rid):
    if request.headers.get("X-Token") != TOKEN: return "", 401
    with lock: results[rid] = request.get_json(force=True)
    return {"ok": True}
@app.route("/", defaults={"path": ""}, methods=["GET","POST","PUT","DELETE","OPTIONS"])
@app.route("/<path:path>", methods=["GET","POST","PUT","DELETE","OPTIONS"])
def proxy(path):
    rid = uuid.uuid4().hex
    with lock:
        pending[rid] = {"method": request.method, "path": "/" + path + (("?" + request.query_string.decode()) if request.query_string else ""), "headers": {k:v for k,v in request.headers if k.lower() not in ("host","content-length")}, "body": request.get_data().decode("utf-8", "surrogateescape")}
    deadline = time.time() + 55
    while time.time() < deadline:
        with lock:
            if rid in results:
                r = results.pop(rid); pending.pop(rid, None)
                return Response(r["body"].encode("utf-8", "surrogateescape"), status=r["status"], headers={k:v for k,v in r["headers"].items() if k.lower() not in ("transfer-encoding","content-encoding","content-length")})
        time.sleep(0.2)
    with lock: pending.pop(rid, None)
    return {"ok": False, "error": "vm timeout"}, 502
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), threaded=True)
