"""Write a CycloneDX 1.5 JSON SBOM (sbom.cdx.json) for AEGIS and its installed Python dependencies.
Run with the interpreter that will build/run AEGIS. Hashes are of the installed distributions' RECORD files."""
import hashlib, json, os, sys, uuid
from datetime import datetime, timezone
import importlib.metadata as md
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)
from aegis import __version__
TOP = ["PySide6", "matplotlib", "numpy", "networkx", "cryptography", "reportlab", "fpylll", "pyinstaller"]
seen, comps, deps = set(), [], []


def walk(name):
    try:
        d = md.distribution(name)
    except md.PackageNotFoundError:
        return None
    key = d.metadata["Name"].lower()
    if key in seen:
        return f"pkg:pypi/{key}@{d.version}"
    seen.add(key)
    purl = f"pkg:pypi/{key}@{d.version}"
    rec = d.read_text("RECORD") or ""
    c = dict(type="library", name=d.metadata["Name"], version=d.version, purl=purl, **{"bom-ref": purl})
    lic = d.metadata.get("License-Expression") or d.metadata.get("License")
    if lic and len(lic) < 80:
        c["licenses"] = [dict(expression=lic) if d.metadata.get("License-Expression") else dict(license=dict(name=lic))]
    if rec:
        c["hashes"] = [dict(alg="SHA-256", content=hashlib.sha256(rec.encode()).hexdigest())]
    comps.append(c)
    sub = []
    for r in d.requires or []:
        if "extra ==" in r:
            continue
        n = r.split(";")[0].split("[")[0].strip().split(" ")[0]
        for op in "<>=!~":
            n = n.split(op)[0]
        p = walk(n.strip())
        if p:
            sub.append(p)
    deps.append(dict(ref=purl, dependsOn=sub))
    return purl


root_ref = f"pkg:generic/aegis@{__version__}"
top = [p for p in (walk(n) for n in TOP) if p]
deps.append(dict(ref=root_ref, dependsOn=top + ["pkg:generic/rsalab@phase3"]))
comps.append(dict(type="library", name="rsalab", version="phase3", purl="pkg:generic/rsalab@phase3",
                  description="in-repository research library (SOURCE/rsalab)", **{"bom-ref": "pkg:generic/rsalab@phase3"}))
bom = dict(bomFormat="CycloneDX", specVersion="1.5", serialNumber=f"urn:uuid:{uuid.uuid4()}", version=1,
           metadata=dict(timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         tools=[dict(vendor="AEGIS", name="tools/make_sbom.py", version=__version__)],
                         component=dict(type="application", name="AEGIS", version=__version__, purl=root_ref,
                                        **{"bom-ref": root_ref})),
           components=comps, dependencies=deps)
out = os.path.join(ROOT, "sbom.cdx.json")
json.dump(bom, open(out, "w"), indent=1)
print(f"{out}: {len(comps)} components")
