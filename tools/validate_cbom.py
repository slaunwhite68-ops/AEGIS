"""Validate an AEGIS CBOM export against the official OWASP CycloneDX 1.6 JSON schema.

The schema and its two referenced schemas (spdx, jsf) are vendored under schemas/cyclonedx-1.6/ so validation
works offline. Usage:
    python tools/validate_cbom.py path/to/cbom.cdx.json      # validate a file
    python tools/validate_cbom.py --demo                     # build a demo CBOM and validate it
Exit status 0 = valid, 1 = invalid, 2 = cannot validate (jsonschema missing). Requires `jsonschema` (dev only;
not needed to run AEGIS itself): pip install jsonschema
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SCHEMA_DIR = os.path.join(ROOT, "schemas", "cyclonedx-1.6")
MAIN = os.path.join(SCHEMA_DIR, "bom-1.6.schema.json")


def _validator():
    try:
        from jsonschema import Draft7Validator
        from referencing import Registry, Resource
        from referencing.jsonschema import DRAFT7
    except ImportError as e:
        print(f"cannot validate: {e.name} is not installed (pip install jsonschema referencing)", file=sys.stderr)
        sys.exit(2)
    if not os.path.exists(MAIN):
        print(f"cannot validate: vendored schema not found at {MAIN}", file=sys.stderr)
        sys.exit(2)
    reg = Registry()
    for fn in os.listdir(SCHEMA_DIR):
        if fn.endswith(".json"):
            doc = json.load(open(os.path.join(SCHEMA_DIR, fn)))
            res = Resource.from_contents(doc, default_specification=DRAFT7)
            reg = reg.with_resource(doc.get("$id", fn), res)
            reg = reg.with_resource(fn, res)  # also resolvable by bare filename ($ref uses file names)
    schema = json.load(open(MAIN))
    return Draft7Validator(schema, registry=reg)


def validate(doc):
    v = _validator()
    errors = sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))
    return errors


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "--demo":
        import tempfile
        os.environ.setdefault("AEGIS_HOME", tempfile.mkdtemp())
        sys.path[:0] = [ROOT, os.path.join(ROOT, "SOURCE")]
        from aegis.core.db import Store
        from aegis.demo.dataset import load_demo
        from aegis.core.paths import data_dir
        from aegis.evidence.cbom import build_cbom
        s = Store()
        load_demo(s, data_dir() / "cbom_demo")
        doc = build_cbom(s)
        label = "demo CBOM"
    else:
        doc = json.load(open(argv[0]))
        label = argv[0]
    errors = validate(doc)
    if not errors:
        print(f"VALID: {label} conforms to CycloneDX {doc.get('specVersion')} "
              f"({len(doc.get('components', []))} components, {len(doc.get('dependencies', []))} dependency groups)")
        return 0
    print(f"INVALID: {label} ({len(errors)} error(s))")
    for e in errors[:40]:
        loc = "/".join(str(p) for p in e.absolute_path) or "(root)"
        print(f"  at {loc}: {e.message}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
