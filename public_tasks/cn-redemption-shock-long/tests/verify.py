"""Check submitted deliverables and aggregate a trusted rubric judgment if supplied.

The LLM judge does NOT run inside this verifier container. It runs outside the
sandbox (in full agentic/sandbox mode with file inspection and LibreOffice
recalculation via recalc_xlsx.py); its verdict is injected through the
RUBRIC_JUDGE_RESULT environment variable and must carry an artifact manifest
digest that matches the submitted files byte for byte.

Scoring (Finance Last Exam — Dual-Track Hard-Gated Protocol):
  ungated    = sum(weight of scored items passed) / sum(weight of live scored items)
  gate_pass  = all(item passed for item in hard_gates)
  gated      = ungated if gate_pass else 0.0
  reward     = gated
  pass_share = scored items passed / live scored items

Items with scored=false are mechanical checks reported in nonscored_failed and
never enter the denominator. An item may be marked na when its applicability
condition is not met; na items leave the denominator.
"""
import argparse
import hashlib
import json
import pathlib
import xml.etree.ElementTree as ET
import zipfile

SHEET_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


# --------------------------------------------------------------------------- artifacts
def submission_files(root):
    return [p for p in sorted(root.rglob("*")) if p.is_file() and not p.is_symlink()]


def manifest_digest(root):
    """sha256 over 'relpath  sha256' lines for all regular files under root."""
    lines = [
        f"{p.relative_to(root).as_posix()}  {hashlib.sha256(p.read_bytes()).hexdigest()}"
        for p in submission_files(root)
    ]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def _zip_ok(path, required, root_tag):
    if path.is_symlink() or not path.is_file():
        return False, "not a regular file"
    if path.stat().st_size > 256 * 1024 * 1024:
        return False, "exceeds the 256 MiB input limit"
    try:
        with zipfile.ZipFile(path) as z:
            names = {i.filename for i in z.infolist()}
            if not required.issubset(names):
                return False, "missing OOXML package parts"
            ET.fromstring(z.read(root_tag))
        return True, "readable OOXML package"
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, ET.ParseError) as exc:
        return False, f"could not be parsed ({type(exc).__name__})"


def check_workbook(path, require_formula):
    ok, why = _zip_ok(path, {"[Content_Types].xml", "xl/workbook.xml"}, "xl/workbook.xml")
    if not ok:
        return False, why
    if not require_formula:
        return True, "readable XLSX"
    try:
        with zipfile.ZipFile(path) as z:
            for name in {i.filename for i in z.infolist()}:
                if not (name.startswith("xl/worksheets/sheet") and name.endswith(".xml")):
                    continue
                sheet = ET.fromstring(z.read(name))
                if sheet.tag != SHEET_NS + "worksheet":
                    continue
                if any((f.text or "").strip() for f in sheet.iter(SHEET_NS + "f")):
                    return True, "readable XLSX with a formula"
        return False, "workbook contains no worksheet formula"
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, ET.ParseError) as exc:
        return False, f"could not be parsed ({type(exc).__name__})"


def check_ooxml(path, kind):
    part = "word/document.xml" if kind == "docx" else "ppt/presentation.xml"
    return _zip_ok(path, {"[Content_Types].xml", part}, part)


def check_pdf(path):
    if path.is_symlink() or not path.is_file():
        return False, "not a regular file"
    try:
        blob = path.read_bytes()
    except OSError as exc:
        return False, f"unreadable ({type(exc).__name__})"
    if not blob.startswith(b"%PDF-"):
        return False, "missing PDF header"
    if b"%%EOF" not in blob[-4096:]:
        return False, "missing PDF trailer"
    return True, "readable PDF"


def check_one(path, require_formula):
    ext = path.suffix.lower().lstrip(".")
    if ext in ("xlsx", "xlsm"):
        return check_workbook(path, require_formula)
    if ext in ("docx", "pptx"):
        return check_ooxml(path, ext)
    if ext == "pdf":
        return check_pdf(path)
    if path.stat().st_size > 0:
        return True, f"readable .{ext} file"
    return False, "empty file"


