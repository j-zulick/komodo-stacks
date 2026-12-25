"""Deploy real stacks through Komodo 2.3.4 with a script key, upgrade to 2.4.0, and deploy them again. Fails if a route or a right changes."""
import json, os, secrets, string, subprocess as sp, sys, time, urllib.request, urllib.error
U = "http://127.0.0.1:9120"
ENV = dict(os.environ, DBPW=secrets.token_hex(16), JWT=secrets.token_hex(32), HOOK=secrets.token_hex(32), ADMINPW=secrets.token_hex(16))
bad = []
def fill(t, **v): return json.loads(string.Template(t).substitute(ENV, **v))  # values made at run time go into ${NAME}
def sh(c, **k): return sp.run(c, shell=True, text=True, capture_output=True, env=ENV, **k)
def up(v):
    ENV["V"] = v; r = sh("docker compose -p kom -f rehearsal/komodo.yaml up -d")
    if r.returncode: sys.exit(r.stderr[-1500:])
    for _ in range(90):
        try: urllib.request.urlopen(U, timeout=3); return
        except Exception: time.sleep(2)
    sys.exit("no answer " + sh("docker logs --tail 40 kom-core-1 2>&1").stdout[-3000:])
def call(path, typ, params, h):
    q = urllib.request.Request(f"{U}/{path}", json.dumps({"type": typ, "params": params}).encode(), {"Content-Type": "application/json", **h})
    try:
        with urllib.request.urlopen(q, timeout=120) as r: return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:300]
def need(x):
    if x[0] != 200: sys.exit(f"setup step failed: {x}")
    return x[1]
def admin():
    r = need(call("auth/login", "LoginLocalUser", fill('{"username": "rehearsal", "password": "${ADMINPW}"}'), {}))
    return {"Authorization": (r.get("data") or r)["jwt"]}
def ok(c, t):
    print(("ok: " if c else "WRONG: ") + t, flush=True)
    if not c: bad.append(t)
def boxes(): return {l.split()[0]: l.split()[1] for l in sh("docker ps --no-trunc --format '{{.Names}} {{.ID}}'").stdout.splitlines() if not l.startswith("kom-")}
def deploy(s):
    c, u = call("execute", "DeployStack", {"stack": s}, KEY)
    if c != 200: return False, f"{c} {u}"
    i = u["_id"]["$oid"]
    for _ in range(90):
        u = need(call("read", "GetUpdate", {"id": i}, A))
        if u["status"] == "Complete": return u["success"], " | ".join(f"{l['stage']}: {(l['stdout'] + l['stderr'])[-250:]}" for l in u["logs"] if not l["success"])
        time.sleep(2)
    return False, "never finished"
def states(): time.sleep(25); return {s["name"]: s["info"]["state"] for s in need(call("read", "ListStacks", {}, KEY))}
def services(): return {n: [(s["service"], (s.get("container") or {}).get("state")) for s in need(call("read", "ListStackServices", {"stack": n}, KEY))] for n in ("by-repo", "by-ui", "imported")}

up("2.3.4"); time.sleep(8); A = admin()
sid = need(call("write", "CreateServer", {"name": "ci", "config": {"address": "https://periphery:8120", "enabled": True}}, A))["_id"]["$oid"]
need(call("write", "CreateVariable", fill('{"name": "REH_TOKEN", "value": "made-up-value", "is_secret": ${YES}}', YES="true"), A))
sh("sudo mkdir -p /etc/komodo/imported")
sp.run("sudo tee /etc/komodo/imported/docker-compose.yaml >/dev/null", shell=True, input="services:\n  web:\n    image: redis:7-alpine\n", text=True)
sh("cd /etc/komodo/imported && docker compose -p docker up -d")
S = {"by-repo": {"server_id": sid, "repo": os.environ["GITHUB_REPOSITORY"], "branch": os.environ["GITHUB_REF_NAME"], "run_directory": "rehearsal/app", "file_paths": ["compose.yaml"], "auto_pull": True, "environment": "PORT_IN=7001\nTOKEN_CHECK=[[REH_TOKEN]]\n"},
     "by-ui": {"server_id": sid, "file_contents": "services:\n  app:\n    build:\n      context: .\n      dockerfile_inline: |\n        FROM redis:7-alpine\n        RUN echo hello > /word\n    restart: unless-stopped\n", "run_build": True, "auto_pull": True, "environment": "WORD=hello\n", "pre_deploy": {"path": "", "command": "echo before"}},
     "imported": {"server_id": sid, "files_on_host": True, "run_directory": "/etc/komodo/imported", "file_paths": ["docker-compose.yaml"], "project_name": "docker"},
     "hidden": {"server_id": sid, "file_contents": "services:\n  x:\n    image: redis:7-alpine\n"}}
