import os
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_demo_cbom_validates_against_cyclonedx_schema(demo):
    pytest.importorskip("jsonschema")
    pytest.importorskip("referencing")
    if not os.path.exists(os.path.join(ROOT, "schemas", "cyclonedx-1.6", "bom-1.6.schema.json")):
        pytest.skip("vendored CycloneDX schema not present")
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import validate_cbom
    from aegis.evidence.cbom import build_cbom
    s, _, _ = demo
    errors = validate_cbom.validate(build_cbom(s))
    assert not errors, "CBOM schema errors:\n" + "\n".join(
        f"  {'/'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message}" for e in errors[:20])