def inspect(root, spec):
    """For each declared artifact group, find a matching file and validate it."""
    result = {}
    for group in spec["groups"]:
        name, exts = group["name"], [e.lower() for e in group["ext"]]
        dirs = group.get("dirs") or []
        pools = [root / d for d in dirs] if dirs else [root]
        pools = [p for p in pools if p.is_dir()]
        hits = [
            p
            for pool in pools
            for p in submission_files(pool)
            if p.suffix.lower() in exts and not p.name.startswith("~$")
        ]
        if not hits:
            where = "/".join(dirs) if dirs else "."
            result[name] = (False, f"no {' or '.join(exts)} found under {where}")
            continue
        hits.sort(key=lambda p: exts.index(p.suffix.lower()))
        req_formula = bool(group.get("require_formula"))
        first_why = None
        chosen = None
        for hit in hits:
            ok, why = check_one(hit, req_formula)
            if first_why is None:
                first_why = f"{hit.relative_to(root).as_posix()}: {why}"
            if ok:
                chosen = (True, f"{hit.relative_to(root).as_posix()}: {why}")
                break
        result[name] = chosen if chosen is not None else (False, first_why)
    return result


# --------------------------------------------------------------------------- scoring
def load_rubric(here):
    """Accept flat list (rubric_v4.json) or full dict (rubric_full.json)."""
    for name in ("rubric_v4.json", "rubric_full.json", "rubric.json"):
        f = here / name
        if f.is_file():
            raw = json.loads(f.read_text(encoding="utf-8"))
            items = raw if isinstance(raw, list) else raw.get("items", [])
            out = []
            for r in items:
                role = str(r.get("role", ""))
                scored = r.get("scored")
                if scored is None:
                    scored = role.startswith("Scored")
                out.append(
                    {
                        "id": r["id"],
                        "weight": r.get("weight"),
                        "scored": bool(scored),
                        "critical": bool(r.get("critical", False)),
                        "not_in_prompt": bool(r.get("not_in_prompt", False)),
                    }
                )
            full = here / "rubric_full.json"
            if full.is_file() and name != "rubric_full.json":
                fr = json.loads(full.read_text(encoding="utf-8"))
                fitems = fr if isinstance(fr, list) else fr.get("items", [])
                crit = {r["id"] for r in fitems if r.get("critical")}
                nip = {r["id"] for r in fitems if r.get("not_in_prompt")}
                for r in out:
                    r["critical"] = r["critical"] or (r["id"] in crit)
                    r["not_in_prompt"] = r["not_in_prompt"] or (r["id"] in nip)
            return out
    raise SystemExit("rubric_v4.json / rubric_full.json not found next to verify.py")


def _weighted_subset(items, res):
    total = sum(r["weight"] for r in items)
    if not total:
        return None
    earned = sum(r["weight"] for r in items if res[r["id"]]["pass"])
    return round(earned / total, 4)


def aggregate(rubric, judgment, hard_gates=None):
    rules = {r["id"]: r for r in rubric}
    got = judgment["items"]
    ids = [g["id"] for g in got]
    if len(got) != len(rubric) or len(set(ids)) != len(ids) or set(ids) != set(rules):
        raise ValueError("Judge result must contain every rubric ID exactly once.")
    for g in got:
        if type(g.get("pass")) is not bool:
            raise ValueError(f"Item {g['id']}: pass must be a JSON boolean.")
        if "na" in g and type(g["na"]) is not bool:
            raise ValueError(f"Item {g['id']}: na must be a JSON boolean.")

    res = {g["id"]: g for g in got}
    scored = [r for r in rubric if r["scored"]]
    live = [r for r in scored if not res[r["id"]].get("na")]
    if not live:
        raise ValueError("Every scored item is na; nothing to score.")

    total = sum(r["weight"] for r in live)
    if not total:
        raise ValueError("Scored item weights sum to zero.")
    earned = sum(r["weight"] for r in live if res[r["id"]]["pass"])
    passed = sum(1 for r in live if res[r["id"]]["pass"])

    gate_ids = list(hard_gates) if hard_gates else sorted(r["id"] for r in scored if r.get("critical"))
    for gid in gate_ids:
        if gid in res and res[gid].get("na"):
            raise ValueError(f"Hard gate {gid} cannot be marked na.")
    failed_gates = sorted(
        gid
        for gid in gate_ids
        if gid in res and not res[gid]["pass"]
    )
    gate_pass = len(failed_gates) == 0
    ungated = earned / total
    gated = ungated if gate_pass else 0.0

    in_prompt_live = [r for r in live if not r.get("not_in_prompt")]
    nip_live = [r for r in live if r.get("not_in_prompt")]

    out = {
        "ungated": round(ungated, 4),
        "gated": round(gated, 4),
        "ungated_100": round(ungated * 100.0, 2),
        "gated_100": round(gated * 100.0, 2),
        "gate_pass": gate_pass,
        "hard_gates": gate_ids,
        "failed_gates": failed_gates,
        "pass_share": round(passed / len(live), 4),
        "scored_total": len(scored),
        "scored_live": len(live),
        "weight_total": total,
        "na_count": sum(1 for g in got if g.get("na")),
        "nonscored_failed": sorted(
            r["id"]
            for r in rubric
            if not r["scored"] and not res[r["id"]]["pass"] and not res[r["id"]].get("na")
        ),
    }
    ip_w = _weighted_subset(in_prompt_live, res)
    nip_w = _weighted_subset(nip_live, res)
    if ip_w is not None:
        out["in_prompt_weighted"] = ip_w
    if nip_w is not None:
        out["not_in_prompt_weighted"] = nip_w
    return out