ids = {n: need(call("write", "CreateStack", {"name": n, "config": c}, A))["_id"]["$oid"] for n, c in S.items()}
bot = need(call("write", "CreateServiceUser", {"username": "bot", "description": "script key"}, A))["_id"]["$oid"]
for n, lvl in (("by-repo", "Write"), ("by-ui", "Execute"), ("imported", "Execute")):
    need(call("write", "UpdatePermissionOnTarget", {"user_target": {"type": "User", "id": bot}, "resource_target": {"type": "Stack", "id": ids[n]}, "permission": lvl}, A))
k = need(call("write", "CreateApiKeyForServiceUser", {"user_id": bot, "name": "bot", "expires": 0}, A)); HEAD = '{"X-Api-Key": "${NAME}", "X-Api-Secret": "${WORD}"}'; KEY = fill(HEAD, NAME=k["key"], WORD=k["secret"])
RIGHTS = [("read", "ListStacks", {}), ("read", "GetStack", {"stack": "by-repo"}), ("read", "GetStack", {"stack": "hidden"}), ("read", "ListUsers", {}), ("execute", "DeployStack", {"stack": "hidden"}), ("execute", "DestroyStack", {"stack": "hidden"}), ("execute", "PruneImages", {"server": "ci"}),
          ("write", "UpdateStack", {"id": "by-repo", "config": {"auto_pull": True}}), ("write", "UpdateStack", {"id": "by-ui", "config": {"auto_pull": True}}), ("write", "CreateStack", {"name": "probe", "config": {}}), ("write", "CreateVariable", {"name": "PROBE", "value": "x"})]
def may(w, t, p):  # 2.3.4 answers 200 to an execution it then refuses, and writes the refusal in the record; 2.4.0 refuses at once
    c, u = call(w, t, dict(p, name=p["name"] + secrets.token_hex(3)) if "name" in p else p, KEY)
    if c != 200: return "refused"
    if w != "execute": return "allowed"
    for _ in range(60):
        u = need(call("read", "GetUpdate", {"id": u["_id"]["$oid"]}, A))
        if u["status"] == "Complete": return "refused" if "permission" in json.dumps(u["logs"]).lower() else "allowed"
        time.sleep(1)
    return "never finished"
def rights(): return [(t, json.dumps(p), may(w, t, p)) for w, t, p in RIGHTS]
def wrongsecret(): return call("auth/manage", "CreateApiKey", {"name": "probe", "expires": 0}, fill(HEAD, NAME=k["key"], WORD="wrong"))[0]
print("== on 2.3.4")
for n in ("by-repo", "by-ui"): r = deploy(n); ok(r[0], f"{n} deploys with the script key {r[1]}")
b0 = boxes()
for n in ("by-repo", "by-ui"): r = deploy(n); ok(r[0], f"{n} deploys a second time {r[1]}")
b1 = boxes(); print("a deploy without changes kept the same container on 2.3.4:", {n: b1.get(n) == i for n, i in b0.items()})
s1, v1, r1, b1 = states(), services(), rights(), boxes(); print(s1, v1)
for x in r1: print("  ", *x)
print("known key name, wrong secret, /auth/manage ->", wrongsecret())
print("== upgrade to 2.4.0"); up("2.4.0")
health = lambda: sh("docker inspect -f '{{.State.Health.Status}}' kom-core-1 kom-periphery-1").stdout.split() == ["healthy"] * 2
for _ in range(60):
    if health(): break
    time.sleep(2)
ok(health(), "Core and agent healthy")
A = admin(); ok(True, "password sign-in works")
ok(boxes() == b1, "the upgrade restarted no stack"); s2, v2 = states(), services(); ok({n: s2[n] for n in s1} == s1, f"stack states as before {s2}"); ok(v2 == v1, f"services as before {v2}")
r2 = rights(); ok(r2 == r1, "script key: same rights, no more")
for a, b in zip(r1, r2):
    if a != b: print("   changed:", a, b)
c = wrongsecret(); ok(c in (401, 403), f"known key name with a wrong secret is refused ({c})")
for n in ("by-repo", "by-ui"): r = deploy(n); ok(r[0], f"{n} deploys again {r[1]}")
b2 = boxes(); print("a deploy without changes kept the same container:", {n: b2.get(n) == i for n, i in b1.items()})
ok("TOKEN_CHECK=made-up-value" in sh("docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' by-repo-web-1").stdout, "the secret variable still reaches the container")
need(call("write", "UpdateStack", {"id": "by-repo", "config": {"environment": "PORT_IN=7002\nTOKEN_CHECK=[[REH_TOKEN]]\n"}}, KEY)); r = deploy("by-repo"); ok(r[0], f"a changed setting deploys {r[1]}")
ok("7002" in sh("docker inspect -f '{{json .Config.Cmd}}' by-repo-web-1").stdout, "and reaches the container")
r = deploy("imported"); ok(r[0], f"the imported stack deploys {r[1]}"); print(states())
print("Core warnings:\n" + sh("docker logs kom-core-1 2>&1 | grep -iE 'warn|error' | tail -15").stdout)
print("FAILED: " + "; ".join(bad) if bad else "PASSED"); sys.exit(bool(bad))
