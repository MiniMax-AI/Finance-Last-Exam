"""Split rubric 'reference' fields into a separate grader_reference.json and merge them back at grading time.

split_reference(rubric) -> (rubric_without_reference, grader_reference)
attach_reference(rubric_without_reference, grader_reference) -> rubric with the identical 'reference' fields
    Hard checks (raise before any judge call): every id exists in the rubric, no duplicate or empty
    entries, and the rubric must not still carry a 'reference' field (single source of truth).
"""
from __future__ import annotations

import copy
import hashlib
import json

NO_REF = "—"


def split_reference(rubric: dict) -> tuple[dict, dict]:
    clean = copy.deepcopy(rubric)
    entries = {}
    for it in clean["items"]:
        if "reference" not in it:
            continue
        ref = it.pop("reference")
        if ref and ref != NO_REF:
            entries[it["id"]] = ref
        else:
            entries[it["id"]] = None  # keep the explicit 'no reference' marker so the round trip is exact
    gref = {
        "note": "Grader-only reference values per rubric item. Inserted by the grading script under each item; "
                "the judge does not need to open this file.",
        "items": {k: ({"reference": v} if v is not None else {"reference": NO_REF}) for k, v in entries.items()},
    }
    return clean, gref


def attach_reference(rubric: dict, gref: dict) -> dict:
    ids = [it["id"] for it in rubric["items"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate item ids in rubric")
    for it in rubric["items"]:
        if "reference" in it:
            raise ValueError(f"rubric item {it['id']} still has a 'reference' field; keep references in one place only")
    stray = sorted(set(gref["items"]) - set(ids))
    if stray:
        raise ValueError(f"grader_reference ids not in rubric: {stray}")
    missing = [i for i in ids if i not in gref["items"]]
    if missing:
        raise ValueError(f"rubric items without a grader_reference entry (use '—' for none): {missing}")
    for k, v in gref["items"].items():
        r = v.get("reference") if isinstance(v, dict) else None
        if not isinstance(r, str) or not r.strip():
            raise ValueError(f"grader_reference {k} is empty or not a string")
    out = copy.deepcopy(rubric)
    for it in out["items"]:
        if it["id"] in gref["items"]:
            # re-insert at the original key position: immediately after 'zero' when present is irrelevant for
            # build_prompt (it reads by key), but keep dict order stable for byte-identical dumps
            it["reference"] = gref["items"][it["id"]]["reference"]
    return out


def sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
