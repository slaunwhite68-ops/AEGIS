"""Assessment exports: JSON (complete), CSV (findings), PDF (human-readable), plus a signed manifest."""
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .. import __version__
from ..core.paths import reports_dir
from ..analysis.kb import STANDARDS
from ..analysis.pqc import plan
from ..analysis.graph import build_graph, weakness_origins
from .integrity import write_manifest, LIMITS

FINDING_FIELDS = ["id", "asset_id", "asset_name", "rule_id", "title", "detection_method", "observation", "evidence_ids",
                  "ts", "confidence", "severity", "standards", "remediation", "verification", "verification_note",
                  "scan_id", "is_demo"]


def collect(store, include_demo=True):
    q = "" if include_demo else " WHERE f.is_demo=0"
    findings = store.query("SELECT f.*, a.name AS asset_name FROM findings f LEFT JOIN assets a ON a.id=f.asset_id" + q +  # nosec B608 - q is a constant filter
                           " ORDER BY CASE f.severity WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 "
                           "WHEN 'low' THEN 3 ELSE 4 END, f.id")
    for f in findings:
        f["evidence_ids"] = json.loads(f["evidence_ids"] or "[]")
        f["standards"] = json.loads(f["standards"] or "[]")
    ev_ids = sorted({e for f in findings for e in f["evidence_ids"]})
    evidence = [store.query("SELECT * FROM evidence WHERE id=?", (e,))[0] for e in ev_ids
                if store.query("SELECT 1 FROM evidence WHERE id=?", (e,))]
    scans = store.query("SELECT * FROM scans" + ("" if include_demo else " WHERE is_demo=0"))  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
    auths = store.query("SELECT * FROM authorisations")
    items, psum = plan(store, include_demo=include_demo)
    G = build_graph(store, include_demo)
    return dict(findings=findings, evidence=evidence, scans=scans, authorisations=auths, migration_plan=items,
                migration_summary=psum, weakness_origins=weakness_origins(G),
                standards={k: v for k, v in STANDARDS.items() if any(k in f["standards"] for f in findings)},
                experiments=store.query("SELECT id, ts, kind, status, claim_type, summary, verified, wall_s, source, is_demo "
                                        "FROM experiments ORDER BY ts DESC LIMIT 200"),
                contains_demo_data=any(f["is_demo"] for f in findings) or any(s["is_demo"] for s in scans))


def export_assessment(store, title="AEGIS cryptographic assessment", out_dir=None, include_demo=True, formats=("json", "csv", "pdf", "cbom")):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = Path(out_dir or reports_dir()) / f"assessment_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    data = collect(store, include_demo)
    data["meta"] = dict(title=title, generated=stamp, tool=f"AEGIS {__version__}", limits=LIMITS)
    files = []
    if "json" in formats:
        p = out / "assessment.json"
        p.write_text(json.dumps(data, indent=1, default=str))
        files.append(p)
    if "csv" in formats:
        p = out / "findings.csv"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FINDING_FIELDS, extrasaction="ignore")
            w.writeheader()
            for f in data["findings"]:
                w.writerow({**f, "evidence_ids": ";".join(f["evidence_ids"]), "standards": ";".join(f["standards"])})
        files.append(p)
        p = out / "migration_plan.csv"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            keys = ["priority", "finding", "asset_name", "kind", "usage", "observation", "rationale", "ncsc_phase",
                    "nist_status", "target", "blockers", "dependant_count", "assumption", "is_demo"]
            w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            for r in data["migration_plan"]:
                w.writerow({**r, "blockers": ";".join(r["blockers"])})
        files.append(p)
    if "cbom" in formats:
        from .cbom import build_cbom
        p = out / "cbom.cdx.json"
        p.write_text(json.dumps(build_cbom(store, include_demo), indent=1, default=str))
        files.append(p)
    if "pdf" in formats:
        p = out / "assessment.pdf"
        _pdf(p, data, title)
        files.append(p)
    summary = dict(findings=len(data["findings"]), evidence=len(data["evidence"]), plan_items=len(data["migration_plan"]),
                   contains_demo_data=data["contains_demo_data"])
    man = write_manifest(store, files, out / "manifest.json", summary)
    for p in files:
        store.add_report(p, "cbom" if p.name.startswith("cbom") else p.suffix.lstrip("."), man["manifest"]["files"][files.index(p)]["sha256"], str(out / "manifest.json"))
    return out, man


def _pdf(path, data, title):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    ss = getSampleStyleSheet()
    small = ParagraphStyle("small", parent=ss["BodyText"], fontSize=7.5, leading=9)
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28,
                            title=title, author=f"AEGIS {__version__}")
    el = [Paragraph(title, ss["Title"]),
          Paragraph(f"Generated {data['meta']['generated']} by {data['meta']['tool']}", ss["Normal"])]
    if data["contains_demo_data"]:
        el.append(Paragraph("<b>This report contains DEMONSTRATION data generated by AEGIS. It describes no real system.</b>",
                            ParagraphStyle("w", parent=ss["Normal"], textColor=colors.red)))
    sev = {}
    for f in data["findings"]:
        sev[f["severity"]] = sev.get(f["severity"], 0) + 1
    el += [Spacer(1, 8), Paragraph("Summary", ss["Heading2"]),
           Paragraph(f"Findings: {len(data['findings'])} ({', '.join(f'{k} {v}' for k, v in sev.items())}). "
                     f"Migration plan items: {len(data['migration_plan'])} (P1 {data['migration_summary']['P1']}, "
                     f"P2 {data['migration_summary']['P2']}, P3 {data['migration_summary']['P3']}). "
                     f"Scans: {len(data['scans'])}.", ss["Normal"]),
           Paragraph("Scope and authorisation", ss["Heading2"])]
    for a in data["authorisations"][-5:]:
        el.append(Paragraph(f"{a['id']} — {a['operator']} — {a['ts']}: {a['statement']} — scope {a['scope']}", small))
    el += [Paragraph("Findings", ss["Heading2"])]
    rows = [["ID", "Severity", "Asset", "Finding", "Observation", "Confidence", "Standard", "Status"]]
    for f in data["findings"][:400]:
        rows.append([f["id"], f["severity"], Paragraph(str(f["asset_name"])[:60], small), Paragraph(f["title"], small),
                     Paragraph(str(f["observation"])[:240], small), f["confidence"], Paragraph(", ".join(f["standards"]), small),
                     f["verification"]])
    t = Table(rows, colWidths=[62, 44, 110, 120, 210, 52, 90, 70], repeatRows=1)
    t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 7), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3f73")),
                           ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("GRID", (0, 0), (-1, -1), 0.25, colors.grey)]))
    el += [t, PageBreak(), Paragraph("Post-quantum migration plan", ss["Heading2"])]
    rows = [["Priority", "Asset", "Use", "Rationale", "Target", "Blockers"]]
    for r in data["migration_plan"][:300]:
        rows.append([r["priority"], Paragraph(r["asset_name"][:60], small), r["usage"], Paragraph(r["rationale"], small),
                     Paragraph(r["target"], small), Paragraph(", ".join(r["blockers"]) or "-", small)])
    t = Table(rows, colWidths=[40, 140, 70, 230, 200, 100], repeatRows=1)
    t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 7), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    el += [t, Spacer(1, 6), Paragraph("Standards cited", ss["Heading2"])]
    for k, v in data["standards"].items():
        el.append(Paragraph(f"<b>{k}</b>: {v['title']} — {v['url']} (checked: {v['status']})", small))
    el += [Paragraph("Integrity and its limits", ss["Heading2"]), Paragraph(LIMITS, small)]
    doc.build(el)