# --------------------------------------------------------------------------- judgment
def load_judgment(value):
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        path = pathlib.Path(value)
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
        raise


# --------------------------------------------------------------------------- io
def write_json(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission-dir", type=pathlib.Path, required=True)
    ap.add_argument("--log-dir", type=pathlib.Path, required=True)
    ap.add_argument("--judge-result", help="Trusted verifier input JSON supplied by the evaluator")
    ap.add_argument(
        "--print-manifest",
        action="store_true",
        help="Print the artifact manifest digest and exit (for the out-of-sandbox judge)",
    )
    args = ap.parse_args()

    if args.print_manifest:
        print(manifest_digest(args.submission_dir))
        return

    here = pathlib.Path(__file__).parent
    spec = json.loads((here / "artifact_spec.json").read_text(encoding="utf-8"))
    args.log_dir.mkdir(parents=True, exist_ok=True)
    (args.log_dir / "reward.json").unlink(missing_ok=True)

    checks = inspect(args.submission_dir, spec)
    digest = manifest_digest(args.submission_dir)
    artifact_valid = int(all(ok for ok, _ in checks.values()))

    rewards = {"reward": artifact_valid, "artifact_valid": artifact_valid}
    for key, (ok, _) in checks.items():
        rewards[f"{key}_valid"] = int(ok)
    receipt = {
        "artifact_valid": bool(artifact_valid),
        "checks": {k: {"pass": bool(v[0]), "detail": v[1]} for k, v in checks.items()},
        "artifacts_sha256": digest,
        "rubric_scored": False,
    }
    grader_cfg = {}
    grader_cfg_path = here / "grader_config.json"
    if grader_cfg_path.is_file():
        grader_cfg = json.loads(grader_cfg_path.read_text(encoding="utf-8"))
        receipt["grader_config"] = grader_cfg

    if args.judge_result:
        judgment = load_judgment(args.judge_result)
        rubric = load_rubric(here)
        if not artifact_valid:
            raise ValueError("Rubric judgment requires valid deliverables.")
        if judgment.get("artifacts_sha256") != digest:
            raise ValueError("Judge result does not match the submitted artifacts.")
        agg = aggregate(rubric, judgment, hard_gates=grader_cfg.get("hard_gates"))
        # Harbor 1.4 requires strictly numeric (int/float) values in reward.json;
        # full structured details (including gate ID lists) live in verification.json.
        for k, v in agg.items():
            if isinstance(v, bool):
                rewards[k] = int(v)
            elif isinstance(v, (int, float)):
                rewards[k] = v
        rewards["hard_gate_count"] = len(agg.get("hard_gates") or [])
        rewards["failed_gate_count"] = len(agg.get("failed_gates") or [])
        rewards["nonscored_failed_count"] = len(agg.get("nonscored_failed") or [])
        rewards["reward"] = agg["gated"]
        receipt.update(
            rubric_scored=True,
            grader=judgment.get("grader"),
            scoring=agg,
            gate_pass=agg["gate_pass"],
            hard_gates=agg["hard_gates"],
            failed_gates=agg["failed_gates"],
            nonscored_failed=agg["nonscored_failed"],
        )

    write_json(args.log_dir / "verification.json", receipt)
    write_json(args.log_dir / "reward.json", rewards)


if __name__ == "__main__":
    main()
