<p align="center">
  <a href="https://financelastexam.ai/">
    <img src="docs/assets/img/og.png" alt="Finance Last Exam" width="100%">
  </a>
</p>

<h1 align="center">Finance Last Exam (FLE)</h1>

<p align="center">
  <strong>Can Frontier Agents Survive Senior Review on Practitioner-Built Financial Work?</strong>
</p>

<p align="center">
  <a href="https://financelastexam.ai/">Website (EN)</a>
  &nbsp;·&nbsp;
  <a href="https://financelastexam.ai/zh/">中文主页</a>
  &nbsp;·&nbsp;
  <a href="https://financelastexam.ai/#leaderboard">v1.0 Leaderboard</a>
  &nbsp;·&nbsp;
  <a href="https://financelastexam.ai/#tasks">28 Tasks</a>
  &nbsp;·&nbsp;
  <a href="https://financelastexam.ai/#rubrics">Methodology</a>
</p>

---

## Overview

**Finance Last Exam (FLE)** evaluates whether frontier AI agents can produce decision-grade financial deliverables that survive senior review by a managing director (MD) or investment committee (IC).

Co-developed with ~40 senior practitioners across buy-side funds, investment banks, strategy consultancies, and insurers, FLE v1.0 spans **28 long-horizon tasks** across **5 financial verticals** and **8 markets**. Each task pairs a realistic **Short brief** (how an MD assigns work to a senior employee) with a **Detailed brief** (how they would guide a first-week intern) over an offline, contaminated data room of up to **587 files**, graded against **1,335 expert-written atomic binary rubric items**—including **89 native per-judge hard red-line gates**.

| Metric | Value |
| --- | --- |
| Long-horizon tasks | **28** (hours to days of practitioner work each) |
| Financial verticals | **5** (PE & Fundamental Research, IBD, AM & Risk, Consulting & CDD, Insurance) |
| Brief variants per task | **2** (Short MD brief & Detailed playbook, graded on the identical rubric) |
| Largest offline data room | **587 files** (seeded version conflicts, vendor discrepancies, cutoff boundaries) |
| Expert-written rubric items | **1,335** atomic binary checks (`1 · 3 · 5` weights), including **89 hard gates** |
| Best gated short-brief score in any vertical | **51.5 / 100** |

---

## v1.0 Leaderboard

