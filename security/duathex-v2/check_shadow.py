import json, pathlib, re, subprocess, sys
ROOT = pathlib.Path("security/duathex-v2")
LAYERS = {"security_rules","login_rules","data_rules","threat_map","launch_checklist"}
KEY = re.compile(rb"(?m)^-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{16,}")
MAX_BYTES = 1024*1024
def validate(p,repo):
    if p.get("version")!="2.0" or p.get("project")!=repo or p.get("mode")!="shadow": raise ValueError("policy identity or mode mismatch")
    if p.get("release_authorized") is not False or p.get("evidence_status")!="unverified": raise ValueError("shadow policy cannot authorize release")
    layers=p.get("layers",{})
    if not isinstance(layers,dict) or set(layers)!=LAYERS or any(not isinstance(v,list) or not v for v in layers.values()): raise ValueError("incomplete policy")
    for k in LAYERS-{"threat_map"}:
        if any(not isinstance(x,str) or not x.strip() for x in layers[k]): raise ValueError("empty or invalid control")
    for t in layers["threat_map"]:
        if not isinstance(t,dict) or t.get("status")!="unverified" or not t.get("hypothesis") or not t.get("owner"): raise ValueError("invalid threat hypothesis")
def suspicious(path):
    f=pathlib.PurePosixPath(path).name.lower()
    return f in {".env","id_rsa","id_ed25519","id_ecdsa"} or (f.startswith(".env.") and f not in {".env.example",".env.sample",".env.template"}) or f.endswith((".p12",".pfx",".key"))
def marker(data): return bool(KEY.search(data))
def main():
    validate(json.loads((ROOT/"policy.json").read_text()),sys.argv[1])
    raw=subprocess.check_output(["git","ls-files","-z"])
    paths=[p for p in raw.decode("utf-8",errors="surrogateescape").split("\0") if p]
    names=hits=checked=skipped=0
    base=pathlib.Path.cwd().resolve()
    for name in paths:
        names+=int(suspicious(name))
        path=pathlib.Path(name)
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(base) or path.stat().st_size>MAX_BYTES:
            skipped+=1; continue
        with path.open("rb") as f: data=f.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES or b"\x00" in data:
            skipped+=1; continue
        checked+=1; hits+=int(marker(data))
    print(f"Files checked: {checked}; skipped (size/binary/symlink/non-file): {skipped}; filename flags: {names}; key marker flags: {hits}")
    if names or hits: sys.exit("FAIL: review possible sensitive material locally; no values emitted")
    print("PASS: limited shadow screening only; RELEASE NOT AUTHORIZED")
if __name__=="__main__": main()
