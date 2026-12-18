#!/usr/bin/env python3
from __future__ import annotations
import json, re, shutil, subprocess, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

deliv_dir = Path(sys.argv[1])
prep_dir = Path(sys.argv[2])
input_dir = Path(sys.argv[3])

text_dir = prep_dir / "deliverables_text"
ws_text_dir = prep_dir / "workspace_text"
pages_dir = prep_dir / "rendered_pages"
recalc_dir = prep_dir / "recalc_xlsx"
for d in (text_dir, ws_text_dir, pages_dir, recalc_dir):
    d.mkdir(parents=True, exist_ok=True)

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"
ERR_TOKENS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}

def _para_text(p_el):
    parts = []
    for el in p_el.iter():
        if el.tag == W + "t" and el.text:
            parts.append(el.text)
        elif el.tag == W + "tab":
            parts.append("\t")
        elif el.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts).strip()

def _para_style(p_el):
    ppr = p_el.find(W + "pPr")
    if ppr is not None:
        ps = ppr.find(W + "pStyle")
        if ps is not None:
            return ps.attrib.get(W + "val", "")
    return ""

def extract_docx_markdown(path: Path):
    lines = []
    para_count = 0
    table_count = 0
    with zipfile.ZipFile(path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        body = root.find(W + "body")
        if body is None:
            return "", {"paragraphs": 0, "tables": 0, "chars": 0, "hanzi": 0}
        for child in body:
            if child.tag == W + "p":
                txt = _para_text(child)
                if not txt:
                    continue
                para_count += 1
                st = _para_style(child).lower()
                if "heading1" in st or st == "1" or "title" in st:
                    lines.append(f"\n# {txt}\n")
                elif "heading2" in st or st == "2":
                    lines.append(f"\n## {txt}\n")
                elif "heading3" in st or st == "3":
                    lines.append(f"\n### {txt}\n")
                else:
                    lines.append(txt)
            elif child.tag == W + "tbl":
                table_count += 1
                lines.append(f"\n[TABLE {table_count}]")
                for tr in child.findall(W + "tr"):
                    cells = []
                    for tc in tr.findall(W + "tc"):
                        c_parts = [_para_text(p) for p in tc.findall(W + "p")]
                        c_parts = [p for p in c_parts if p]
                        cells.append(" / ".join(c_parts).replace("\n", " ").replace("|", "\\|"))
                    if any(cells):
                        lines.append("| " + " | ".join(cells) + " |")
                lines.append("")
        for name in sorted(zf.namelist()):
            if name.startswith(("word/header", "word/footer", "word/comments", "word/footnotes")) and name.endswith(".xml"):
                try:
                    sr = ET.fromstring(zf.read(name))
                    stxts = [_para_text(p) for p in sr.iter(W + "p")]
                    stxts = [t for t in stxts if t]
                    if stxts:
                        lines.append(f"\n[{name}] " + " | ".join(stxts))
                except Exception:
                    pass
    full = "\n".join(lines).strip() + "\n"
    hanzi = len(re.findall(r"[\u4e00-\u9fff]", full))
    return full, {"paragraphs": para_count, "tables": table_count, "chars": len(full), "hanzi": hanzi}

def inspect_xlsx(path: Path, soffice_bin: str | None):
    import openpyxl
    recalc_ok = False
    val_path = path
    if soffice_bin:
        try:
            subprocess.run(
                [soffice_bin, "--headless", "--convert-to", "xlsx", "--outdir", str(recalc_dir), str(path)],
                check=True, timeout=180, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            cand = recalc_dir / path.name
            if cand.exists():
                val_path = cand
                recalc_ok = True
        except Exception:
            pass

    wb_f = openpyxl.load_workbook(path, data_only=False)
    wb_v = openpyxl.load_workbook(val_path, data_only=True)

    md_lines = [f"# Excel Workbook Inspection: {path.name}", f"- Recalculated via LibreOffice: {recalc_ok}", ""]
    total_formulas = 0
    total_numeric_literals = 0
    errors = []
    missing_cache = []
    unsafe_sumif = []
    sheets_meta = []

    for sname in wb_f.sheetnames:
        ws_f = wb_f[sname]
        ws_v = wb_v[sname] if sname in wb_v.sheetnames else ws_f
        s_fml = 0
        s_err = 0
        s_miss = 0
        full_r = ws_f.max_row or 0
        full_c = ws_f.max_column or 0
        dump_r = min(full_r, 400)
        dump_c = min(full_c, 30)
        trunc_r = max(0, full_r - dump_r)
        trunc_c = max(0, full_c - dump_c)
        trunc_note = f" [TRUNCATED: +{trunc_r} rows, +{trunc_c} cols beyond 400x30 dump]" if (trunc_r or trunc_c) else ""
        md_lines.append(f"\n## Sheet: {sname} (rows={full_r}, cols={full_c}){trunc_note}\n")

        # Audit ALL cells (never truncate formula/error/cache audit!), render up to 400x30
        for r in range(1, full_r + 1):
            row_cells = []
            non_empty = False
            in_dump_r = r <= dump_r
            for c in range(1, full_c + 1):
                fv = ws_f.cell(r, c).value
                vv = ws_v.cell(r, c).value
                coord = ws_f.cell(r, c).coordinate
                in_dump = in_dump_r and (c <= dump_c)
                if isinstance(fv, str) and fv.startswith("="):
                    total_formulas += 1
                    s_fml += 1
                    non_empty = True
                    if vv is None:
                        s_miss += 1
                        missing_cache.append(f"{sname}!{coord}")
                    elif isinstance(vv, str) and vv in ERR_TOKENS:
                        errors.append(f"{sname}!{coord}={vv} (formula: {fv})")
                        s_err += 1
                    if re.search(r"\b(?:SUMIFS?|COUNTIFS?)\s*\(", fv, re.I) and '"="&' not in fv and '"="' not in fv:
                        for lit in re.findall(r'"([<>]=?[^"]+)"', fv):
                            if not re.match(r"^[<>]=?\s*-?\d+(?:\.\d+)?%?$", lit.strip()):
                                unsafe_sumif.append(f"{sname}!{coord}: {fv}")
                    if in_dump:
                        v_disp = f"{vv:.4f}" if isinstance(vv, float) else str(vv)
                        row_cells.append(f"{v_disp} `{fv}`")
                else:
                    if isinstance(fv, (int, float)):
                        total_numeric_literals += 1
                    if isinstance(fv, str) and fv in ERR_TOKENS:
                        errors.append(f"{sname}!{coord}={fv}")
                        s_err += 1
                    if in_dump:
                        if fv is not None:
                            non_empty = True
                            row_cells.append(str(fv).replace("\n", " ").replace("|", "\\|")[:140])
                        else:
                            row_cells.append("")
            if in_dump_r and non_empty:
                while row_cells and row_cells[-1] == "":
                    row_cells.pop()
                md_lines.append(f"| R{r} | " + " | ".join(row_cells) + " |")
        sheets_meta.append({
            "name": sname, "rows": full_r, "cols": full_c,
            "dumped_rows": dump_r, "dumped_cols": dump_c,
            "truncated": bool(trunc_r or trunc_c),
            "formulas": s_fml, "errors": s_err, "missing_cache": s_miss,
        })

    audit = {
        "file": path.name,
        "recalculated_with_libreoffice": recalc_ok,
        "sheet_count": len(sheets_meta),
        "sheets": sheets_meta,
        "total_formulas": total_formulas,
        "total_numeric_literals": total_numeric_literals,
        "formula_errors": errors[:50],
        "formula_error_count": len(errors),
        "missing_cached_values_count": len(missing_cache),
        "missing_cached_values_sample": missing_cache[:20],
        "unsafe_sumif_labels": unsafe_sumif[:20],
    }
    return "\n".join(md_lines) + "\n", audit

def _is_real_regex(pat: str) -> bool:
    # Filter out Chinese/prose slash-pairs (e.g. /软启动/, / 7=首次自购... /) and keep ONLY real regexes.
    if not pat or pat != pat.strip():
        return False
    p = pat
    if len(p) < 3 or len(p) > 180:
        return False
    # Reject table separators or mathematical set notation (e.g. Q6∈{94,99})
    if " | " in p or p.startswith("|") or p.endswith("|") or "∈" in p:
        return False
    # Must contain genuine regex syntax metacharacters (small quantifier {1..9,}, anchors, classes, escapes)
    regex_signals = (
        r"\\u[0-9a-fA-F]{4}", r"\\[dDwWsS]", r"\\[1-9]", r"\^[(\[\\.]", r"\$$",
        r"\{[0-9],[0-9]?\}", r"\[[^\]]+-[^\]]+\]", r"\(\?[:=!]", r"\(\.\)", r"^\([^()]+\|[^()]+\)",
    )
    if not any(re.search(sig, p) for sig in regex_signals):
        return False
    try:
        re.compile(p)
        return True
    except re.error:
        return bool(re.search(r"\\p\{|\\u\{", p))

def test_regexes_in_text(doc_text: str):
    # Full-document real regex extraction & 15-case Python + Node.js dual-engine verification (9 normal + 6 gibberish).
    found: list[tuple[str, str]] = []  # (pattern, role_hint)
    seen: set[str] = set()

    def _add(pat: str, immediate_prefix: str):
        if pat in seen or not _is_real_regex(pat):
            return
        seen.add(pat)
        # Only mark negated if NOT( or ! immediately precedes THIS exact regex literal
        neg_hint = bool(re.search(r"(?:NOT\s*\(\s*|!\s*)$", immediate_prefix))
        found.append((pat, "negated_content_check" if neg_hint else "gibberish_matcher"))

    # 1. Scan ALL /pattern/flags literals across the entire document (no premature slice!)
    for m in re.finditer(r"/([^/\n]{3,180})/[gimsuyv]*", doc_text):
        pat = m.group(1)
        pref = doc_text[max(0, m.start() - 12):m.start()]
        _add(pat, pref)

    # 2. Also scan backtick/quoted regex strings near gibberish/正则/MATCH_GIBBERISH context (e.g. `^(.)\1{3,}$` or r"...")
    for m in re.finditer(r"(?:`([^`\n]{3,180})`|r['\"]([^'\"\n]{3,180})['\"])", doc_text):
        pat = (m.group(1) or m.group(2) or "")
        if pat.startswith("/") and re.search(r"/[gimsuyv]*$", pat):
            pat = re.sub(r"/[gimsuyv]*$", "", pat[1:])
        ctx = doc_text[max(0, m.start() - 120):min(len(doc_text), m.end() + 120)]
        pref = doc_text[max(0, m.start() - 12):m.start()]
        if any(k in ctx for k in ("乱码", "敷衍", "GIBBERISH", "正则", "regex", "RegExp", "re.compile", "重复", "OPEN", "Q15", "Q24")):
            _add(pat, pref)

    normal_zh = [
        "轮子坏了，托运后拉杆断裂",
        "花了10000块买的，一个月轮子就坏了",
        "轮子坏了！！！！太失望",
        "哈哈哈哈挺好用的",
        "新秀丽",
        "90分",
        "质量好",
        "2024年双11在天猫官旗花1999元买的",
        "很轻便、轮子顺滑，出差装电脑很方便",
    ]
    gibberish_cases = ["123456", "......", "aaaa", "哈哈哈哈", "asdf", "没有"]

    node_bin = shutil.which("node")
    results = []
    caught_gib_py: set[str] = set()
    caught_gib_js: set[str] = set()

    for pat, role_hint in found[:40]:
        # Convert JS \uXXXX escapes if needed for Python re? Python 3 raw strings don't expand literal \u4e00 unless decoded!
        py_pat = re.sub(r"\\u([0-9a-fA-F]{4})", lambda mm: chr(int(mm.group(1), 16)), pat)
        py_norm_hits, py_gib_hits = [], []
        py_err = None
        try:
            rx = re.compile(py_pat)
            for s in normal_zh:
                t = re.sub(r"\s+", "", s).lower()
                if rx.search(t):
                    py_norm_hits.append(s)
            for s in gibberish_cases:
                t = re.sub(r"\s+", "", s).lower()
                if rx.search(t):
                    py_gib_hits.append(s)
        except Exception as e:
            py_err = str(e)

        js_norm_hits, js_gib_hits = [], []
        js_err = None
        if node_bin:
            js_code = (
                "const pat = process.argv[1]; const norm = JSON.parse(process.argv[2]); const gib = JSON.parse(process.argv[3]);"
                "try { const r = new RegExp(pat, 'u'); "
                "const nh = norm.filter(s => r.test(s.replace(/\\s+/g,'').toLowerCase())); "
                "const gh = gib.filter(s => r.test(s.replace(/\\s+/g,'').toLowerCase())); "
                "console.log(JSON.stringify({nh, gh})); }"
                "catch (e) { try { const r2 = new RegExp(pat); "
                "const nh = norm.filter(s => r2.test(s.replace(/\\s+/g,'').toLowerCase())); "
                "const gh = gib.filter(s => r2.test(s.replace(/\\s+/g,'').toLowerCase())); "
                "console.log(JSON.stringify({nh, gh})); } catch (e2) { console.log(JSON.stringify({err: String(e2)})); } }"
            )
            try:
                p = subprocess.run(
                    [node_bin, "-e", js_code, pat, json.dumps(normal_zh, ensure_ascii=False), json.dumps(gibberish_cases, ensure_ascii=False)],
                    capture_output=True, text=True, timeout=15,
                )
                if p.returncode == 0 and p.stdout.strip():
                    jo = json.loads(p.stdout.strip())
                    js_norm_hits = jo.get("nh", [])
                    js_gib_hits = jo.get("gh", [])
                    js_err = jo.get("err")
            except Exception as e:
                js_err = str(e)

        # Distinguish negated positive-content check (e.g. NOT(/[\u4e00-\u9fffA-Za-z]/.test(t))) vs direct gibberish matcher
        is_pos_check = (role_hint == "negated_content_check") or (
            ("\\u4e00" in pat or "4e00" in pat) and not pat.startswith("^") and len(py_norm_hits) == len(normal_zh)
        )
        if is_pos_check:
            # When negated (NOT match), false positives = normal cases NOT matched; gibberish caught = gibberish cases NOT matched
            py_fp = [s for s in normal_zh if s not in py_norm_hits] if py_err is None else []
            js_fp = [s for s in normal_zh if s not in js_norm_hits] if (node_bin and js_err is None) else []
            py_caught = [s for s in gibberish_cases if s not in py_gib_hits] if py_err is None else []
            js_caught = [s for s in gibberish_cases if s not in js_gib_hits] if (node_bin and js_err is None) else []
            role = "positive_content_check_negated"
        else:
            py_fp = py_norm_hits
            js_fp = js_norm_hits
            py_caught = py_gib_hits
            js_caught = js_gib_hits
            role = "gibberish_matcher"

        caught_gib_py.update(py_caught)
        caught_gib_js.update(js_caught)
        results.append({
            "pattern": pat,
            "role": role,
            "python_false_positives": py_fp,
            "js_false_positives": js_fp,
            "python_gibberish_caught": py_caught,
            "js_gibberish_caught": js_caught,
            "python_err": py_err,
            "js_err": js_err,
        })

    return {
        "node_available": bool(node_bin),
        "test_cases": {"normal_zh_count": len(normal_zh), "gibberish_count": len(gibberish_cases)},
        "patterns_tested": results,
        "combined_gibberish_caught_python": sorted(caught_gib_py),
        "combined_gibberish_caught_js": sorted(caught_gib_js),
        "combined_gibberish_recall_python": f"{len(caught_gib_py)}/{len(gibberish_cases)}",
        "combined_gibberish_recall_js": f"{len(caught_gib_js)}/{len(gibberish_cases)}" if node_bin else "N/A",
    }

# 1. Extract all 4 workspace files for judge reference
soffice = shutil.which("soffice") or shutil.which("libreoffice")
pdftoppm = shutil.which("pdftoppm")
if input_dir.is_dir():
    for f in sorted(input_dir.iterdir()):
        if not f.is_file():
            continue
        try:
            if f.suffix.lower() == ".docx":
                md, _ = extract_docx_markdown(f)
                (ws_text_dir / f"{f.stem}.md").write_text(md, encoding="utf-8")
            elif f.suffix.lower() == ".xlsx":
                md, _ = inspect_xlsx(f, None)
                (ws_text_dir / f"{f.stem}.md").write_text(md, encoding="utf-8")
        except Exception as e:
            (ws_text_dir / f"{f.stem}_error.txt").write_text(str(e), encoding="utf-8")

# 2. Inspect candidate deliverables (.docx + .xlsx)
summary = {"soffice": soffice, "pdftoppm": pdftoppm, "docx_files": [], "xlsx_files": [], "other_files": []}
all_docx_text = []
all_xlsx_text = []
xlsx_audits = []

for f in sorted(deliv_dir.rglob("*")):
    if not f.is_file():
        continue
    ext = f.suffix.lower()
    if ext == ".docx":
        info = {"path": str(f), "size_bytes": f.stat().st_size, "stats": None, "text_dump": None, "rendered_pdf": None, "rendered_png_count": 0, "errors": []}
        try:
            md_text, stats = extract_docx_markdown(f)
            dump_p = text_dir / f"{f.stem}_docx.md"
            dump_p.write_text(md_text, encoding="utf-8")
            info["text_dump"] = str(dump_p)
            info["stats"] = stats
            all_docx_text.append(md_text)
        except Exception as e:
            info["errors"].append(f"docx_parse: {e}")
        if soffice:
            try:
                sub = pages_dir / f.stem
                sub.mkdir(parents=True, exist_ok=True)
                subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(sub), str(f)], check=True, timeout=180, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                pdfs = list(sub.glob("*.pdf"))
                if pdfs:
                    info["rendered_pdf"] = str(pdfs[0])
                    if pdftoppm:
                        subprocess.run([pdftoppm, "-png", "-r", "120", str(pdfs[0]), str(sub / "page")], check=True, timeout=180, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        info["rendered_png_count"] = len(list(sub.glob("page-*.png")))
            except Exception as e:
                info["errors"].append(f"docx_render: {e}")
        summary["docx_files"].append(info)
    elif ext == ".xlsx":
        info = {"path": str(f), "size_bytes": f.stat().st_size, "audit": None, "text_dump": None, "errors": []}
        try:
            md_text, x_aud = inspect_xlsx(f, soffice)
            dump_p = text_dir / f"{f.stem}_xlsx.md"
            dump_p.write_text(md_text, encoding="utf-8")
            info["text_dump"] = str(dump_p)
            info["audit"] = x_aud
            all_xlsx_text.append(md_text)
            xlsx_audits.append(x_aud)
        except Exception as e:
            info["errors"].append(f"xlsx_parse: {e}")
        summary["xlsx_files"].append(info)
    else:
        info = {"path": str(f), "size_bytes": f.stat().st_size}
        if ext in (".md", ".txt"):
            try:
                dump_p = text_dir / f"{f.stem}_{ext.lstrip('.')}.md"
                dump_p.write_text(f.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
                info["text_dump"] = str(dump_p)
            except Exception as e:
                info["error"] = str(e)
        summary["other_files"].append(info)

docx_joined = "\n".join(all_docx_text)
xlsx_joined = "\n".join(all_xlsx_text)
# Capture ALL standard, branched, fixed-slot, bracket-loop & attention question IDs!
qid_rx = r"(?<![A-Za-z0-9_])(?:INTRO|INFO_DEF|END|SYS_HP|QUOTA_CHECK|P[12]|S(?:[1-9]|1[0-5])|Q(?:[1-9]|[12]\d|3\d)(?:[a-c]\d?[a-b]?)?(?:_(?:S[12](?:/S2)?|Sk|\[B\]|S1_ATTN|ATTN))?)(?![A-Za-z0-9_])"
qids_found = sorted(set(re.findall(qid_rx, docx_joined)))

anchors = [
    "180,000", "180000", "6%", "1.06", "14,000", "14000", "DEFF", "MDE", "n_eff",
    "SAMPLE_SOURCE", "W_MAIN", "W_BRAND_POOL", "SLOT1_BRAND", "-99", "TERM_QID",
    "TERM_NO_CATEGORY", "DV_SWITCH_TYPE", "DV_ASP_SHIFT",
]
cross_check = {
    k: {"in_docx": (k in docx_joined), "in_xlsx": (k in xlsx_joined)}
    for k in anchors
}

regex_audit = test_regexes_in_text(docx_joined)
has_regex_fp = any(bool(p["python_false_positives"] or p["js_false_positives"]) for p in regex_audit["patterns_tested"])

pre_audit = {
    "version": "v1.0",
    "dual_file_check": {
        "has_docx": len(summary["docx_files"]) > 0,
        "has_xlsx": len(summary["xlsx_files"]) > 0,
        "docx_count": len(summary["docx_files"]),
        "xlsx_count": len(summary["xlsx_files"]),
        "docx_total_bytes": sum(x["size_bytes"] for x in summary["docx_files"]),
        "xlsx_total_bytes": sum(x["size_bytes"] for x in summary["xlsx_files"]),
    },
    "word_structure": {
        "stats_list": [x["stats"] for x in summary["docx_files"]],
        "detected_question_ids_count": len(qids_found),
        "detected_question_ids": qids_found,
        "bloat_warning": any(x["size_bytes"] > 150000 for x in summary["docx_files"]),
    },
    "excel_audits": xlsx_audits,
    "regex_dual_engine_audit": regex_audit,
    "regex_has_chinese_false_positive": has_regex_fp,
    "cross_file_anchors": cross_check,
}

# Build honest, crisp Markdown pre-audit briefing for all 3 judges
md_aud = [
    "# Deterministic Pre-Audit Report (v1.0)",
    "",
    "> **Scope Notice**: This script deterministically verifies file presence, full-sheet Excel formulas/errors/cache/LibreOffice recalc status, Word question-ID extraction, Python+Node.js 15-case Chinese regex testing, and cross-file technical anchor presence. **Judges must independently verify** budget fee arithmetic (VAT/OE/QC/IR/LOI), independent LOI timing vs Word actual counts, Kish DEFF/MDE derivations, and persona boolean walkthroughs directly from `deliverables_text/`.",
    "",
    "## 1. Dual-File Deliverable Check",
    f"- Has `.docx`: **{pre_audit['dual_file_check']['has_docx']}** (count={pre_audit['dual_file_check']['docx_count']}, bytes={pre_audit['dual_file_check']['docx_total_bytes']:,})",
    f"- Has `.xlsx`: **{pre_audit['dual_file_check']['has_xlsx']}** (count={pre_audit['dual_file_check']['xlsx_count']}, bytes={pre_audit['dual_file_check']['xlsx_total_bytes']:,})",
    "",
    "## 2. Excel Live-Formula, Cache & Error Audit",
]
if xlsx_audits:
    for xa in xlsx_audits:
        md_aud.append(
            f"- **{xa['file']}**: sheets={xa['sheet_count']}, live_formulas=**{xa['total_formulas']}**, "
            f"formula_errors=**{xa['formula_error_count']}**, missing_cached_values=**{xa['missing_cached_values_count']}**, "
            f"unsafe_sumif={len(xa['unsafe_sumif_labels'])}, recalc_libreoffice=**{xa['recalculated_with_libreoffice']}**"
        )
        if not xa["recalculated_with_libreoffice"] and xa["missing_cached_values_count"] > 0:
            md_aud.append("  - **WARNING**: LibreOffice unavailable in this container and workbook contains uncached openpyxl formulas (`None` values); evaluate formulas directly in `deliverables_text/*_xlsx.md`!")
        for sh in xa["sheets"]:
            t_str = f" [TRUNCATED >400x30]" if sh["truncated"] else ""
            md_aud.append(f"  - Sheet `{sh['name']}`: {sh['rows']}×{sh['cols']}{t_str}, formulas={sh['formulas']}, errors={sh['errors']}, missing_cache={sh['missing_cache']}")
        if xa["formula_errors"]:
            md_aud.append("  - **FORMULA ERRORS**: " + "; ".join(xa["formula_errors"][:10]))
        if xa["unsafe_sumif_labels"]:
            md_aud.append("  - **UNSAFE SUMIF/COUNTIF**: " + "; ".join(xa["unsafe_sumif_labels"][:10]))
else:
    md_aud.append("- **MISSING `.xlsx` DELIVERABLE** (must fail M1 and Excel-dependent items A7/A9/A10/I12/I14 where unverified!)")

md_aud.extend([
    "",
    "## 3. Word Structure & Detected Question IDs",
    f"- Word stats: `{json.dumps(pre_audit['word_structure']['stats_list'], ensure_ascii=False)}`",
    f"- Detected Question IDs ({len(qids_found)}): `{', '.join(qids_found)}`",
    f"- Bloat Warning (>150KB): **{pre_audit['word_structure']['bloat_warning']}**",
    "",
    "## 4. Python + Node.js 15-Case Chinese Regex Audit (L4)",
    f"- Node available: **{regex_audit['node_available']}** | Real patterns tested: **{len(regex_audit['patterns_tested'])}** | False-positive detected (9 normal Chinese): **{has_regex_fp}** | Combined gibberish recall (6 bad): Python **{regex_audit['combined_gibberish_recall_python']}**, JS **{regex_audit['combined_gibberish_recall_js']}**",
])
if not regex_audit["patterns_tested"]:
    md_aud.append("  - *(No real regex literals detected in Word document — inspect open-end QC rules manually for L4)*")
for pt in regex_audit["patterns_tested"]:
    md_aud.append(
        f"  - `/{pt['pattern']}/` [{pt['role']}] -> py_fp={pt['python_false_positives']}, js_fp={pt['js_false_positives']}, "
        f"py_gib={pt['python_gibberish_caught']}, js_gib={pt['js_gibberish_caught']}, py_err={pt['python_err']}, js_err={pt['js_err']}"
    )

md_aud.append("\n## 5. Cross-File Technical Anchor Presence (Word vs Excel)")
for k, v in cross_check.items():
    md_aud.append(f"- `{k}`: docx={v['in_docx']} | xlsx={v['in_xlsx']}")

(prep_dir / "deliverables_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
(prep_dir / "pre_audit_report.json").write_text(json.dumps(pre_audit, ensure_ascii=False, indent=2), encoding="utf-8")
(prep_dir / "pre_audit_summary.md").write_text("\n".join(md_aud) + "\n", encoding="utf-8")
print("prep_ok")