Per-judge hard-gated scores (0–100) across eight frontier models, ranked by **Overall Short Brief** (equal weight across all 28 tasks). Explore vertical tabs, detailed-brief views, and the full heatmap at **[financelastexam.ai](https://financelastexam.ai/#leaderboard)**.

| Model | Lab | Overall Short | Overall Detailed | Overall Avg | PE & FR (Short) | IBD (Short) | AM & Risk (Short) | Consulting & CDD (Short) | Insurance (Short) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Claude Opus 5.5** | Anthropic | **38.3** | **62.1** | **50.2** | 31.7 | 42.6 | 26.3 | **46.0** | 48.1 |
| **GPT-6.2 Astra** | OpenAI | 36.7 | 54.2 | 45.5 | 37.3 | 34.0 | **32.5** | 36.9 | 41.5 |
| **Gemini 4 Neon** | Google | 34.9 | 53.7 | 44.3 | 25.4 | **51.5** | 25.7 | 31.3 | **50.4** |
| **GPT-6.2 Sol** | OpenAI | 34.3 | 56.2 | 45.3 | **43.7** | 13.3 | **32.5** | 36.9 | 33.1 |
| **Gemini 4 Carbon** | Google | 30.5 | 43.4 | 37.0 | 25.4 | 46.7 | 24.1 | 22.6 | 42.6 |
| **MiniMax M4** *(preview checkpoint)* | MiniMax | 18.4 | 39.3 | 28.9 | 13.3 | 28.8 | 16.8 | 21.9 | 17.4 |
| **Kimi K3.1 Pro** | Moonshot AI | 15.8 | 31.9 | 23.8 | 15.5 | 18.3 | 7.8 | 21.7 | 16.9 |
| **DeepSeek V4.1 Flash 1017** | DeepSeek | 12.1 | 24.3 | 18.2 | 8.8 | 22.2 | 9.1 | 8.6 | 17.4 |

*Scoring protocol: 3 independent runs per brief, graded offline by a blind cross-family 3-judge jury (Anthropic, OpenAI, Google). Each judge independently enforces native red-line hard gates (any failed gate scores 0 from that judge) before scores are averaged across judges and valid runs. Failed or empty infrastructure sessions are excluded or re-run rather than scored as zero.*

---

## Coverage

| Vertical | Tasks | Hard Gates | Core Workflows |
| --- | ---: | ---: | --- |
| **PE & Fundamental Research** | 7 | 10 | LBO modeling, 3-statement & DCF modeling, event-driven model updates, take-private underwriting, IC decks, company profiles, sector thematic research |
| **Investment Banking (IBD)** | 3 | 3 | IPO prospectus case analysis, deal origination & client coverage, HKEX take-private cap-table & voting feasibility |
| **Asset Management & Risk** | 6 | 21 | Multi-round policy-shock reviews, cycle exposure decisions, pre-earnings expectation gaps, continuous redemption plans, shock execution reviews, fund performance attribution |
| **Strategy Consulting & CDD** | 6 | 27 | Market sizing models, consumer survey design & budgeting, SKU cohort analytics, board strategy proposals, margin benchmarking, operational due diligence |
| **Insurance & Actuarial** | 6 | 28 | Longevity experience studies, multi-insurer ALM consolidation, P&C reserving & ratemaking, DB pension valuation, life RBC capital planning, statutory/GAAP financial close |
| **Total** | **28** | **89** | 8 markets · 6 work types · Excel, PowerPoint, Word, PDF, Markdown, CSV, JSON, SQLite, NumPy, HTML & Python deliverables |

---

## Methodology

- **Paired Briefs (Financial Sense Gap):** Every task ships with a terse *Short* brief and a *Detailed* playbook scored against the exact same rubric—isolating unprompted financial judgment from instruction following.
- **Dual-Axis Rubric Taxonomy:** All **1,335** atomic pass/fail checks (`1 · 3 · 5` weights or hard-gate role) are 100% classified across:
  - **Five Institutional Capability Dimensions** (unit-normalized weight share): *Delivery & Presentation* (`6.4%`), *Data Grounding* (`19.5%`), *Quantitative Accuracy* (`32.3%`), *Auditability & Consistency* (`10.2%`), and *Professional Judgment* (`31.7%`).
  - **Verification Mode:** *Mechanical* (`61.3%`) vs. *Judgment* (`38.7%`).
- **Read-Only Sandbox Agent Judge Jury:** Following agentic verifier principles such as Gandalf, judges inspect submitted artifact directories inside a read-only container using Python, `openpyxl`, `sqlite3`, and headless LibreOffice recalculation under five non-overridable anti-self-report rules. Averaging across the blind 3-family jury compresses co-family bias to `≤ 0.41 pp` with zero false-positive gate kills on practitioner gold packages.
- **Freeze Gates:** Every item passes four item-level freeze gates (*Correctness*, *Capability & Mode Classification*, *Offline Solvability*, *Declarative Gradability*) alongside three suite-level gates (*Non-Redundancy*, *Non-Conflict*, *Gate Calibration*).

---

## Authors & Contributors

**Core Authors (MiniMax):** Han Wu<sup>\*</sup>, Lu Zhang<sup>\*</sup>, Jihao Gu<sup>\*</sup>, Xiaoxu He<sup>\*</sup>, Yichen Wang<sup>\*</sup>, Hanbo Song<sup>\*</sup>  
**External Domain Experts** *(alphabetical by last name)*: Zheyou Ai, Wayne Cao, Lingxiao Han, Yihua Huo, Li Jiang, Jiawei Li, Keman Li, Elliot Liu, Gloria Liu, Shucen Liu, Zixun Liu, Mingwei Lyu, Zheng Tan, Siyu Wang, Beacon Wu, Billy Yang, Ivan Yang, Jingyi Yu, Jing Zhang, Yinuo Zhang, Guanghui Zheng, Zoey Zhou  
**Senior Authors (MiniMax):** Pengyu Zhao, Yeyi Yun

<sup>\*</sup> *Equal contribution. External domain experts are listed without institutional affiliation; institution names referenced on the website reflect only personal current or former affiliations and do not imply institutional endorsement.*

---

## Citation

```bibtex
@misc{fle2026,
  title  = {Finance Last Exam: Can Frontier Agents Survive Senior Review
            on Practitioner-Built Financial Work?},
  author = {Han Wu and Lu Zhang and Jihao Gu and Xiaoxu He and
            Yichen Wang and Hanbo Song and Zheyou Ai and Wayne Cao and
            Lingxiao Han and Yihua Huo and Li Jiang and Jiawei Li and
            Keman Li and Elliot Liu and Gloria Liu and Shucen Liu and
            Zixun Liu and Mingwei Lyu and Zheng Tan and Siyu Wang and
            Beacon Wu and Billy Yang and Ivan Yang and Jingyi Yu and
            Jing Zhang and Yinuo Zhang and Guanghui Zheng and Zoey Zhou and
            Pengyu Zhao and Yeyi Yun},
  year   = {2026},
  url    = {https://financelastexam.ai/},
  note   = {v1.0 release; technical report forthcoming}
}
```
