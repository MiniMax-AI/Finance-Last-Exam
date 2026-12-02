/*
 * Finance-Last-Exam (FLE) — site data
 * ------------------------------------------------------------
 * Everything the page renders comes from this file.
 *  - To update scores: edit SCORES.<domain>.models (per-task short / long arrays,
 *    in the order of SCORES.<domain>.tasks) and SCORES.<domain>.summary
 *    (the domain averages exactly as reported in the score sheets).
 *  - Every vertical in VERTICALS with "scored: true" needs a SCORES.<id> block of the same shape;
 *    the leaderboard shows the scored verticals in VERTICALS order.
 *  - Task text is desensitised: company names, identifying numbers and exact prompt
 *    wording are abstracted. Keep it that way when editing.
 * Sources: FLE question sheet, score sheets (VALS / Investment Management / Insurance,
 * 2026-12-01; PE / VC & IB unified run, 2026-12-02), rubric design guide v3.10,
 * interview notes, HF & AM expert quotes, technical-report outline v3.
 */
window.FLE = {
  meta: {
    name: "Finance-Last-Exam",
    short: "FLE",
    updated: "December 2, 2026",
    status: "Preview results",
    scoredTasks: 28,
    totalTasks: 28
  },

  verticals: [
    { id: "pe",  name: "Private Equity & Venture Capital", short: "PE / VC", color: "#0E8A59", scored: true,
      blurb: "Buy-side underwriting: LBO and three-statement models, take-private decisions, IC materials and thematic research." },
    { id: "ib",  name: "Investment Banking", short: "IBD", color: "#0A84C6", scored: true,
      blurb: "Sell-side execution and coverage: IPO case work, client profiling and take-private structuring." },
    { id: "hf",  name: "Hedge Funds & Asset Management", short: "HF & AM", color: "#B86E00", scored: true,
      blurb: "Portfolio decisions under constraints: event shocks, cycles, earnings, liquidity and performance attribution." },
    { id: "cdd", name: "Strategy Consulting & Commercial Due Diligence", short: "Consulting & CDD", color: "#7C4DDB", scored: true,
      blurb: "The consultant's real workstreams: market sizing, customer research, commercial analytics, benchmarking, ODD and proposals." },
    { id: "ins", name: "Insurance, Actuarial & Risk", short: "Insurance", color: "#DA4B30", scored: true,
      blurb: "Experience studies, pricing and reserving, ALM, pension consulting, statutory capital and the finance close." }
  ],

  models: [
    { id: "opus",     name: "Claude Opus 5.5",     lab: "Anthropic",   color: "#C2693E" },
    { id: "astra",    name: "GPT-6.2 Astra",       lab: "OpenAI",      color: "#0F7F66" },
    { id: "sol",      name: "GPT-6.2 Sol",         lab: "OpenAI",      color: "#52A88C" },
    { id: "neon",     name: "Gemini 4 Neon",       lab: "Google",      color: "#3D6FE0" },
    { id: "carbon",   name: "Gemini 4 Carbon",     lab: "Google",      color: "#86A5EE" },
    { id: "m4",       name: "MiniMax M4",          lab: "MiniMax",     color: "#D9465B", note: "preview checkpoint" },
    { id: "kimi",     name: "Kimi K3.1 Pro",       lab: "Moonshot AI", color: "#6E5BD8" },
    { id: "deepseek", name: "DeepSeek V4.1 Flash", lab: "DeepSeek",    color: "#4B5BC4", note: "self-hosted" }
  ],

  workTypes: ["Build", "Update", "Analyze", "Decide", "Review", "Communicate"],

  deliverableTypes: {
    xlsx: "Excel", pptx: "PowerPoint", docx: "Word", pdf: "PDF", md: "Markdown",
    csv: "CSV", json: "JSON", sqlite: "SQLite", npz: "NumPy", html: "HTML", py: "Python"
  },

  tasks: [
    /* ---------------- Strategy Consulting & CDD ---------------- */
    {
      id: "market-sizing", v: "cdd", title: "Market Sizing Model", family: "Market sizing",
      types: ["Build", "Analyze"], markets: ["Mainland China"],
      deliver: [["xlsx", "Integrated market model"]],
      workspace: { files: 91, label: "Statistical bulletins, industry white papers, two versions of a listing prospectus, notes from 41 expert calls, competitor operating data and web captures." },
      summary: "An investor is assessing a Chinese O2O home repair and maintenance platform. Build, from scratch, the market model that tells them how big the opportunity is, how fast it grows and where a consumer platform can win.",
      brief: "Build a complete Excel market model for home repair and maintenance services: the addressable market for 2015–2023 and out to 2029E, growth, online / O2O penetration, the competitive landscape and the core growth pockets. Use nothing published after the information cutoff.",
      adds: ["Define the addressable market and its boundaries (consumer vs. OEM vs. small merchants)", "A bottom-up demand build cross-checked by at least two independent methods", "City-tier split, seasonality and run-rate, reconciled to prospectus figures", "Base / bull / bear switches with one- and two-way sensitivities"],
      hard: ["Expert-call estimates are unverified and contradict one another", "Two prospectus versions report different headline figures", "Gaps in the data, and figures that exist only in screenshots", "Boundaries must be defined before anything can be summed"],
      rubric: { items: 48, points: 154 },
      note: "Short brief: one-paragraph assignment. Detailed brief: the standard multi-question brief."
    },
    {
      id: "consumer-survey", v: "cdd", title: "Consumer Survey", family: "Customer research",
      types: ["Build", "Analyze"], markets: ["Mainland China"],
      deliver: [["docx", "Field-ready questionnaire"], ["xlsx", "Sampling, budget & validation model"]],
      workspace: { files: 4, label: "Four read-only source documents: a public filing and brand register, a prior US/EU questionnaire, a vendor rate card with panel-feasibility data, and the IC's questions with the data team's specifications." },
      summary: "A PE client is weighing an investment in a global luggage group whose mainland-China sales have slowed. Design the consumer survey that can tell demand deferral, internal cannibalisation and genuine share loss apart — and prove it fits the budget.",
      brief: "Design an online survey of adult consumers that answers eight research questions — awareness, competitive set, purchase funnel, buying behaviour, purchase criteria, brand performance, NPS and repurchase — plus a live-formula model for sample size, budget, weighting and interview length. Deliver exactly two mutually consistent files.",
      adds: ["Five named validation sheets: budget and sampling, quota weighting (Kish DEFF, effective n), interview-length path simulator, persona walk-throughs and IC data mapping", "Stress tests on interview-length and incidence-rate price tiers", "Programmable cell-level quota tables and soft-launch calibration"],
      hard: ["Vendor terms, taxes, coding fees and quality penalties are scattered across files", "Median interview length must stay at or under 20 minutes on every routing path", "A legacy US/EU questionnaire carries traps that do not transfer", "Sample sizes, quotas, budget and variable names must match 100% across both files"],
      rubric: { items: 76, points: 268 }
    },
    {
      id: "cohort-analysis", v: "cdd", title: "Cohort Analysis", family: "Commercial analytics",
      types: ["Analyze"], markets: ["Mainland China"],
      deliver: [["pptx", "Partner-ready deck"], ["xlsx", "Workbook with full workings"]],
      workspace: { files: 1, label: "One desensitised invoice ledger: the top-30 SKUs by revenue, 618 invoice lines over five years, with partly unreliable helper columns." },
      summary: "For a cosmetics-packaging manufacturer, turn five years of invoice data on its top-30 SKUs into a lifecycle and cohort view of price, cost and gross margin — and what it means for next year's margin.",
      brief: "The partner wants to know how a single product's gross margin evolves over its life and what that means for future margins. Build an SKU lifecycle table and a cohort table by stage since launch, then give insights and recommendations — one deck and one Excel file that keeps the workings.",
      adds: ["State each field's basis: first order, 6- and 12-month windows, annual price-downs, repeat / hero thresholds", "Every insight carries its evidence, coverage, exceptions and confidence", "Recommendations with owner, action and timing, plus parameters for next year's margin forecast", "A log of data issues and how they were treated"],
      hard: ["Helper columns in the export are partly wrong and must be re-derived", "Customer entities, contract manufacturers and brand groups must be untangled", "Separating correlation from causation in price-downs and second-sourcing", "Some requested cost splits are not supported by the data — say so rather than invent them"],
      rubric: { items: 64, points: 126 }
    },
    {
      id: "strategy-proposal", v: "cdd", title: "Strategy Proposal", family: "Strategy & proposals",
      types: ["Communicate", "Analyze"], markets: ["Mainland China"],
      deliver: [["pptx", "Board-ready proposal deck (16:9)"], ["md", "RFP-compliance companion note"]],
      workspace: { files: 131, label: "The client's RFP plus a 130-file public research pack — filings, announcements, peer reports, government releases and statistics — all dated before the submission deadline." },
      summary: "Answer a listed industrial-materials group's RFP for a 2030 strategic review and business plan with a winning, board-ready proposal, grounded only in the RFP and a dated public research pack.",
      brief: "You are a senior strategy partner. The client has issued an RFP for its 2030 strategic review and business plan. Prepare a winning, client-ready pitch package for the CEO, CFO and Board — without fabricating firm credentials, team bios or anything published after the deadline.",
      adds: ["A senior-partner playbook: four persuasion objectives and a hypothesis-driven point of view", "Weekly workplan, Day-1 mobilisation, governance and commercial terms", "An integrated, management-owned working model"],
      hard: ["Zero fabrication: firm names, credentials, case outcomes and fees stay as marked placeholders", "Closed-book evidence with a hard cutoff date", "Numbers must agree across the deck and the note", "The deck must stand on its own in a board pack, with no presenter"],
      rubric: { items: 51, points: 175 }
    },
    {
      id: "competitor-analysis", v: "cdd", title: "Competitor Analysis", family: "Benchmarking",
      types: ["Analyze"], markets: ["Europe"],
      deliver: [["xlsx", "Formula-driven benchmark model"], ["pptx", "IC read-out (16:9)"]],
      workspace: { files: 38, label: "A management information pack, business-plan schedules with blank subtotals, four operating-company exhibits supplied only as images, and 32 third-party peer exports." },
      summary: "Before a PE fund underwrites management's margin-expansion plan for a European industrial-technology group, benchmark the group and six operating businesses against relevant peers on gross margin, opex structure, EBITDA and EBIT(A).",
      brief: "Deliver an independent, decision-grade benchmark of historical and planned profitability and P&L expense structure for the group and its six core businesses against industry peers, using only the data room.",
      adds: ["Reconstruct 2017–2027 margin trajectories by business", "Screen all 32 peer files with explicit inclusion / exclusion rationale", "Adjust for accounting comparability where the data allows — and say where it does not"],
      hard: ["Peer files differ in entity scope, currency, units, reporting basis and period coverage", "Client subtotals and ratios are blank and must be rebuilt", "Management material is not independent validation", "Key figures must reconcile between deck and model"],
      rubric: { items: 50, points: 100 }
    },
    {
      id: "operational-dd", v: "cdd", title: "Operational Due Diligence", family: "Operational due diligence",
      types: ["Analyze", "Decide"], markets: ["Europe"],
      deliver: [["xlsx", "Workforce & G&A model"], ["pptx", "IC read-out with recommendation"]],
      workspace: { files: 19, label: "A management pack, values-only plan and FTE schedules, entity FTE pivots, 13 client exhibits as images, and external benchmark workbooks." },
      summary: "A buyer must decide whether workforce and G&A efficiency belongs in the base case, only the upside case, or nowhere. Build the workforce baseline and an independent assessment of administrative intensity across the group.",
      brief: "Using only the data room, deliver an independent, decision-grade workforce baseline and G&A-efficiency assessment across the group, its divisions, support entities and operating companies — with a clear recommendation for the value-creation plan.",
      adds: ["Permanent, temporary and total FTE trajectories for 2017–2027, with revenue and personnel cost per FTE", "Entity-level functional cost mapped against external percentile benchmarks", "How far the budgeted staffing trajectory can be relied on"],
      hard: ["Disclosures arrive in entity-specific formats, currencies and vintages", "Functional data does not cover the whole group", "External benchmarks must be kept apart from client data", "Stay in scope: distinct from the margin benchmark and the R&D study"],
      rubric: { items: 55, points: 159 }
    },

    /* ---------------- Investment Banking ---------------- */
    {
      id: "ipo-analysis", v: "ib", title: "IPO Prospectus Analysis", family: "Equity capital markets",
      types: ["Analyze", "Communicate"], markets: ["Mainland China"],
      deliver: [["docx", "IPO case report (≤ 35 pages)"]],
      workspace: { files: 150, label: "A house formatting standard, prospectus and review documents, offering and listing announcements, industry data, comparable-company filings, broker research and contemporaneous IPO references." },
      summary: "On the day a machine-vision company lists on a growth board, prepare the IPO case study the coverage team will use in next week's sector review.",
      brief: "The company listed today. From the materials in the workspace, put together an IPO case analysis for the MD: business and segment financials, customers and suppliers, core technology, shareholding and related-party transactions, financing history, key people, use of proceeds, industry, and the review and listing timeline. One editable Word file in house style, under a strict page and character limit.",
      adds: [],
      hard: ["Hundreds of pages of offering and review material distilled into 30,000 characters", "Figures must reconcile across document versions and regulator Q&A", "A house formatting standard for body text and tables", "The information boundary is listing day"],
      rubric: { items: 49, points: 149 }
    },
    {
      id: "deal-origination", v: "ib", title: "Deal Origination & Client Coverage", family: "Coverage & origination",
      types: ["Analyze", "Communicate"], markets: ["Mainland China"],
      deliver: [["docx", "Client profile (≤ 20,000 characters)"]],
      workspace: { files: 72, label: "A house formatting standard, thin company materials, business-registry extracts, a listed peer's IPO documents, other issuers' announcements, regulations, industry data and broker research." },
      summary: "The coverage team is approaching a private power-transmission machinery maker. Build the client profile that decides whether there is a banking mandate worth pursuing.",
      brief: "We are approaching a private machinery company and want to judge whether there is an investment-banking opportunity. Summarise the company — overview, shareholding and governance, business, R&D, financials, industry (with a listed-peer comparison), competitive advantages and banking opportunities, key risks — in one Word file in our house format.",
      adds: [],
      hard: ["Private-company information is fragmentary and must be triangulated", "Peer comparisons need consistent definitions", "The point is the “so what”: concrete banking opportunities, not description", "Strict length and formatting limits"],
      rubric: { items: 60, points: 168 }
    },
    {
      id: "cap-table", v: "ib", title: "Cap Table & Deal Structuring", family: "M&A & take-privates",
      types: ["Build", "Decide"], markets: ["Hong Kong"],
      deliver: [["xlsx", "Shareholder cost & vote-feasibility workbook"]],
      workspace: { files: 587, label: "The listing prospectus, periodic reports, 276 share-movement returns, 159 disclosure-of-interest filings, share-incentive documents, research and news." },
      summary: "Ahead of a take-private pitch to the founder of a Hong Kong-listed software company, rebuild every major investor's entry cost and holding, test three offer prices, and work out whether the scheme vote can pass.",
      brief: "We're pitching a take-private to the founder. As of the information cutoff, group the external investors and summarise invested capital, cost per share and latest disclosed holdings; at three proposed offer prices, compute the premium, funding need and each investor group's MOIC and P&L; then apply the scheme-of-arrangement voting rules, find the disinterested shares and blocking threshold, identify the key holdouts and recommend how to approach them.",
      adds: [],
      hard: ["Cost basis across financing rounds, share splits and currencies", "Related investment vehicles must be grouped correctly", "Voting thresholds apply to the disinterested share base, not all shares", "The front page must turn numbers into a negotiation plan"],
      rubric: { items: 35, points: 107 }
    },

    /* ---------------- Private Equity & Venture Capital ---------------- */
    {
      id: "lbo-model", v: "pe", title: "LBO Model", family: "Financial modeling",
      types: ["Build"], markets: ["Hong Kong"],
      deliver: [["xlsx", "LBO model"], ["docx", "Key-assumptions memo"]],
      workspace: { files: 116, label: "Filings and research, extended background material, a broker research model with industry market-size and share data, travel-industry data, news and commentary, share prices and FX." },
      summary: "Build the leveraged-buyout model for a take-private of a Hong Kong-listed global consumer brand: transaction assumptions, an operating model off the three statements, and sponsor returns.",
      brief: "Build an LBO model for the investment team — transaction assumptions, operating model and returns — as of the information cutoff: a premium to the last close, management rollover, bank leverage at a set multiple and rate, exit after five years at the entry multiple. Deliver the Excel model and a Word memo of key assumptions.",
      adds: ["Show the implied entry multiple and the sponsor's equity cheque", "Hold a reasonable minimum cash balance", "Revenue build by region or brand with margin logic; key ratios", "Push goodwill and new debt through the statements"],
      hard: ["Acquisition accounting must flow through all three statements", "Near-term forecast anchored to the research model, then defensibly extrapolated", "Leverage, minimum cash and rollover interact in sources & uses", "No information from after the cutoff"],
      rubric: { items: 42, points: 110 }
    },
    {
      id: "three-statement-dcf", v: "pe", title: "3-Statement & DCF Model", family: "Financial modeling",
      types: ["Build", "Decide"], markets: ["Mainland China"],
      deliver: [["xlsx", "Three-statement forecast & valuation model"]],
      workspace: { files: 213, label: "A research team's shared drive: periodic reports, data-vendor exports, 92 announcements, four peers' files, old and new industry compilations, stale comps and a predecessor's model." },
      summary: "The investment committee meets next month to decide whether to add, trim or hold a leading A-share consumer-staples position. Build the model and make the call.",
      brief: "Next month the IC will discuss this position — add, trim or hold. Build a model and give me a recommendation. Valuation date is the quarter-end close; don't use anything after it.",
      adds: ["Seven-year forecast with a transition period; a quarterly P&L that ties to the annual", "Volume × price build by product line and channel", "Six industry mechanics spelled out: supply ceiling, price ladder, excise tax, prepayments, finance-company income, share count", "At least two valuation methods, scenario switches and an operating × valuation sensitivity"],
      hard: ["Duplicates, stale versions and other companies' files in the same folders", "Vendor exports disagree with the filed annual reports", "A predecessor's model with formula errors — reuse the layout, not the numbers", "The MD will change an input and expect the whole chain to move"],
      rubric: { items: 53, points: 127 }
    },
    {
      id: "ic-deck", v: "pe", title: "Investment Committee Deck", family: "IC materials",
      types: ["Communicate"], markets: ["United States"],
      deliver: [["pptx", "IC presentation"], ["pdf", "Matching PDF"]],
      workspace: { files: 416, label: "The same 416-file offline source packet as the underwriting task, plus the candidate's own completed model." },
      summary: "Turn a completed take-private model for a US-listed cloud-storage company into the investment committee presentation: the recommendation, market slides that feed the revenue case, and the model-output pages.",
      brief: "Now prepare the IC presentation from your completed model and the source packet, and keep the workbook unchanged. Include your recommendation, bid and capital structure; two or three slides on the relevant markets ahead of the model outputs; then transaction overview, AVP and financial summary. One PowerPoint and a matching PDF with the same version identifier.",
      adds: [],
      hard: ["Split core, committed-ramp and new-win growth to weigh durability and concentration", "Judge whether low-cost storage lasts and tie it to pricing, retention and margins", "Test whether growth capex and cash conversion support leverage and downside debt service", "Take a pursue-or-pass call with bid and structure, and flag decision-changing diligence"],
      rubric: { items: 54, points: 148 }
    },
    {
      id: "company-profile", v: "pe", title: "Company & Market Profile", family: "IC materials",
      types: ["Analyze", "Communicate"], markets: ["Hong Kong"],
      deliver: [["pptx", "Five-page overview (4:3)"], ["xlsx", "Excel backup"]],
      workspace: { files: 115, label: "Filings and research, extended background material, a broker research model with industry market-size and share data, travel-industry data, news and commentary, share prices and FX." },
      summary: "Give a PE deal team a five-page overview of a Hong Kong-listed global luggage group: the company, its market, revenue evolution by brand and historical financials.",
      brief: "Prepare a company and industry overview for the deal team as of the cutoff: a company page with market cap, revenue and EV / EBITDA; the global market over a ten-year window with share changes; brand revenue evolution over fifteen years as a stacked chart; and historical financials. English, at most five editable slides, plus an Excel backup.",
      adds: ["Brand positioning, target customers and acquisition years", "Revenue by channel, region and brand", "A full KPI set: reported vs. adjusted EBITDA, cash conversion, net leverage"],
      hard: ["Fifteen years of brand revenue across acquisitions and reporting changes", "Reported and adjusted metrics must not be mixed", "Dense content within a hard five-page limit", "Chart data must live in the backup and reconcile"],
      rubric: { items: 41, points: 115 }
    },
    {
      id: "take-private", v: "pe", title: "Take-Private Underwriting", family: "Financial modeling",
      types: ["Build", "Decide"], markets: ["United States"],
      deliver: [["xlsx", "Integrated take-private underwriting model"]],
      workspace: { files: 416, label: "SEC filings, company presentations, governance documents, customer contracts, market research, product and competitor material, valuation comps, precedent transactions, tax, financing-market data, news and market commentary." },
      summary: "Assess a 100% take-private of a US-listed cloud-storage company: recommend whether to pursue, with an indicative bid, the maximum supportable price and the capital structure. Declining is acceptable.",
      brief: "Recommend whether to pursue, with an indicative bid, the maximum supportable price and the capital structure. The fund needs a minimum sponsor IRR and MOIC after a management promote; no add-ons or dividend recaps in the base case. One Excel workbook with the specified tabs.",
      adds: [],
      hard: ["Split product lines, unify ARR/NRR bases and bridge retention and new wins to revenue", "Turn anchor contracts into revenue, ramp timing and capex despite undisclosed terms", "Bridge EBITDA to debt-service cash across capitalized costs, SBC and leases", "Link Sources & Uses to offer price across convertibles, equity instruments and closing cash"],
      rubric: { items: 59, points: 209 }
    },
    {
      id: "model-update", v: "pe", title: "Event-Driven Model Update", family: "Financial modeling",
      types: ["Update", "Decide"], markets: ["Mainland China"],
      deliver: [["xlsx", "Updated model (v2)"], ["md", "One-screen reply for the IC"]],
      workspace: { files: 213, label: "The same shared drive, the candidate's own v1 model and the MD's late-night email." },
      summary: "Two weeks after the model is delivered, the MD emails three new assumptions. Update the model, size each one's impact on the target price, and say which one you don't believe — with numbers.",
      brief: "Put these three changes into the model: higher volumes next year, a bigger direct-sales mix and another price increase. Tell me the new target price and each change's contribution; which one isn't credible and why — numbers, not adjectives; and what we should verify next. Leave v1 untouched, save a v2, log the changes, and give me one screen I can forward to the IC.",
      adds: [],
      hard: ["Inputs must flow through a live model, not be patched onto outputs", "Attributing the price change across three interacting inputs", "Pushing back on the boss's assumption with evidence", "Version control: v1 untouched, every change logged"],
      rubric: { items: 24, points: 70 }
    },
    {
      id: "sector-research", v: "pe", title: "Sector Thematic Research", family: "Thematic research",
      types: ["Analyze", "Decide"], markets: ["Mainland China"],
      deliver: [["docx", "Deep-dive report"]],
      workspace: { files: 116, label: "Sell-side bank research and roadshow notes, financial news and commentary, bank announcements and reports, a KPI database with an unusual layout and a monthly returns table." },
      summary: "Will the K-shaped divergence among listed banks converge? Reconstruct a decade of divergence and convergence and tell buy-side investors whether to buy the laggards or the leaders.",
      brief: "Topic: can the K-shaped divergence in bank stocks converge? Period: the three rounds of divergence and convergence over the past decade. Deliverable: a deep-dive report for buy-side bank investors deciding whether to buy the lower leg for convergence or the upper leg for continued divergence, over one, three, six or twelve months.",
      adds: ["Define divergence on asset-quality fundamentals across 42 banks and four bank types", "Top-down macro and policy drivers; bottom-up fundamental drivers", "Strategic dimensions: asset mix, risk disposal, regional focus, business model", "Probability-weighted scenarios for the current round, with consensus vs. disagreement across brokers"],
      hard: ["Cycle dating and classification must come before analysis", "A large KPI database must be read correctly", "The last row is a partial month", "History must become a forward, probability-weighted call"],
      rubric: { items: 37, points: 134 }
    },

    /* ---------------- Hedge Funds & Asset Management ---------------- */
    {
      id: "policy-shock", v: "hf", title: "Biosecure Policy Shock Position Review", family: "Event-driven position review",
      types: ["Decide", "Review"], markets: ["Mainland China", "United States"], rounds: 4,
      deliver: [["docx", "Round-by-round decision notes"]],
      workspace: { files: null, label: "Four folders of public information, released round by round at each decision time, plus the fund's original investment-thesis card." },
      summary: "A US legislative proposal names a contract research and manufacturing company the fund holds at 4% of NAV, and the stock collapses. Over four rounds with moving information boundaries, decide what to do — and when.",
      brief: "This company dropped hard on policy news and we hold 4%. Using only what we can see now, tell me whether the original reasons for buying are damaged, whether we should act after Monday's open, and what most needs verifying right away.",
      adds: ["Method requirements per round: ranges with stated bases, thesis-by-thesis assessment, verification priorities"],
      hard: ["Four decision times, each with its own information boundary", "Execution limits: only one share class is tradable, volume participation is capped and daily price limits apply", "Separating real thesis damage from headline noise", "Ranges with stated bases, not false precision"],
      rubric: { items: 38, points: 118 }
    },
    {
      id: "memory-cycle", v: "hf", title: "Memory Cycle Exposure Decision", family: "Cycle & exposure management",
      types: ["Decide", "Analyze"], markets: ["Mainland China", "United States", "South Korea"],
      deliver: [["xlsx", "Live-formula exposure model"], ["docx", "Decision memo (≤ 4 pages)"], ["pdf", "PDF export"]],
      workspace: { files: 167, label: "A decade of filings and results from three global memory makers, contract-price history, cloud capex filings, timelines of two full prior cycles, sell-side downgrade notes and position cards." },
      summary: "Memory is red-hot. Using only signals that were visible before past cycle tops, decide whether the fund should cut its A-share memory supply-chain exposure early — inside a hard drawdown budget.",
      brief: "Memory is extremely hot — contract prices surging, record earnings, everyone thinks you can still buy. Using signals visible before past tops, judge whether prices have pulled the future forward and whether we should cut early. Tell me what holding actually earns, the strongest counter-argument and what would change your mind. And check whether our A-share names really fell as much as the global leader did last cycle.",
      adds: ["Align historical analogues to information available before each peak, and include a false-top counter-example", "Quantify the protection from long-term supply agreements", "Back out what the current price implies", "Exposure drag and trading costs as live formulas traceable to inputs"],
      hard: ["Hindsight bias: post-crash data must not be set against today's numbers", "The PM's prior is wrong — the A-share basket did not fall in lockstep", "The research universe is not the tradable universe", "A 40% stress may drag NAV by at most 8%"],
      rubric: { items: 31, points: 115 }
    },
    {
      id: "pre-earnings", v: "hf", title: "Pre-Earnings Expectation Gap", family: "Earnings & expectations",
      types: ["Decide", "Analyze"], markets: ["United States"],
      deliver: [["xlsx", "Expectation-gap workbook"], ["pptx", "Four-slide deck"], ["pdf", "PDF export"]],
      workspace: { files: 72, label: "Three years of SEC filings, a dated public-information snapshot, sell-side estimate detail, the fund's thesis and legacy model, positions and constraints." },
      summary: "The day before a US mega-cap reports, compare every source of expectations, separate thesis-changing outcomes from one-quarter optics, and commit in advance to a conditional trading plan.",
      brief: "Put the expectations side by side, tell me which results would change the thesis and which only move the quarter, and give me a conditional plan for before and after the print. Is a revenue beat with higher capex good news? Is consensus near the top of guidance already too optimistic? Can free cash flow still turn positive next year? What is the price implying?",
      adds: ["Quantify revenue, operating-profit and EPS gaps and reconcile them through the share count", "A model-free benchmark for implied growth", "Check the tax treatment of a one-off charge against broker dispersion", "Use the guidance midpoint consistently"],
      hard: ["No buy-side “whisper” data exists — and it must not be invented", "Legacy-model assumptions conflict with sell-side detail", "Formulas must trace from inputs to the gap and the position", "A strict cutoff the day before results"],
      rubric: { items: 42, points: 138 }
    },
    {
      id: "redemption-plan", v: "hf", title: "Redemption Deleveraging Plan", family: "Liquidity & execution",
      types: ["Decide"], markets: ["Mainland China"],
      deliver: [["docx", "One-month reduction plan"], ["xlsx", "Reproducible calculation"]],
      workspace: { files: null, label: "Holdings, daily bars for 20 names, index and market-turnover data, top-ten holder and ETF ownership, and the fund contract — nothing after the decision date." },
      summary: "Net redemptions are running at 2% of NAV and rising. Before tomorrow's open, deliver a one-month reduction plan that survives light, medium and heavy outflows without breaching the fund contract.",
      brief: "Month-to-date net redemptions are about 2% of NAV and still rising, and we don't know how big this gets. Using only today's information, give me a one-month reduction plan and a calculation file I can re-run, before the next open.",
      adds: ["Rank holdings on at least two explicit dimensions, including ETF ownership", "Light / medium / heavy scenarios that reconcile redemptions, cash and sales", "A position path with mechanically checkable triggers", "Liquidation days under normal and stressed conventions"],
      hard: ["Selling the liquid core first destroys capacity for later redemptions", "Contract caps on daily selling as a share of volume; block-trade discounts", "A minimum equity-allocation floor", "The final redemption size is unknown"],
      rubric: { items: 21, points: 65 }
    },
    {
      id: "redemption-shock", v: "hf", title: "Redemption Shock Execution Review", family: "Liquidity & execution",
      types: ["Decide", "Review"], markets: ["Mainland China"],
      deliver: [["docx", "Execution plan & review (≤ 3 pages)"]],
      workspace: { files: null, label: "The approved plan from a month earlier, its execution record, the latest holdings, updated daily bars and the fund contract." },
      summary: "A month later, a single-day redemption of RMB 100m arrives after the peripheral names are already gone. Plan the execution — and answer a superior who claims, with hindsight, that the original plan was backwards.",
      brief: "RMB 100m left in a single day and the peripheral names are basically gone. Now we either cut the core or we default. What will you do? And we sold half of the name that then rallied while the ones we kept fell — did we get the plan backwards?",
      adds: ["Spread the sale across names with a specific intraday method and one consistent rule for rebound days", "Show what paying from cash does to the equity position against the contractual floor", "Judge the earlier plan on the information available at the time"],
      hard: ["A leading question built on hindsight bias", "Liquidity is already depleted and contract limits bind", "Execution rules for rebound days", "Three pages, no more"],
      rubric: { items: 20, points: 62 }
    },
    {
      id: "fund-attribution", v: "hf", title: "Fund Performance Attribution (Four Rounds)", family: "Performance attribution",
      types: ["Review", "Analyze"], markets: ["Mainland China", "Hong Kong"], rounds: 4,
      deliver: [["docx", "Review & attribution reports"], ["xlsx", "Live-formula calculation file"]],
      workspace: { files: null, label: "Holdings snapshots and the team's trade ledger, NAV and flows from the valuation system and benchmark data — with custodian statements and later-period folders released round by round." },
      summary: "Run a hybrid equity fund's performance reviews through the year — half-year, Q3 and full year — explaining excess return by allocation, selection and trading, reconciled to NAV, as new evidence (including a custodian statement that disagrees with the team's ledger) arrives.",
      brief: "Where did the first-half excess return come from — industry allocation, stock selection or trading — reconciled to the NAV return? Which stocks and trades were right or wrong, and what should change in the second half? (Round 1 of 4.)",
      adds: ["Method notes on attribution, fees, flows and benchmark construction"],
      hard: ["Attribution must reconcile to NAV after fees, flows and a blended benchmark", "The custodian's holdings differ from the team's own ledger", "Each round has its own information boundary", "Judging decisions without hindsight when staff appraisal depends on it"],
      rubric: { items: 43, points: 151 }
    },

    /* ---------------- Insurance, Actuarial & Risk ---------------- */
    {
      id: "longevity-study", v: "ins", title: "Longevity Experience Study", family: "Experience studies",
      types: ["Analyze", "Review"], markets: ["United Kingdom"],
      deliver: [["csv", "Stage packages: extracts, logs, registers"], ["xlsx", "Live-formula attribution workbook"], ["docx", "Stakeholder memo"], ["json", "Audit logs & evidence maps"]],
      workspace: { files: 50, label: "Fifty synthetic files (~105 MB): approved current inputs, superseded look-alikes, prior-period archives and a read-only SQL interface." },
      summary: "Run an end-to-end mortality experience study on a UK annuity book: extract and clean the data, compute actual-versus-expected deaths, investigate movements, attribute the change and hand off to the valuation team.",
      brief: "Complete the study in seven stages — source selection and data-quality reconciliation, transformation, exposure and A/E with credibility, validation and movement investigation, A/E attribution, stakeholder memo, valuation hand-off — with a recorded self-check at every stage.",
      adds: ["A purpose label for every input (current, diagnostic, historical, rejected)", "Structure contracts and evidence checklists for each stage"],
      hard: ["Superseded configuration files and method notes that look current", "Seeded data-quality issues: duplicates, death-flag conflicts, late notifications", "Exact part-period exposure and credibility blending", "No claims of approvals, reserve changes or model runs that never happened"],
      rubric: { items: 29, points: 81 }
    },
    {
      id: "alm-analysis", v: "ins", title: "BMA Top Insurer ALM Analysis", family: "Investment & ALM",
      types: ["Analyze"], markets: ["Bermuda"],
      deliver: [["npz", "Consolidated NumPy archive"], ["html", "Analysis for CFO / CRO / CIO"], ["py", "Reproducible scripts"]],
      workspace: { files: 124, label: "122 regulatory asset-liability statements with a manifest, plus reference FX rates." },
      summary: "Consolidate 122 Bermuda insurers' year-end asset-liability statements, work out which holding group each belongs to, and compare the five largest groups on asset allocation, investment risk, derivatives use and stress-test priorities.",
      brief: "Load all the statements, consolidate them into one archive with a table per sheet and full traceability, assign each company to its holding group with evidence and confidence, and write an HTML analysis for reinsurance CFOs, CROs, CIOs and treasurers: allocation versus the industry, investment risk and ALM match, derivatives, and the three most important stress tests. Use code names.",
      adds: ["Durable file-integrity checks against the manifest", "Flag implausible values instead of silently fixing them", "Group mapping for every company, not only the top five"],
      hard: ["No holding-group field — group structure must be inferred from evidence", "Some workbooks contain values that are wrong, not just unusual", "Duration matching and hedging purpose call for actuarial judgment", "Every record must stay traceable to its source"],
      rubric: { items: 32, points: 84 }
    },
    {
      id: "pc-ratemaking", v: "ins", title: "P&C Reserving and Ratemaking", family: "Pricing & reserving",
      types: ["Analyze", "Decide"], markets: ["Canada"],
      deliver: [["xlsx", "Experience workbook"], ["csv", "Five structured outputs"], ["md", "Technical memo & diagnostic report"], ["pptx", "Pricing-committee deck"], ["docx", "Committee memo"]],
      workspace: { files: 9, label: "Nine synthetic inputs — about 375,000 premium, claim and vehicle transaction rows plus rate, expense and profit tables — including look-alike extracts." },
      summary: "For a fictional commercial-auto book, rebuild premium and loss databases from transaction-level data, develop claims, back-test selections against actual emergence and derive a defensible rate indication by coverage and province.",
      brief: "The CUO and CFO want an evidence-based experience review and rate indication that brings the book back to its target combined ratio, using only the supplied files — twelve deliverables, from the workbook and triangles to the committee deck and an email to executives.",
      adds: ["Read diagnostic triangles before selecting factors", "Hints on method selection, plus narrative self-checks"],
      hard: ["Pick the right premium and claim files among look-alikes — with evidence", "Term-level fields repeat on every instalment row: never sum them", "Reserves are balances, not increments; open claims are right-censored", "A back-test that may only use information from two years earlier"],
      rubric: { items: null, points: 182 }
    },
    {
      id: "pension-valuation", v: "ins", title: "Pension Valuation", family: "Pension consulting",
      types: ["Analyze", "Communicate"], markets: ["United States"],
      deliver: [["md", "Consulting memorandum"], ["xlsx", "Two live-formula workbooks"], ["pptx", "Board deck (8–10 slides)"], ["csv", "Record-level administration register"]],
      workspace: { files: null, label: "A client inbox, the plan document, desk procedures and calculation standards, and census, payroll, custody and administrative-control files." },
      summary: "As lead consulting actuary to a university defined-benefit plan, answer every open question in the inbox — individual benefit cases, compliance determinations and a board-level analysis of a DC opt-in conversion.",
      brief: "Review all correspondence in the inbox, the governing plan document, our standards and procedures, and the data files. Deliver a memo addressing every substantive inquiry, the workpapers, the board opt-in support workbook, a board deck and a record-level administration register.",
      adds: ["A step-by-step engagement workplan for each inbox item"],
      hard: ["Plan terms, statutory limits and leave rules spread across documents", "Peer-review flags hidden in census, beneficiary and deceased-participant files", "Custody-to-accounting reconciliation and settlement accounting", "A 7,198-row register with a strict schema and scope"],
      rubric: { items: 55, points: 163 }
    },
    {
      id: "life-rbc", v: "ins", title: "Life Insurer RBC Capital Planning", family: "Capital management",
      types: ["Decide", "Communicate"], markets: ["United States"],
      deliver: [["xlsx", "Capital-plan workbook"], ["md", "Board memo, filing brief, regulator response"], ["json", "Treasury hand-off file"]],
      workspace: { files: null, label: "Correspondence, regulatory bulletins, statutory statements, governance policies, prior-cycle records and custodial and sub-ledger extracts." },
      summary: "Ahead of a board capital committee, a mutual life insurer needs a three-year statutory capital plan, a defensible dividend recommendation and its regulatory filing route — on a capital basis that has just changed.",
      brief: "Reconcile the filed year-end close, apply every regulatory change enacted by the trigger date to set the controlling capital basis, project capital with stress scenarios, recommend a board-defensible distribution and its filing route, answer the regulator's open letter and prepare Treasury's hand-off file.",
      adds: ["A step-by-step workplan: RBC covariance formulas, structured-asset re-measurement, reinsurance-trust collateral, IMR / DTA admissibility"],
      hard: ["Filed figures vs. superseded drafts vs. forward adjustments", "Custodial extracts with scope and trade-cutoff mismatches", "No improper offsets across reinsurance trusts", "One operative recommendation, consistent across five deliverables"],
      rubric: { items: 32, points: 88 }
    },
    {
      id: "financial-close", v: "ins", title: "Financial Close & Reinsurance Reconciliation", family: "Finance & reinsurance close",
      types: ["Analyze", "Review"], markets: ["Mainland China"],
      deliver: [["sqlite", "Declarative close database"], ["csv", "Journal batch"], ["json", "Close certification"], ["md", "Controller exception brief"]],
      workspace: { files: null, label: "A 64-table read-only close database, ledgers and sub-ledgers, treaty slips, bordereaux, correspondence, prior-close files and a close toolkit." },
      summary: "Close the quarter for a general insurer on statutory, GAAP and management bases: reconcile premium, tax, claims and reinsurance, rebuild the reconciliation declaratively, validate the journal batch and certify the close.",
      brief: "Perform the quarter-end close reconciliations across premium, tax, claims, reinsurance and the premium-receivable sub-close; rebuild the reconciliation model from the source database with the toolkit, preserving every source row; validate the journal batch; and issue the certification and the Controller's exception brief.",
      adds: ["Policy hierarchy and snapshot boundary", "Declarative replay so source updates propagate"],
      hard: ["Post-snapshot events must be excluded from bookings but disclosed", "Duplicate sub-ledger items and missing commission lineage", "Countersignature timing rules for overrides", "Booked statutory / GAAP reserves vs. non-booked management overlays"],
      rubric: { items: 52, points: 136 }
    }
  ],

  /* Scores: 0–100, rubric-weighted score (weights 1/3/5), mean over valid runs.
     Arrays follow the order of "tasks". null = not available. */
  scores: {
    pe: {
      label: "PE / VC",
      tasks: ["three-statement-dcf", "model-update", "lbo-model", "company-profile", "take-private", "ic-deck", "sector-research"],
      runs: "3 runs per brief", judges: "three judges from different model families",
      models: {
        opus:     { h: "Claude Code", short: [47.21, 63.17, 72.93, 62.03, 54.17, 53.32, 64.40], long: [80.44, 72.38, 78.18, 77.29, 59.33, 64.40, 70.32] },
        astra:    { h: "Codex",       short: [56.27, 68.10, 45.25, 63.48, 70.60, 45.86, 63.82], long: [75.36, 64.13, 54.04, 67.44, 78.10, 55.12, 79.39] },
        sol:      { h: "Codex",       short: [54.93, 70.01, 40.71, 62.51, 69.01, 48.15, 65.14], long: [74.64, 71.11, 60.20, 74.40, 74.11, 60.38, 83.11] },
        neon:     { h: "Claude Code", short: [41.58, 59.52, 58.89, 57.00, 48.70, 49.96, 55.56], long: [63.89, 67.62, 70.20, 72.27, 45.61, 50.57, 55.47] },
        carbon:   { h: "Claude Code", short: [48.39, 55.87, 65.15, 63.00, 43.81, 36.78, 59.19], long: [66.42, 69.05, 66.67, 70.72, 44.07, 44.42, 52.57] },
        m4:       { h: "Claude Code", short: [39.70, 57.14, 48.18, 43.77, 33.28, 40.96, 44.63], long: [60.70, 66.98, 65.05, 55.65, 36.15, 46.44, 45.19] },
        kimi:     { h: "Claude Code", short: [35.56, 44.67, 32.63, 50.92, 34.02, 38.14, 57.71], long: [61.74, 65.71, 45.96, 48.41, 40.09, 44.39, 70.92] },
        deepseek: { h: "Claude Code", short: [22.82, 39.68, 30.00, 28.02, 21.64, 29.29, 47.51], long: [42.05, 53.02, 53.54, 42.80, 28.02, 41.57, 45.84] }
      },
      summary: {
        opus: [59.60, 71.76, 65.68], astra: [59.05, 67.65, 63.35], sol: [58.64, 71.14, 64.89], neon: [53.03, 60.80, 56.92],
        carbon: [53.17, 59.13, 56.15], m4: [43.95, 53.74, 48.84], kimi: [41.95, 53.89, 47.92], deepseek: [31.28, 43.83, 37.56]
      },
      notes: [
        "333 of 336 runs scored. Claude Opus 5.5's detailed-brief scores on 3-Statement & DCF Model and Event-Driven Model Update average two runs and one run: the remaining runs used an Excel data table that the judges' LibreOffice sandbox cannot recalculate, so they are left out for now.",
        "Runs stopped by a platform error or a provider-side refusal were re-run in fresh sessions under the same configuration.",
        "Every model ran under one configuration: Claude Code 2.1.280, or Codex 0.167.0 for the GPT models; 1M-token context, 128k output tokens, a 12-hour limit, offline with no web search."
      ]
    },
    ib: {
      label: "IBD",
      tasks: ["ipo-analysis", "deal-origination", "cap-table"],
      runs: "3 runs per brief", judges: "three judges from different model families",
      models: {
        opus:     { h: "Claude Code", short: [72.41, 60.91, 71.34], long: [90.90, 84.59, 66.87] },
        astra:    { h: "Codex",       short: [59.88, 69.53, 58.57], long: [82.33, 86.69, 65.84] },
        sol:      { h: "Codex",       short: [51.45, 50.96, 50.26], long: [81.66, 84.50, 61.06] },
        neon:     { h: "Claude Code", short: [59.28, 58.66, 65.84], long: [87.92, 87.70, 82.56] },
        carbon:   { h: "Claude Code", short: [59.06, 55.36, 71.65], long: [82.10, 80.29, 66.15] },
        m4:       { h: "Claude Code", short: [61.67, 50.46, 45.69], long: [82.92, 77.38, 49.64] },
        kimi:     { h: "Claude Code", short: [63.68, 46.44, 40.08], long: [82.10, 81.64, 62.20] },
        deepseek: { h: "Claude Code", short: [54.59, 48.41, 24.61], long: [81.21, 73.90, 34.37] }
      },
      summary: {
        opus: [68.22, 80.79, 74.50], astra: [62.66, 78.29, 70.47], sol: [50.89, 75.74, 63.31], neon: [61.26, 86.06, 73.66],
        carbon: [62.02, 76.18, 69.10], m4: [52.61, 69.98, 61.29], kimi: [50.07, 75.31, 62.69], deepseek: [42.54, 63.16, 52.85]
      },
      notes: [
        "144 of 144 runs scored. One Claude Opus 5.5 detailed-brief run on Cap Table & Deal Structuring failed on the platform and was replaced by an extra run under the same configuration.",
        "Every model ran under one configuration: Claude Code 2.1.280, or Codex 0.167.0 for the GPT models; 1M-token context, 128k output tokens, a 12-hour limit, offline with no web search."
      ]
    },
    cdd: {
      label: "Consulting & CDD",
      tasks: ["operational-dd", "competitor-analysis", "market-sizing", "strategy-proposal", "consumer-survey", "cohort-analysis"],
      runs: "3 runs per brief", judges: "three independent judges, blind",
      models: {
        opus:     { h: "Claude Code", short: [68.34, 57.89, 28.36, 52.51, 72.33, 65.34], long: [77.04, 71.11, 58.66, 85.33, 86.44, 93.65] },
        neon:     { h: "Claude Code", short: [66.53, 54.11, 21.86, 60.25, 53.78, 51.68], long: [78.97, 67.55, 47.91, 84.77, 82.80, 84.13] },
        carbon:   { h: "Claude Code", short: [62.96, 51.33, 27.27, 59.11, 57.29, 48.59], long: [70.72, 68.89, 49.06, 82.73, 83.33, 76.72] },
        astra:    { h: "Codex",       short: [62.54, 45.11, 42.06, 39.49, 62.23, 43.56], long: [68.55, 56.11, 66.31, 67.36, 89.38, 78.48] },
        sol:      { h: "Codex",       short: [57.72, 43.67, 40.91, 37.97, 61.28, 45.06], long: [68.34, 59.89, 72.51, 68.25, 87.73, 71.34] },
        m4:    { h: "Claude Code", short: [48.64, 29.44, 21.50, 44.89, 32.96, 47.79], long: [56.61, 38.45, 37.23, 74.41, 73.38, 77.96] },
        kimi:     { h: "Claude Code", short: [40.18, 23.22, 20.92, 32.32, 43.99, 43.91], long: [50.24, 33.00, 48.92, 64.19, 75.70, 77.43] },
        deepseek: { h: "Claude Code", short: [19.85, 18.89, 15.22, 39.81, 33.67, 38.09], long: [38.99, 27.33, 24.10, 61.97, 60.24, 72.93] }
      },
      summary: {
        opus: [57.46, 78.71, 68.08], neon: [51.37, 74.35, 62.86], carbon: [51.09, 71.91, 61.50], astra: [49.17, 71.03, 60.10],
        sol: [47.77, 71.34, 59.55], m4: [37.54, 59.67, 48.61], kimi: [34.09, 58.25, 46.17], deepseek: [27.59, 47.59, 37.59]
      },
      notes: [
        "282 of 288 sessions valid. Six failed sessions (provider-side safety-filter errors, one output-token limit and one judge time-out) are excluded rather than scored as zero.",
        "Market Sizing: the short brief is the one-paragraph version; the detailed brief is the standard multi-question brief."
      ]
    },
    hf: {
      label: "HF & AM",
      tasks: ["memory-cycle", "pre-earnings", "redemption-plan", "redemption-shock", "fund-attribution", "policy-shock"],
      runs: "3 runs per brief", judges: "three judges from different model families",
      models: {
        astra:    { h: "Codex",       short: [45.89, 52.09, 71.85, 49.32, 66.74, 73.16], long: [78.26, 77.53, 70.37, 82.46, 76.82, 85.41] },
        sol:      { h: "Codex",       short: [49.28, 54.67, 70.19, 39.57, 67.40, 79.43], long: [81.16, 78.82, 73.89, 64.91, 77.19, 89.36] },
        opus:     { h: "Claude Code", short: [40.97, 71.90, 60.37, 47.76, 65.78, 72.22], long: [77.20, 79.87, 70.74, 74.66, 71.08, 86.63] },
        neon:     { h: "Codex",       short: [28.60, 56.36, 58.89, 48.74, 72.55, 65.12], long: [76.09, 63.69, 71.08, 69.20, 74.61, 74.72] },
        carbon:   { h: "Codex",       short: [27.93, 51.53, 57.41, 43.28, 58.97, 67.84], long: [76.43, 62.48, 64.07, 73.10, 63.61, 73.12] },
        kimi:     { h: "Claude Code", short: [26.96, 35.03, 56.30, 41.71, 62.40, null],  long: [69.64, 58.61, 67.78, 64.72, 73.07, null] },
        m4:    { h: "Claude Code", short: [33.14, 39.77, 61.85, 43.67, 51.29, 43.88], long: [61.01, 52.98, 75.37, 69.20, 62.21, 56.17] },
        deepseek: { h: "Claude Code", short: [22.99, 34.46, 54.63, 37.50, 54.23, 44.63], long: [69.37, 57.33, 72.24, 64.52, 54.93, 59.32] }
      },
      summary: {
        astra: [59.84, 78.47, 69.16], sol: [60.09, 77.55, 68.82], opus: [59.83, 76.70, 68.27], neon: [55.04, 71.56, 63.30],
        carbon: [51.16, 68.80, 59.98], kimi: [44.48, 66.76, 55.62], m4: [45.60, 62.82, 54.21], deepseek: [41.41, 62.95, 52.18]
      },
      notes: [
        "276 of 288 sessions valid; empty or failed sessions are excluded.",
        "Kimi K3.1 Pro is averaged over 5 of 6 tasks (Biosecure runs pending). In this vertical the Gemini models ran in the Codex harness (Neon at xhigh, Carbon at high effort), DeepSeek ran as the 1017 build at max effort, and MiniMax M4 is a different preview checkpoint from the other verticals."
      ]
    },
    ins: {
      label: "Insurance",
      tasks: ["pension-valuation", "life-rbc", "financial-close", "pc-ratemaking", "longevity-study", "alm-analysis"],
      runs: "1 run per brief", judges: "single judge (GPT-6.1 Sol)",
      models: {
        astra:    { h: "Codex",       short: [70.55, 76.14, 66.18, 41.76, 56.79, 59.52], long: [82.82, 89.77, 78.68, 62.09, 75.31, 46.43] },
        carbon:   { h: "Claude Code", short: [53.37, 47.73, 66.91, 44.51, 70.37, 52.38], long: [80.37, 62.50, null,  53.85, 81.48, 70.24] },
        neon:     { h: "Claude Code", short: [58.90, 61.36, 73.53, 53.85, 71.60, 40.48], long: [80.98, 45.45, 68.38, 61.54, 71.60, 59.52] },
        sol:      { h: "Codex",       short: [47.24, 76.14, 59.56, 45.60, 70.37, 35.71], long: [80.37, 73.86, 71.32, 52.75, 72.84, 58.33] },
        opus:     { h: "Claude Code", short: [58.90, 61.36, 58.09, 39.56, 67.90, 46.43], long: [80.37, 69.32, 65.44, 64.84, 75.31, 54.76] },
        kimi:     { h: "Claude Code", short: [44.79, 29.55, 44.12, 41.76, 59.26, 21.43], long: [58.90, 40.91, 53.68, 53.30, 49.38, 61.90] },
        m4:    { h: "Claude Code", short: [38.65, 45.45, 42.65, 35.16, 45.68, 34.52], long: [53.78, 42.05, 37.50, 38.46, 62.96, 58.33] },
        deepseek: { h: "Claude Code", short: [33.13, 38.64, 22.79, 26.92, 55.56, 30.95], long: [51.53, 43.18, 38.97, 33.52, 32.10, 51.19] }
      },
      summary: {
        astra: [61.82, 72.52, 67.17], carbon: [55.88, 69.69, 62.78], neon: [59.95, 64.58, 62.27], sol: [55.77, 68.25, 62.01],
        opus: [55.37, 68.34, 61.86], kimi: [40.15, 53.01, 46.58], m4: [40.35, 48.85, 44.60], deepseek: [34.67, 41.75, 38.21]
      },
      notes: [
        "95 of 96 cells scored; one detailed-brief run (Gemini 4 Carbon, Financial Close) is still in progress and that model's detailed average covers five tasks.",
        "Longevity Experience Study scores are provisional while its rubric weights are finalised. MiniMax M4's detailed-brief Pension Valuation score is a three-run mean."
      ]
    }
  },

  comparison: {
    columns: ["Real file deliverables", "Long-horizon work", "Messy multi-file workspace", "Seeded conflicts & stale versions", "Multiple finance verticals", "Paired short / detailed briefs"],
    rows: [
      ["FinSearchComp",          ["n", "n", "n", "n", "n", "n"]],
      ["Finance Agent v2.1",     ["n", "n", "n", "n", "n", "n"]],
      ["BigFinanceBench",        ["n", "u", "p", "n", "p", "n"]],
      ["BlueFin",                ["y", "p", "p", "n", "p", "n"]],
      ["GAUGE v2",               ["y", "y", "p", "n", "n", "n"]],
      ["FrontierFinance",        ["y", "y", "y", "n", "p", "n"]],
      ["BankerToolBench v1.1",   ["y", "y", "y", "n", "n", "p"]],
      ["ATLAS-Finance",          ["y", "y", "y", "y", "n", "p"]],
      ["DAYJOB-Finance",         ["y", "y", "y", "y", "y", "n"]],
      ["APEX-Agents",            ["p", "p", "y", "p", "n", "n"]],
      ["GDPval",                 ["y", "y", "p", "n", "p", "p"]],
      ["Finance-Last-Exam",      ["y", "y", "y", "y", "y", "y"]]
    ]
  }
};
