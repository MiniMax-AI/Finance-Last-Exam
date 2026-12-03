/* Finance-Last-Exam — page behaviour. Vanilla JS, no dependencies.
   Data: assets/js/data.js, plus assets/js/data.zh.js on the Chinese page (zh/index.html). */
(function () {
  "use strict";
  var F = window.FLE;
  if (!F) return;
  document.documentElement.classList.add("js");

  /* ---------------- helpers ---------------- */
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fmt(n, d) { return n == null || isNaN(n) ? "—" : Number(n).toFixed(d == null ? 1 : d); }
  function vals(o) { return Object.keys(o).map(function (k) { return o[k]; }); }
  function mean(a) {
    var x = a.filter(function (v) { return v != null && !isNaN(v); });
    return x.length ? x.reduce(function (p, c) { return p + c; }, 0) / x.length : null;
  }
  function uniq(a) { return a.filter(function (v, i) { return a.indexOf(v) === i; }); }
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------------- language ---------------- */
  var LANG = /^zh/i.test(document.documentElement.getAttribute("lang") || "") ? "zh" : "en";
  var Z = LANG === "zh" ? window.FLE_ZH || null : null;
  var STR = {
    en: {
      nTasks: function (n) { return n + " tasks"; }, scored: "Scored", inEval: "In evaluation",
      filesChip: function (n) { return n + (n === 1 ? " file" : " files"); },
      roundsChip: function (n) { return n + " rounds"; },
      itemsChip: function (n) { return n + " rubric items"; },
      avgAria: "Average across models", short: "Short", detailed: "Detailed", average: "Average",
      scoresSoon: "Scores coming soon", listSep: ", ",
      allVerticals: "All verticals", anyType: "All", noMatch: "No task matches these filters.",
      resetFilters: "Reset filters", resetAll: "Reset all filters",
      sortLabel: { files: "Most files", items: "Most rubric items" },
      instAll: "All institutions", instPrev: "Previous institutions", instNext: "Next institutions",
      instPause: "Pause carousel", instPlay: "Resume carousel",
      voicePrev: "Previous quote", voiceNext: "Next quote",
      lbNotesTitle: "Methodology & scoring notes",
      instCats: { pe: "Buy-side mega-funds", ib: "Bulge-bracket banks", cdd: "Strategy consultancies", ins: "Insurers & reinsurers" },
      instCatShort: { pe: "Buy-side", ib: "Banks", cdd: "Consulting", ins: "Insurance" },
      count: function (n, s, e) { return n + (n === 1 ? " task" : " tasks") + (e ? " · " + s + " scored · " + e + " in evaluation" : n ? " · all scored" : ""); },
      decisionRounds: function (n) { return n + " decision rounds"; }, close: "Close",
      kShortBrief: "The short brief · paraphrased", kAdds: "What the detailed brief adds", kHard: "What makes it hard",
      kWorkspace: "Workspace", fileWord: function (n) { return n === 1 ? "file" : "files"; }, dataRoom: "Data room",
      kDeliver: "Deliverables", artifactWord: function (n) { return n === 1 ? "artifact" : "artifacts"; },
      kRubric: "Rubric", itemsWord: "items", pointsWord: "points", inCalib: "In calibration",
      rubricPts: function (p) { return p + " weighted points; binary items at 1 · 3 · 5."; },
      rubricBin: "Binary items weighted 1 · 3 · 5.", rubricPending: "Expert rubric being finalised with the scoring run.",
      kScores: function (s, l) { return "Model scores · short vs. detailed brief · average across models " + s + " / " + l; },
      model: "Model", vertPending: "Scores for this vertical are being finalised",
      dlgFoot: "Desensitised summary: company names, identifying figures and exact prompt wording are abstracted. Both briefs are scored against the same expert rubric.",
      brief: { short: "Short brief", long: "Detailed brief", avg: "Average of both briefs" },
      overallTab: "Overall", overall: "Overall", soon: "Soon", axisSr: ", 0 to 100",
      ranked: function (b) { return "Ranked by the " + b.toLowerCase() + "."; },
      capBar: " Bars start at zero and are drawn to scale, 0–100.",
      lower: function (s) { return s.toLowerCase(); },
      allTasks: "All tasks", modelMean: "Model mean", byVertical: "By vertical", byTask: "By task",
      scoringInProgress: "Scoring in progress",
      soonText: function (n) { return n + " tasks are built and are being run through the same protocol: eight models, both briefs, practitioner rubrics and independent agentic judges. Results will appear here when the scoring run is final."; },
      overallTitle: function (n) { return "Overall · " + ["zero", "one", "two", "three", "four", "five", "six", "seven"][n] + " verticals"; },
      overallMeta: function (n, u) { return n + " tasks · equal weight per task · updated " + u; },
      domainMeta: function (n, r, j) { return n + " tasks · " + r + " · " + j; },
      overallNotes: function (n, counts, gaps) {
        return ["Overall is the simple mean of all " + n + " task scores, so every task counts equally and each vertical weighs in proportion to its number of tasks (" + counts.join(", ") + ")."]
          .concat(gaps.length ? ["Where a model has no valid score on a task, its mean covers the remaining tasks (see the " + (gaps.length > 1 ? gaps.slice(0, -1).join(", ") + " and " + gaps[gaps.length - 1] + " tabs" : gaps[0] + " tab") + ")."] : [])
          .concat(["Every vertical uses per-judge hard gates (89 red-line gates across 27 of the 28 tasks): each judge checks the gates independently and gives 0 if any gate fails; a run's score is the mean across judges.",
            "Harness and effort settings differ by vertical for some models (see each tab), so the overall view is indicative.",
            "Ordinary items pass or fail and carry a weight of 1, 3 or 5. Failed or empty sessions are never scored as zero: they are excluded or re-run."]);
      },
      wCount: function (name, k) { return name + " " + k; },
      scoreNote: "Per-judge hard gates on top of 1/3/5 weighted binary items: a judge scores 0 on any failed gate before judge scores are averaged. Failed or empty sessions are excluded or re-run.",
      senseAria: "Short versus detailed brief scores by model",
      senseTip: function (n, s, l) { return n + ": short " + s + ", detailed " + l; },
      f1k: "Best short-brief score in any vertical",
      f1text: function (left) { return "Given the brief a real MD would write, even the strongest model leaves " + left + "% of the expert-defined value on the table."; },
      pointsUnit: "points", f2k: "Average gain from the detailed brief",
      f2text: "Same task, same rubric: scores jump once the method is spelled out. That gap is the financial sense models do not yet bring on their own.",
      f3k: "Widest short-brief gap",
      f3text: "Wide gaps between the strongest and weakest model in every vertical — separating models at the frontier instead of saturating.",
      f4k: function (v) { return "Hardest vertical · " + v; },
      f4text: function (others) { return "The eight-model mean in the toughest vertical. Other vertical short-brief means: " + others + "."; },
      f4ShortLab: "Short brief mean", f4LongLab: "Detailed brief mean",
      f5num: "different leaders", f5k: "Short-brief leader by vertical",
      f5lead: "No model leads everywhere; each vertical exposes different strengths and blind spots.",
      benchmark: "Benchmark", mxY: "Yes", mxP: "Partial", mxN: "No", mxU: "Not reported",
      copied: "Copied", copyBib: "Copy BibTeX"
    },
    zh: {
      nTasks: function (n) { return n + " 个任务"; }, scored: "已评分", inEval: "评测中",
      filesChip: function (n) { return n + " 个文件"; },
      roundsChip: function (n) { return n + " 轮"; },
      itemsChip: function (n) { return n + " 条评分项"; },
      avgAria: "各模型平均分", short: "短版", detailed: "详版", average: "平均",
      scoresSoon: "评分即将公布", listSep: "、",
      allVerticals: "全部板块", anyType: "全部", noMatch: "没有符合筛选条件的任务。",
      resetFilters: "重置筛选", resetAll: "重置全部筛选",
      sortLabel: { files: "文件最多", items: "评分项最多" },
      instAll: "全部机构", instPrev: "向左切换", instNext: "向右切换",
      instPause: "暂停轮播", instPlay: "继续轮播",
      voicePrev: "上一条观点", voiceNext: "下一条观点",
      lbNotesTitle: "计分与评测说明",
      instCats: { pe: "买方巨头", ib: "顶级投行", cdd: "战略咨询", ins: "保险与再保险" },
      instCatShort: { pe: "买方巨头", ib: "顶级投行", cdd: "战略咨询", ins: "保险与再保险" },
      count: function (n, s, e) { return "共 " + n + " 个任务" + (e ? " · " + s + " 个已评分 · " + e + " 个评测中" : n ? " · 全部已评分" : ""); },
      decisionRounds: function (n) { return n + " 轮决策"; }, close: "关闭",
      kShortBrief: "短版说明 · 意译", kAdds: "详版说明补充了什么", kHard: "难点",
      kWorkspace: "工作区", fileWord: function () { return "个文件"; }, dataRoom: "数据室",
      kDeliver: "交付物", artifactWord: function () { return "份"; },
      kRubric: "评分细则", itemsWord: "条", pointsWord: "分", inCalib: "校准中",
      rubricPts: function (p) { return "加权总分 " + p + " 分；二元评分项，权重 1 · 3 · 5。"; },
      rubricBin: "二元评分项，权重 1 · 3 · 5。", rubricPending: "专家评分细则将随正式评分一并定稿。",
      kScores: function (s, l) { return "各模型得分 · 短版 vs 详版 · 模型平均 " + s + " / " + l; },
      model: "模型", vertPending: "该板块的评分正在定稿",
      dlgFoot: "脱敏摘要：公司名称、可识别的数字和原始提示词措辞均已抽象处理。两版说明使用同一份专家评分细则评分。",
      brief: { short: "短版说明", long: "详版说明", avg: "两版平均" },
      overallTab: "总榜", overall: "总体", soon: "即将推出", axisSr: "，0 到 100",
      ranked: function (b) { return "按" + b + "得分排名。"; },
      capBar: "条形从 0 开始，按 0–100 的实际比例绘制。",
      lower: function (s) { return s; },
      allTasks: "全部任务", modelMean: "模型均值", byVertical: "按板块", byTask: "按任务",
      scoringInProgress: "评分进行中",
      soonText: function (n) { return n + " 个任务已构建完成，正按同一流程评测：八个模型、两版说明、从业者编写的评分细则，以及独立的智能体评审。正式评分完成后，结果会在这里公布。"; },
      overallTitle: function (n) { return "总榜 · " + ["零", "一", "两", "三", "四", "五", "六", "七"][n] + "个板块"; },
      overallMeta: function (n, u) { return n + " 个任务 · 各任务等权 · 更新于 " + u; },
      domainMeta: function (n, r, j) { return n + " 个任务 · " + r + " · " + j; },
      overallNotes: function (n, counts, gaps) {
        return ["总榜为全部 " + n + " 个任务得分的简单平均：每个任务等权，各板块的权重与其任务数成正比（" + counts.join("、") + "）。"]
          .concat(gaps.length ? ["如某模型在个别任务上没有有效分数，该模型的均分按其余任务计算（见" + gaps.join("、") + "标签页的说明）。"] : [])
          .concat(["五个板块统一采用逐评委硬门禁（28 题中 27 题共设 89 条红线门禁）：每位评审独立执行门禁，任一条未过则该评审记 0 分，单次运行得分为各评审的均值。",
            "部分模型在不同板块使用的 harness 和推理强度不同（见各板块标签页），因此总榜仅供参考。",
            "普通评分项只判通过或不通过，权重为 1、3 或 5。失败或空的会话不按零分计：会被剔除或重跑。"]);
      },
      wCount: function (name, k) { return name + " " + k + " 个"; },
      scoreNote: "普通评分项权重 1/3/5，叠加逐评委硬门禁：任一门禁未过则该评审记 0 分，再对各评审取均值。失败或空的会话会被剔除或重跑。",
      senseAria: "各模型短版与详版说明得分对比",
      senseTip: function (n, s, l) { return n + "：短版 " + s + "，详版 " + l; },
      f1k: "各板块中短版说明的最高分",
      f1text: function (left) { return "面对真实 MD 会写的那种简短说明，即便是最强的模型，也有 " + left + "% 的专家定义价值没能拿到。"; },
      pointsUnit: "分", f2k: "详版说明带来的平均提升",
      f2text: "同一任务、同一评分细则：一旦把方法讲清楚，分数就大幅上升。这段差距，正是模型自己还拿不出来的金融判断力。",
      f3k: "最大板块首尾分差",
      f3text: "每个板块中，最强与最弱模型之间都有明显差距，能够有效区分前沿模型，而非趋于饱和。",
      f4k: function (v) { return "最难板块 · " + v; },
      f4text: function (others) { return "八个模型在最难板块上的短版与详版均分对比。其余板块短版均分：" + others + "。"; },
      f4ShortLab: "短版说明均分", f4LongLab: "详版说明均分",
      f5num: "个不同的第一名", f5k: "各板块短版第一名",
      f5lead: "没有哪个模型在所有板块都领先，每个板块暴露出的长处和盲区各不相同。",
      benchmark: "基准", mxY: "是", mxP: "部分", mxN: "否", mxU: "未报告",
      copied: "已复制", copyBib: "复制 BibTeX"
    }
  };
  var S = STR[LANG];
  function term(group, s) { var g = Z && Z.terms && Z.terms[group]; return g && g[s] != null ? g[s] : s; }
  function typesOf(t) { return t.types.map(function (x) { return term("types", x); }); }
  function marketsOf(t) { return t.markets.map(function (x) { return term("markets", x); }); }
  /* Chinese page: copy the translated text over the shared data. Ids, numbers, scores and
     filter keys stay as they are, so both pages compute exactly the same results. */
  function assign(dst, src) { if (dst && src) Object.keys(src).forEach(function (k) { dst[k] = src[k]; }); }
  if (Z) {
    assign(F.meta, Z.meta);
    F.verticals.forEach(function (v) { v.en = { name: v.name, short: v.short }; assign(v, (Z.verticals || {})[v.id]); });
    F.models.forEach(function (m) { assign(m, (Z.models || {})[m.id]); });
    F.tasks.forEach(function (t) {
      var z = (Z.tasks || {})[t.id] || {};
      t.en = { title: t.title, family: t.family };
      t.family = term("families", t.family);
      ["title", "summary", "brief", "note", "adds", "hard"].forEach(function (k) { if (z[k] != null) t[k] = z[k]; });
      if (z.workspace && t.workspace) t.workspace.label = z.workspace;
      if (z.deliver) t.deliver.forEach(function (d, i) { if (z.deliver[i]) d[1] = z.deliver[i]; });
    });
    Object.keys(Z.scores || {}).forEach(function (d) { assign(F.scores[d], Z.scores[d]); });
    if (Z.comparison && Z.comparison.columns) F.comparison.columns = Z.comparison.columns;
  }

  var V = {}; F.verticals.forEach(function (v) { V[v.id] = v; });
  var M = {}; F.models.forEach(function (m) { M[m.id] = m; });
  var T = {}; F.tasks.forEach(function (t) { T[t.id] = t; });
  /* scored verticals, in the order of F.verticals (PE & Fundamental Research, IBD, AM & Risk, Consulting & CDD, Insurance) */
  var DOMAINS = F.verticals.map(function (v) { return v.id; }).filter(function (d) { return F.scores[d]; });

  /* overall = task-weighted mean of the vertical summaries (every task counts equally, so each
     vertical weighs in proportion to its number of tasks). Per-task scores are not published. */
  function overallSummary() {
    var res = {};
    F.models.forEach(function (m) {
      var ws = 0, wl = 0, ns = 0, nl = 0;
      DOMAINS.forEach(function (d) {
        var sc = F.scores[d], sm = sc.summary[m.id], w = sc.tasks.length;
        if (!sm) return;
        if (sm[0] != null) { ws += sm[0] * w; ns += w; }
        if (sm[1] != null) { wl += sm[1] * w; nl += w; }
      });
      var ms = ns ? ws / ns : null, ml = nl ? wl / nl : null;
      res[m.id] = [ms, ml, ms != null && ml != null ? (ms + ml) / 2 : null];
    });
    return res;
  }
  function gapVerticals() { return []; }
  function summaryFor(tab) { return tab === "overall" ? overallSummary() : F.scores[tab].summary; }

  /* colour scale for heatmap cells (lively fresh mint-emerald) */
  var STOPS = [[0, [255, 241, 240]], [15, [248, 248, 250]], [30, [230, 247, 240]], [48, [168, 228, 204]], [65, [58, 178, 132]], [80, [20, 134, 92]]];
  function heat(v) {
    if (v == null) return { bg: "transparent", fg: "#A09CAE" };
    var x = Math.max(STOPS[0][0], Math.min(STOPS[STOPS.length - 1][0], v)), i = 0;
    while (i < STOPS.length - 2 && x > STOPS[i + 1][0]) i++;
    var a = STOPS[i], b = STOPS[i + 1], t = (x - a[0]) / (b[0] - a[0]);
    var c = a[1].map(function (ch, k) { return Math.round(ch + (b[1][k] - ch) * t); });
    return { bg: "rgb(" + c.join(",") + ")", fg: v >= 62 ? "#FFFFFF" : "#1C1B22" };
  }

  /* ---------------- nav ---------------- */
  var nav = $("#nav");
  function updateNav() {
    if (window.scrollY < 30) { nav.classList.remove("is-solid", "is-ink"); return; }
    var el = document.elementFromPoint(window.innerWidth / 2, 80);
    var sec = el && el.closest ? el.closest("section, footer") : null;
    nav.classList.remove("is-ink");
    nav.classList.add("is-solid");
  }
  var ticking = false;
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(function () { updateNav(); ticking = false; }); }
  }, { passive: true });
  updateNav();

  var toggle = $(".nav-toggle");
  toggle.addEventListener("click", function () {
    var open = nav.classList.toggle("menu-open");
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  });
  $$(".nav-links a").forEach(function (a) {
    a.addEventListener("click", function () { nav.classList.remove("menu-open"); toggle.setAttribute("aria-expanded", "false"); });
  });

  var SECTION_TO_LINK = { leaderboard: "#leaderboard", findings: "#findings", why: "#why", approach: "#why", different: "#why",
    coverage: "#tasks", tasks: "#tasks", sense: "#rubrics", workspace: "#rubrics", rubrics: "#rubrics", compare: "#compare", "built-with": "#compare" };
  if ("IntersectionObserver" in window) {
    var secObs = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var href = SECTION_TO_LINK[e.target.id];
        $$(".nav-links a").forEach(function (a) { a.classList.toggle("active", a.getAttribute("href") === href); });
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    $$("main > section[id]").forEach(function (s) { secObs.observe(s); });
  }

  /* ---------------- hero counters ---------------- */
  function countUp(el) {
    var to = parseFloat(el.getAttribute("data-to")), dec = parseInt(el.getAttribute("data-dec") || "0", 10);
    var sep = el.hasAttribute("data-sep");
    function show(v) { var s = v.toFixed(dec); el.textContent = sep ? s.replace(/\B(?=(\d{3})+(?!\d))/g, ",") : s; }
    if (reduceMotion) { show(to); return; }
    var start = null, dur = 1400;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min(1, (ts - start) / dur), e = 1 - Math.pow(1 - p, 3);
      show(to * e);
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* ---------------- reveal + bar animation ---------------- */
  var io = null;
  if ("IntersectionObserver" in window) {
    io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var el = e.target;
        if (el.classList.contains("reveal")) el.classList.add("in");
        if (el.hasAttribute("data-w")) el.style.width = el.getAttribute("data-w") + "%";
        if (el.classList.contains("count")) countUp(el);
        io.unobserve(el);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
  }
  function observe(root) {
    $$(".reveal, [data-w], .count", root || document).forEach(function (el) {
      if (io) io.observe(el);
      else {
        el.classList.add("in");
        if (el.hasAttribute("data-w")) el.style.width = el.getAttribute("data-w") + "%";
      }
    });
  }

  /* ---------------- taxonomy ---------------- */
  var taxTab = F.verticals[0] ? F.verticals[0].id : "pe";
  function renderTaxPanel() {
    var root = $("#taxonomy");
    if (!root) return;
    var active = F.verticals.filter(function (v) { return v.id === taxTab; })[0] || F.verticals[0];
    var rail = F.verticals.map(function (v) {
      var n = F.tasks.filter(function (t) { return t.v === v.id; }).length;
      var on = v.id === active.id;
      return '<button class="tax-nav" type="button" role="tab" data-tv="' + v.id + '" aria-selected="' + (on ? "true" : "false") + '" style="--vc:' + v.color + '">' +
        '<span class="tax-nav-name">' + esc(v.name) + '</span>' +
        '<span class="tax-nav-n">' + S.nTasks(n) + '</span></button>';
    }).join("");
    var tasks = F.tasks.filter(function (t) { return t.v === active.id; });
    var fams = uniq(tasks.map(function (t) { return t.family; }));
    var famsHTML = fams.map(function (f) {
      return '<div class="tax-fam"><p class="tax-fam-name">' + esc(f) + "</p>" +
        tasks.filter(function (t) { return t.family === f; }).map(function (t) {
          return '<a class="tax-task" href="#task/' + t.id + '"><span>' + esc(t.title) + '</span><span class="tax-arrow" aria-hidden="true">→</span></a>';
        }).join("") + "</div>";
    }).join("");
    root.innerHTML = '<div class="tax-explorer" style="--vc:' + active.color + '">' +
      '<div class="tax-rail" role="tablist" aria-orientation="vertical">' + rail + '</div>' +
      '<div class="tax-pane" role="tabpanel">' +
        '<div class="tax-pane-head">' +
          '<h3>' + esc(active.name) + '</h3>' +
          '<p class="tax-pane-blurb">' + esc(active.blurb) + '</p>' +
        '</div>' +
        '<div class="tax-fams">' + famsHTML + '</div>' +
      '</div></div>';
  }
  function renderTaxonomy() {
    renderTaxPanel();
    var taxRoot = $("#taxonomy");
    if (taxRoot && !taxRoot._bound) {
      taxRoot._bound = true;
      taxRoot.addEventListener("click", function (e) {
        var btn = e.target.closest("[data-tv]");
        if (!btn) return;
        taxTab = btn.getAttribute("data-tv");
        renderTaxPanel();
      });
    }

    var order = ["United States", "United Kingdom", "Europe", "Canada", "Bermuda", "Mainland China", "Hong Kong", "South Korea"];
    var counts = {};
    F.tasks.forEach(function (t) { t.markets.forEach(function (m) { counts[m] = (counts[m] || 0) + 1; }); });
    var sortedMarkets = order.filter(function (m) { return counts[m]; }).sort(function (a, b) { return counts[b] - counts[a]; });
    var maxM = Math.max.apply(null, sortedMarkets.map(function (m) { return counts[m]; })) || 1;
    $("#markets-list").innerHTML = sortedMarkets.map(function (m) {
      var pct = Math.max(4, Math.round((counts[m] / maxM) * 100));
      return '<li><span class="cov-name">' + esc(term("markets", m)) + '</span><span class="cov-bar" aria-hidden="true"><i style="width:' + pct + '%"></i></span><span class="cov-val">' + counts[m] + "</span></li>";
    }).join("");

    var wtEl = $("#worktypes-list");
    if (wtEl) {
      var wtCounts = {};
      F.tasks.forEach(function (t) { t.types.forEach(function (ty) { wtCounts[ty] = (wtCounts[ty] || 0) + 1; }); });
      var sortedTypes = F.workTypes.slice().sort(function (a, b) { return (wtCounts[b] || 0) - (wtCounts[a] || 0); });
      var maxW = Math.max.apply(null, sortedTypes.map(function (ty) { return wtCounts[ty] || 0; })) || 1;
      wtEl.innerHTML = sortedTypes.map(function (ty) {
        var v = wtCounts[ty] || 0;
        var pct = Math.max(4, Math.round((v / maxW) * 100));
        return '<li><span class="cov-name">' + esc(term("types", ty)) + '</span><span class="cov-bar" aria-hidden="true"><i style="width:' + pct + '%"></i></span><span class="cov-val">' + v + "</span></li>";
      }).join("");
    }
  }

  /* ---------------- task explorer ---------------- */
  var state = { v: "all", type: "all", q: "", sort: "default" };
  function deliverChips(t) {
    return uniq(t.deliver.map(function (d) { return d[0]; })).map(function (k) {
      return '<span class="dchip">' + esc(F.deliverableTypes[k] || k) + "</span>";
    }).join("");
  }
  function cardHTML(t) {
    var v = V[t.v];
    var meta = deliverChips(t) +
      (t.workspace && t.workspace.files ? '<span class="dchip files">' + S.filesChip(t.workspace.files) + "</span>" : "") +
      (t.rounds ? '<span class="dchip rounds">' + S.roundsChip(t.rounds) + "</span>" : "") +
      (t.rubric && t.rubric.items ? '<span class="dchip files">' + S.itemsChip(t.rubric.items) + "</span>" : "");
    return '<a class="tcard reveal" href="#task/' + t.id + '" style="--vc:' + v.color + '">' +
      '<div class="tcard-top"><span class="tcard-v">' + esc(v.short) + "</span></div>" +
      '<h3 class="tcard-title">' + esc(t.title) + "</h3>" +
      '<p class="tcard-fam">' + esc(t.family) + " · " + esc(marketsOf(t).join(S.listSep)) + "</p>" +
      '<p class="tcard-sum">' + esc(t.summary) + "</p>" +
      '<div class="tcard-meta">' + meta + "</div></a>";
  }
  function matchesQuery(t) {
    if (!state.q) return true;
    var hay = [t.title, t.family, t.summary, t.brief, V[t.v].name, V[t.v].short, t.types.join(" "), t.markets.join(" "),
      t.deliver.map(function (d) { return (F.deliverableTypes[d[0]] || d[0]) + " " + d[1]; }).join(" "),
      (t.hard || []).join(" "), (t.adds || []).join(" ")];
    if (Z) hay.push(t.en.title, t.en.family, typesOf(t).join(" "), marketsOf(t).join(" "), V[t.v].en.name, V[t.v].en.short);
    hay = hay.join(" ").toLowerCase();
    var words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
    for (var i = 0; i < words.length; i++) if (hay.indexOf(words[i]) < 0) return false;
    return true;
  }
  function matches(t) {
    if (state.v !== "all" && t.v !== state.v) return false;
    if (state.type !== "all" && t.types.indexOf(state.type) < 0) return false;
    return matchesQuery(t);
  }
  function sortTasks(list) {
    if (state.sort === "default") return list;
    return list.slice().sort(function (a, b) {
      if (state.sort === "files") {
        var fa = (a.workspace && a.workspace.files) || 0, fb = (b.workspace && b.workspace.files) || 0;
        return fb - fa;
      }
      if (state.sort === "items") {
        var ia = (a.rubric && a.rubric.items) || 0, ib = (b.rubric && b.rubric.items) || 0;
        return ib - ia;
      }
      return 0;
    });
  }
  function renderFilters() {
    var qPool = F.tasks.filter(matchesQuery);
    var vPool = qPool.filter(function (t) { return state.v === "all" || t.v === state.v; });
    var vtabs = [{ id: "all", label: S.allVerticals, n: qPool.length }].concat(F.verticals.map(function (v) {
      return { id: v.id, label: v.short, n: qPool.filter(function (t) { return t.v === v.id; }).length, color: v.color };
    }));
    $("#filter-vertical").innerHTML = vtabs.map(function (c) {
      var on = state.v === c.id;
      return '<button class="vtab" role="tab" aria-selected="' + (on ? "true" : "false") + '" data-v="' + c.id + '"' + (c.color ? ' style="--vc:' + c.color + '"' : "") + ">" +
        esc(c.label) + '<span class="vtab-n">' + c.n + "</span></button>";
    }).join("");
    $("#filter-type").innerHTML = ["all"].concat(F.workTypes).map(function (ty) {
      var n = ty === "all" ? vPool.length : vPool.filter(function (t) { return t.types.indexOf(ty) >= 0; }).length;
      var on = state.type === ty;
      var label = ty === "all" ? S.anyType : term("types", ty);
      return '<button class="wt-btn' + (on ? " active" : "") + (!on && n === 0 ? " is-zero" : "") + '" type="button" aria-pressed="' + (on ? "true" : "false") + '" data-type="' + ty + '" title="' + esc(label + " (" + n + ")") + '">' +
        esc(label) + "</button>";
    }).join("");
    var sortEl = $("#task-sort");
    if (sortEl && sortEl.value !== state.sort) sortEl.value = state.sort;
    var clearQ = $("#task-search-clear");
    if (clearQ) clearQ.hidden = !state.q;
  }
  function renderActiveStatus() {
    var tags = [];
    if (state.v !== "all" && V[state.v]) tags.push({ k: "v", label: V[state.v].short });
    if (state.type !== "all") tags.push({ k: "type", label: term("types", state.type) });
    if (state.q) tags.push({ k: "q", label: "“" + state.q + "”" });
    if (state.sort !== "default" && S.sortLabel[state.sort]) tags.push({ k: "sort", label: S.sortLabel[state.sort] });
    var tagsEl = $("#task-active-tags");
    if (tagsEl) {
      tagsEl.innerHTML = tags.map(function (t) {
        return '<button class="active-tag" type="button" data-clear="' + t.k + '">' + esc(t.label) + "<i>×</i></button>";
      }).join("");
    }
    var resetEl = $("#task-reset");
    if (resetEl) resetEl.hidden = tags.length === 0;
    var statusEl = $("#task-status");
    if (statusEl) statusEl.hidden = tags.length === 0;
  }
  function resetTaskFilters() {
    state.v = "all"; state.type = "all"; state.q = ""; state.sort = "default";
    var inp = $("#task-search"); if (inp) inp.value = "";
    renderFilters(); renderTasks();
  }
  function renderTasks() {
    var list = sortTasks(F.tasks.filter(matches));
    var grid = $("#task-grid");
    grid.innerHTML = list.length
      ? list.map(cardHTML).join("")
      : '<div class="empty"><p>' + S.noMatch + '</p><button class="empty-reset" type="button" data-reset-all="1">' + esc(S.resetAll) + "</button></div>";
    var scored = list.filter(function (t) { return V[t.v] && V[t.v].scored; }).length;
    $("#task-count").textContent = S.count(list.length, scored, list.length - scored);
    renderActiveStatus();
    observe(grid);
  }
  $("#filter-vertical").addEventListener("click", function (e) {
    var b = e.target.closest("[data-v]"); if (!b) return;
    state.v = b.getAttribute("data-v"); renderFilters(); renderTasks();
  });
  $("#filter-type").addEventListener("click", function (e) {
    var b = e.target.closest("[data-type]"); if (!b) return;
    var next = b.getAttribute("data-type");
    state.type = state.type === next && next !== "all" ? "all" : next;
    renderFilters(); renderTasks();
  });
  var qTimer;
  $("#task-search").addEventListener("input", function (e) {
    var val = e.target.value;
    var clearQ = $("#task-search-clear");
    if (clearQ) clearQ.hidden = !val.trim();
    clearTimeout(qTimer);
    qTimer = setTimeout(function () { state.q = val.trim(); renderFilters(); renderTasks(); }, 100);
  });
  var clearQBtn = $("#task-search-clear");
  if (clearQBtn) clearQBtn.addEventListener("click", function () {
    var inp = $("#task-search"); if (inp) { inp.value = ""; inp.focus(); }
    state.q = ""; renderFilters(); renderTasks();
  });
  var sortSel = $("#task-sort");
  if (sortSel) sortSel.addEventListener("change", function (e) {
    state.sort = e.target.value; renderTasks();
  });
  var activeTagsEl = $("#task-active-tags");
  if (activeTagsEl) activeTagsEl.addEventListener("click", function (e) {
    var b = e.target.closest("[data-clear]"); if (!b) return;
    var k = b.getAttribute("data-clear");
    if (k === "v") state.v = "all";
    else if (k === "type") state.type = "all";
    else if (k === "q") { state.q = ""; var inp = $("#task-search"); if (inp) inp.value = ""; }
    else if (k === "sort") state.sort = "default";
    renderFilters(); renderTasks();
  });
  var resetBtn = $("#task-reset");
  if (resetBtn) resetBtn.addEventListener("click", resetTaskFilters);
  $("#task-grid").addEventListener("click", function (e) {
    if (e.target.closest("[data-reset-all]")) resetTaskFilters();
  });

  /* ---------------- task dialog ---------------- */
  var dlg = $("#task-dialog"), dlgInner = $("#td-inner");
  function taskDialogHTML(t) {
    var v = V[t.v];
    var tags = typesOf(t).map(function (x) { return '<span class="td-tag type">' + esc(x) + "</span>"; }).join("") +
      marketsOf(t).map(function (x) { return '<span class="td-tag">' + esc(x) + "</span>"; }).join("") +
      (t.rounds ? '<span class="td-tag">' + S.decisionRounds(t.rounds) + "</span>" : "");
    var head = '<header class="td-head" style="--vc:' + v.color + '">' +
      '<button class="td-close" type="button" aria-label="' + esc(S.close) + '"><svg viewBox="0 0 24 24" fill="none"><path d="M6 6l12 12M18 6 6 18" stroke-linecap="round"/></svg></button>' +
      '<p class="td-v">' + esc(v.name) + " · " + esc(t.family) + "</p>" +
      '<h2 class="td-title" id="td-title">' + esc(t.title) + "</h2>" +
      '<div class="td-tags">' + tags + "</div>" +
      '<p class="td-summary">' + esc(t.summary) + "</p></header>";

    var briefBlock = '<div><p class="td-k">' + S.kShortBrief + '</p><blockquote class="td-brief">“' + esc(t.brief) + "”</blockquote></div>";
    var second = t.adds && t.adds.length
      ? '<div><p class="td-k">' + S.kAdds + '</p><ul class="td-list">' + t.adds.map(function (a) { return "<li>" + esc(a) + "</li>"; }).join("") + "</ul></div>"
      : '<div><p class="td-k">' + S.kHard + '</p><ul class="td-list hard">' + t.hard.map(function (a) { return "<li>" + esc(a) + "</li>"; }).join("") + "</ul></div>";
    var hardBlock = t.adds && t.adds.length
      ? '<div><p class="td-k">' + S.kHard + '</p><ul class="td-list hard">' + t.hard.map(function (a) { return "<li>" + esc(a) + "</li>"; }).join("") + "</ul></div>" : "";

    var ws = t.workspace || {};
    var rub = t.rubric;
    var facts = '<div class="td-facts">' +
      '<div class="td-fact"><p class="td-k">' + S.kWorkspace + '</p><div class="v">' + (ws.files ? ws.files + "<small>" + S.fileWord(ws.files) + "</small>" : S.dataRoom) + "</div><p>" + esc(ws.label) + "</p></div>" +
      '<div class="td-fact"><p class="td-k">' + S.kDeliver + '</p><div class="v">' + t.deliver.length + "<small>" + S.artifactWord(t.deliver.length) + '</small></div><div class="td-chips">' +
      t.deliver.map(function (d) { return '<span class="dchip" title="' + esc(d[1]) + '">' + esc(F.deliverableTypes[d[0]] || d[0]) + "</span>"; }).join("") + "</div><p>" + esc(t.deliver.map(function (d) { return d[1]; }).join(" · ")) + "</p></div>" +
      '<div class="td-fact"><p class="td-k">' + S.kRubric + '</p><div class="v">' + (rub ? (rub.items ? rub.items + "<small>" + S.itemsWord + "</small>" : rub.points + "<small>" + S.pointsWord + "</small>") : S.inCalib) + "</div><p>" +
      (rub ? (rub.items ? S.rubricPts(rub.points) : S.rubricBin) : S.rubricPending) + "</p></div></div>";


    var note = t.note ? '<p class="td-foot">' + esc(t.note) + "</p>" : "";
    var foot = '<p class="td-foot">' + S.dlgFoot + "</p>";
    return head + '<div class="td-body" style="--vc:' + v.color + '"><div class="td-cols">' + briefBlock + second + "</div>" + facts + hardBlock + note + foot + "</div>";
  }
  function openTask(id) {
    var t = T[id]; if (!t) return;
    dlgInner.innerHTML = taskDialogHTML(t);
    dlgInner.scrollTop = 0;
    if (!dlg.open) { if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", ""); }
    var c = $(".td-close", dlg); if (c) c.focus();
  }
  function clearHash() {
    if (/^#task\//.test(location.hash)) history.replaceState(null, "", location.pathname + location.search);
  }
  dlg.addEventListener("click", function (e) {
    if (e.target === dlg || e.target.closest(".td-close")) dlg.close();
  });
  dlg.addEventListener("close", clearHash);
  function route() {
    var m = location.hash.match(/^#task\/([\w-]+)/);
    if (m) openTask(m[1]);
    else if (dlg.open) dlg.close();
  }
  window.addEventListener("hashchange", route);

  /* ---------------- leaderboard ---------------- */
  var lb = { tab: "overall", brief: "short" };
  var BRIEF_IDX = { short: 0, long: 1, avg: 2 };
  var BRIEF_LABEL = S.brief;
  function tabsList() {
    var t = [{ id: "overall", label: S.overallTab }];
    DOMAINS.forEach(function (d) { t.push({ id: d, label: V[d].short, color: V[d].color }); });
    F.verticals.forEach(function (v) { if (!F.scores[v.id]) t.push({ id: v.id, label: v.short, color: v.color, soon: true }); });
    return t;
  }
  function renderTabs() {
    $("#lb-tabs").innerHTML = tabsList().map(function (t) {
      return '<button class="tab" role="tab" data-tab="' + t.id + '" aria-selected="' + (lb.tab === t.id) + '"' + (t.color ? ' style="--vc:' + t.color + '"' : "") + ">" +
        esc(t.label) + (t.soon ? ' <span class="soon">' + S.soon + "</span>" : "") + "</button>";
    }).join("");
  }
  var COLS = [["short", S.short], ["long", S.detailed], ["avg", S.average]];
  function lbTable(summary, domain) {
    var idx = BRIEF_IDX[lb.brief];
    var rows = F.models.map(function (m) { var s = summary[m.id] || [null, null, null]; return { m: m, s: s }; })
      .filter(function (r) { return r.s[idx] != null; })
      .sort(function (a, b) { return b.s[idx] - a.s[idx]; });
    var head = '<div class="lb-row lb-th" role="row"><span>#</span><span>' + S.model + '</span><span class="th-bar"><span class="sr-only">' + esc(BRIEF_LABEL[lb.brief]) + S.axisSr + "</span>" +
      '<span class="lb-axis" aria-hidden="true">' + [0, 25, 50, 75, 100].map(function (t) { return '<i style="left:' + t + '%">' + t + "</i>"; }).join("") + "</span></span>" +
      COLS.map(function (c) { return '<span class="th-num' + (c[0] === lb.brief ? " on" : "") + '">' + c[1] + "</span>"; }).join("") + "</div>";
    var body = rows.map(function (r, i) {
      var val = r.s[idx];
      var harness = domain ? (F.scores[domain].models[r.m.id] || {}).h : "";
      return '<div class="lb-row' + (i === 0 ? " top1" : "") + '" role="row" style="--mc:' + r.m.color + '">' +
        '<span class="lb-rank">' + (i + 1) + "</span>" +
        '<span class="lb-model"><span><span class="lb-name">' + esc(r.m.name) + '</span><span class="lb-lab">' + esc(r.m.lab) +
        (harness ? ' · <span class="lb-harness">' + esc(harness) + "</span>" : "") + (r.m.note ? ' · <span class="lb-note">' + esc(r.m.note) + "</span>" : "") + "</span></span></span>" +
        '<span class="lb-bar" aria-hidden="true"><span class="lb-scale"><span class="lb-fill" data-w="' + val.toFixed(2) + '"></span></span></span>' +
        COLS.map(function (c, k) { return '<span class="lb-num' + (c[0] === lb.brief ? " on" : "") + '">' + fmt(r.s[k]) + "</span>"; }).join("") + "</div>";
    }).join("");
    return '<div class="lb-table" role="table">' + head + body + "</div>" +
      '<p class="lb-caption">' + esc(S.ranked(BRIEF_LABEL[lb.brief])) + '<span class="lb-cap-bar">' + esc(S.capBar) + "</span></p>";
  }

  function heatOverall(order) {
    var idx = BRIEF_IDX[lb.brief];
    var head = "<tr><th>" + S.model + "</th>" + DOMAINS.map(function (d) { return "<th>" + esc(V[d].short) + "</th>"; }).join("") + "<th>" + S.allTasks + "</th></tr>";
    var ov = overallSummary();
    var body = order.map(function (mid) {
      return "<tr><th>" + esc(M[mid].name) + "</th>" + DOMAINS.map(function (d) {
        var v = (F.scores[d].summary[mid] || [])[idx], c = heat(v);
        return '<td><div class="heat-cell" style="background:' + c.bg + ";color:" + c.fg + '">' + fmt(v) + "</div></td>";
      }).join("") + (function () { var v = ov[mid][idx], c = heat(v); return '<td><div class="heat-cell" style="background:' + c.bg + ";color:" + c.fg + ';font-weight:700">' + fmt(v) + "</div></td>"; })() + "</tr>";
    }).join("");
    return '<table class="heat-overall"><thead>' + head + "</thead><tbody>" + body + "</tbody></table>";
  }
  function renderLeaderboard() {
    renderTabs();
    $$("#lb-brief button").forEach(function (b) { b.setAttribute("aria-checked", b.getAttribute("data-brief") === lb.brief ? "true" : "false"); });
    var panel = $("#lb-panel");
    if (!F.scores[lb.tab] && lb.tab !== "overall") {
      var v = V[lb.tab];
      var tasks = F.tasks.filter(function (t) { return t.v === lb.tab; });
      panel.innerHTML = '<div class="lb-soon" style="--vc:' + v.color + '"><div><p class="eyebrow">' + S.scoringInProgress + "</p><h3>" + esc(v.name) + "</h3><p>" +
        esc(S.soonText(tasks.length)) + "</p>" +
        '<div class="ph-bars" aria-hidden="true"><i style="width:82%"></i><i style="width:74%"></i><i style="width:69%"></i><i style="width:58%"></i><i style="width:46%"></i></div></div>' +
        "<ul>" + tasks.map(function (t) { return '<li><a href="#task/' + t.id + '" style="text-decoration:none">' + esc(t.title) + "</a><span>" + S.inEval + "</span></li>"; }).join("") + "</ul></div>";
      return;
    }
    var summary = summaryFor(lb.tab), idx = BRIEF_IDX[lb.brief];
    var order = F.models.map(function (m) { return m.id; }).filter(function (mid) { return summary[mid] && summary[mid][idx] != null; })
      .sort(function (a, b) { return summary[b][idx] - summary[a][idx]; });
    var isOverall = lb.tab === "overall";
    var nTasks = DOMAINS.reduce(function (a, d) { return a + F.scores[d].tasks.length; }, 0);
    var title = isOverall ? esc(S.overallTitle(DOMAINS.length)) : esc(F.scores[lb.tab].label);
    var meta = isOverall ? S.overallMeta(nTasks, esc(F.meta.updated))
      : S.domainMeta(F.scores[lb.tab].tasks.length, esc(F.scores[lb.tab].runs), esc(F.scores[lb.tab].judges));
    var notes = isOverall ? S.overallNotes(nTasks, DOMAINS.map(function (d) { return S.wCount(V[d].short, F.scores[d].tasks.length); }), gapVerticals().map(function (d) { return V[d].short; }))
      : F.scores[lb.tab].notes.concat([S.scoreNote]);
    var heatBlock = isOverall
      ? '<div class="heat-wrap"><div class="heat-title"><h3>' + S.byVertical + ' <span style="font-family:var(--mono);font-size:12px;color:var(--muted);letter-spacing:.04em">· ' + esc(S.lower(BRIEF_LABEL[lb.brief])) + "</span></h3>" + '<span class="heat-scale">0<i></i>100</span></div><div class="heat">' + heatOverall(order) + "</div></div>"
      : "";
    panel.innerHTML = '<div class="lb-head"><div><p class="lb-title">' + title + '</p></div><p class="lb-meta">' + meta + "</p></div>" +
      lbTable(summary, isOverall ? null : lb.tab) +
      heatBlock +
      '<div class="lb-notes-box"><p class="lb-notes-k">' + esc(S.lbNotesTitle) + '</p><ol class="lb-notes' + (notes.length === 3 ? " cols-3" : "") + '">' +
        notes.map(function (n, i) { return '<li><span class="lb-note-n">' + (i < 9 ? "0" : "") + (i + 1) + "</span><span>" + esc(n) + "</span></li>"; }).join("") +
      "</ol></div>";
    observe(panel);
  }
  $("#lb-tabs").addEventListener("click", function (e) {
    var b = e.target.closest("[data-tab]"); if (!b) return;
    lb.tab = b.getAttribute("data-tab"); renderLeaderboard();
  });
  $("#lb-brief").addEventListener("click", function (e) {
    var b = e.target.closest("[data-brief]"); if (!b) return;
    lb.brief = b.getAttribute("data-brief"); renderLeaderboard();
  });

  /* ---------------- financial-sense dumbbell ---------------- */
  var senseTab = "overall";
  function renderSensePills() {
    var tabs = [{ id: "overall", label: S.overall }].concat(DOMAINS.map(function (d) { return { id: d, label: V[d].short }; }));
    $("#sense-pills").innerHTML = tabs.map(function (t) {
      return '<button class="pill" role="tab" data-s="' + t.id + '" aria-selected="' + (senseTab === t.id) + '">' + esc(t.label) + "</button>";
    }).join("");
  }
  function renderSense() {
    renderSensePills();
    var sm = summaryFor(senseTab);
    var rows = F.models.map(function (m) { return { m: m, s: (sm[m.id] || [])[0], l: (sm[m.id] || [])[1] }; })
      .filter(function (r) { return r.s != null && r.l != null; })
      .sort(function (a, b) { return b.s - a.s; });
    var W = 1000, L = 250, R = 955, top = 34, rh = 46, H = top + rows.length * rh + 10;
    var lo = 0, hi = 90;
    function x(v) { return L + (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * (R - L); }
    var svg = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(S.senseAria) + '">';
    svg += '<g class="db-axis">';
    for (var t = lo; t <= hi; t += 10) {
      svg += '<line x1="' + x(t) + '" x2="' + x(t) + '" y1="' + (top - 10) + '" y2="' + (H - 6) + '" stroke-dasharray="' + (t % 20 === 0 ? "0" : "2 4") + '"/>';
      svg += '<text x="' + x(t) + '" y="' + (top - 16) + '" text-anchor="middle">' + t + "</text>";
    }
    svg += "</g>";
    rows.forEach(function (r, i) {
      var y = top + i * rh + rh / 2, xs = x(r.s), xl = x(r.l), c = r.m.color;
      svg += "<g><title>" + S.senseTip(esc(r.m.name), fmt(r.s), fmt(r.l)) + "</title>";
      svg += '<text class="db-name" x="0" y="' + (y - 2) + '">' + esc(r.m.name) + "</text>";
      svg += '<text class="db-lab" x="0" y="' + (y + 14) + '">' + esc(r.m.lab) + "</text>";
      svg += '<line class="db-line" x1="' + xs + '" x2="' + xl + '" y1="' + y + '" y2="' + y + '" stroke="' + c + '" stroke-opacity=".45"/>';
      svg += '<circle cx="' + xs + '" cy="' + y + '" r="7" fill="#FFFDF8" stroke="' + c + '" stroke-width="2.4"/>';
      svg += '<circle cx="' + xl + '" cy="' + y + '" r="7" fill="' + c + '"/>';
      svg += '<text class="db-val" x="' + (xs - 13) + '" y="' + (y + 4) + '" text-anchor="end">' + fmt(r.s) + "</text>";
      svg += '<text class="db-gap" x="' + (xl + 14) + '" y="' + (y + 4) + '">+' + fmt(r.l - r.s) + "</text></g>";
    });
    svg += "</svg>";
    $("#sense-chart").innerHTML = svg;
  }
  $("#sense-pills").addEventListener("click", function (e) {
    var b = e.target.closest("[data-s]"); if (!b) return;
    senseTab = b.getAttribute("data-s"); renderSense();
  });

  /* ---------------- findings (computed from the data) ---------------- */
  function renderFindings() {
    var best = DOMAINS.map(function (d) {
      var sm = F.scores[d].summary, top = null;
      Object.keys(sm).forEach(function (mid) { if (!top || sm[mid][0] > sm[top][0]) top = mid; });
      return { d: d, mid: top, v: sm[top][0] };
    });
    var bestAll = best.reduce(function (a, b) { return b.v > a.v ? b : a; });
    var gaps = DOMAINS.map(function (d) {
      var sm = F.scores[d].summary;
      return { d: d, v: mean(Object.keys(sm).map(function (k) { return sm[k][1] - sm[k][0]; })) };
    });
    /* headline gain from the Overall board (every task counts equally), so it matches the Overall leaderboard */
    var ov = overallSummary();
    var gapAll = mean(Object.keys(ov).map(function (k) { return ov[k][0] != null && ov[k][1] != null ? ov[k][1] - ov[k][0] : null; }));
    var spreads = DOMAINS.map(function (d) {
      var a = vals(F.scores[d].summary).map(function (s) { return s[0]; });
      return { d: d, v: Math.max.apply(null, a) - Math.min.apply(null, a) };
    });
    var widest = spreads.reduce(function (a, b) { return b.v > a.v ? b : a; });
    var vMeans = DOMAINS.map(function (d) {
      var a = vals(F.scores[d].summary);
      return { d: d, s: mean(a.map(function (x) { return x[0]; })), l: mean(a.map(function (x) { return x[1]; })) };
    });
    var hardestV = vMeans.reduce(function (a, b) { return b.s < a.s ? b : a; });
    var gmax = Math.max.apply(null, gaps.map(function (g) { return g.v; }));

    var cards = [];
    cards.push('<article class="fcard dark reveal"><p class="fcard-num">' + fmt(bestAll.v) + '<small>/ 100</small></p><p class="fcard-k">' + S.f1k + '</p><p class="fcard-text">' +
      S.f1text(Math.round(100 - bestAll.v)) + '</p><ul class="fcard-list">' +
      best.map(function (b) { return '<li' + (b.d === bestAll.d ? ' class="is-hi"' : '') + '><span>' + esc(V[b.d].short) + '</span><b>' + fmt(b.v) + '</b></li>'; }).join("") + "</ul></article>");
    cards.push('<article class="fcard reveal"><p class="fcard-num">+' + fmt(gapAll) + '<small>' + S.pointsUnit + '</small></p><p class="fcard-k">' + S.f2k + '</p><p class="fcard-text">' + S.f2text + '</p><div class="fcard-bars">' +
      gaps.map(function (g) { return '<div class="fb"><span>' + esc(V[g.d].short) + '</span><span class="fb-track"><span class="fb-fill" data-w="' + (g.v / gmax * 100).toFixed(1) + '"></span></span><span class="fb-val">+' + fmt(g.v) + "</span></div>"; }).join("") + "</div></article>");
    cards.push('<article class="fcard reveal"><p class="fcard-num">' + fmt(widest.v) + '<small>' + S.pointsUnit + '</small></p><p class="fcard-k">' + S.f3k + " · " + esc(V[widest.d].short) + '</p><p class="fcard-text">' +
      S.f3text + '</p><ul class="fcard-list">' +
      spreads.map(function (s) { return '<li' + (s.d === widest.d ? ' class="is-hi"' : '') + '><span>' + esc(V[s.d].short) + '</span><b>' + fmt(s.v) + '</b></li>'; }).join("") + "</ul></article>");
    cards.push('<article class="fcard wide reveal"><p class="fcard-num">' + fmt(hardestV.s) + '<small>/ 100</small></p><p class="fcard-k">' + S.f4k(esc(V[hardestV.d].short)) + '</p><p class="fcard-text">' +
      S.f4text(vMeans.filter(function (x) { return x.d !== hardestV.d; }).map(function (x) { return esc(V[x.d].short) + " " + fmt(x.s); }).join(" · ")) + '</p><div class="fcard-pair">' +
      '<div class="fcard-stat"><span>' + S.f4ShortLab + '</span><b>' + fmt(hardestV.s) + '</b><span class="fcard-bar" aria-hidden="true"><i style="width:' + fmt(hardestV.s, 1) + '%"></i></span></div>' +
      '<div class="fcard-stat is-hi"><span>' + S.f4LongLab + '</span><b>' + fmt(hardestV.l) + '</b><span class="fcard-bar" aria-hidden="true"><i style="width:' + fmt(hardestV.l, 1) + '%"></i></span></div></div></article>');
    cards.push('<article class="fcard wide reveal"><p class="fcard-num">' + uniq(best.map(function (b) { return b.mid; })).length + '<small>' + S.f5num + '</small></p><p class="fcard-k">' + S.f5k + '</p><p class="fcard-text">' +
      S.f5lead + '</p><ul class="fcard-leaders">' +
      best.map(function (b) { return '<li><span class="fl-v">' + esc(V[b.d].short) + '</span><span class="fl-m">' + esc(M[b.mid].name) + '</span><span class="fl-s">' + fmt(b.v) + '</span></li>'; }).join("") + "</ul></article>");
    $("#findings-cards").innerHTML = cards.join("");
    observe($("#findings-cards"));
  }

  /* ---------------- comparison matrix ---------------- */
  function renderMatrix() {
    var C = F.comparison;
    var sym = { y: '<span class="mx mx-y" title="' + S.mxY + '"></span>', p: '<span class="mx mx-p" title="' + S.mxP + '"></span>', n: '<span class="mx mx-n" title="' + S.mxN + '"></span>', u: '<span class="mx mx-u" title="' + S.mxU + '">?</span>' };
    var head = "<tr><th>" + S.benchmark + "</th>" + C.columns.map(function (c) { return "<th>" + esc(c) + "</th>"; }).join("") + "</tr>";
    var body = C.rows.map(function (r) {
      var fle = r[0] === F.meta.name;
      return '<tr class="' + (fle ? "fle" : "") + '"><td>' + esc(r[0]) + "</td>" + r[1].map(function (v) { return "<td>" + sym[v] + "</td>"; }).join("") + "</tr>";
    }).join("");
    $("#matrix").innerHTML = "<table><thead>" + head + "</thead><tbody>" + body + "</tbody></table>";
  }

  /* ---------------- expert panel tabs & centered peeking carousel (by vertical) ---------------- */
  var voiceTab = "hf";
  var voiceIdx = {};
  function initVoiceSliders() {
    $$("#voice-panels [data-vpanel]").forEach(function (panel) {
      var key = panel.getAttribute("data-vpanel");
      var origWrap = $(".voices", panel);
      if (!origWrap || origWrap.dataset.sliderInit) return;
      origWrap.dataset.sliderInit = "1";
      var cards = $$(".voice", origWrap);
      var total = cards.length;
      if (!total) return;
      voiceIdx[key] = 0;

      /* Restructure each card cleanly: top header (tag + 01/03), quote body, bottom author footer */
      cards.forEach(function (card, i) {
        var cap = $("figcaption", card);
        var nameEl = $(".voice-name", cap);
        var roleEl = $(".voice-role", cap);
        var tagEl = $(".voice-tag", cap);
        var num = (i < 9 ? "0" : "") + (i + 1);
        var tot = (total < 9 ? "0" : "") + total;

        var head = document.createElement("div");
        head.className = "voice-meta-top";
        if (tagEl) head.appendChild(tagEl);
        var idxSpan = document.createElement("span");
        idxSpan.className = "voice-idx";
        idxSpan.textContent = num + " / " + tot;
        head.appendChild(idxSpan);
        card.insertBefore(head, card.firstChild);

        if (cap) {
          var author = document.createElement("div");
          author.className = "voice-author";
          if (nameEl) author.appendChild(nameEl);
          if (roleEl) author.appendChild(roleEl);
          cap.innerHTML = "";
          cap.appendChild(author);
        }
      });

      /* Wrap into a centered stage with 2 head + 2 tail clones so prev & next always peek cleanly */
      var stage = document.createElement("div");
      stage.className = "voices-stage";
      var track = document.createElement("div");
      track.className = "voices-track";
      var PAD = 2;
      function makeClone(idx) {
        var c = cards[((idx % total) + total) % total].cloneNode(true);
        c.setAttribute("aria-hidden", "true");
        c.dataset.vclone = "1";
        return c;
      }
      track.appendChild(makeClone(total - 2));
      track.appendChild(makeClone(total - 1));
      cards.forEach(function (c) { track.appendChild(c); });
      track.appendChild(makeClone(0));
      track.appendChild(makeClone(1));
      stage.appendChild(track);
      origWrap.parentNode.replaceChild(stage, origWrap);

      var allItems = $$(".voice", track);
      var pos = PAD;
      var settleT = 0;

      var navBar = document.createElement("div");
      navBar.className = "voice-nav";
      var fine = $(".fineprint", panel);
      if (fine) navBar.appendChild(fine);
      var arrows = document.createElement("div");
      arrows.className = "voice-arrows";
      arrows.innerHTML =
        '<button class="voice-arrow" type="button" data-vstep="-1" aria-label="' + esc(S.voicePrev) + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>' +
        '<button class="voice-arrow" type="button" data-vstep="1" aria-label="' + esc(S.voiceNext) + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>';
      navBar.appendChild(arrows);
      stage.insertAdjacentElement("afterend", navBar);

      function markActive(p) {
        allItems.forEach(function (el, i) { el.classList.toggle("is-active", i === p); });
      }
      function offsetFor(p) {
        var sw = stage.clientWidth;
        var card = allItems[p];
        if (!sw || !card) return 0;
        var gap = parseFloat(getComputedStyle(track).gap) || 24;
        var cw = card.offsetWidth;
        return (sw - cw) / 2 - p * (cw + gap);
      }
      function applyTransform(p, instant) {
        track.style.transition = instant || reduceMotion ? "none" : "transform .44s cubic-bezier(.22, .8, .25, 1)";
        track.style.transform = "translate3d(" + offsetFor(p).toFixed(1) + "px, 0, 0)";
        markActive(p);
      }
      function normalizePos() {
        var canonical = ((pos - PAD) % total + total) % total + PAD;
        if (canonical !== pos) {
          pos = canonical;
          /* Snap silently to canonical real slide without re-triggering scale/opacity transitions */
          track.classList.add("is-snapping");
          applyTransform(pos, true);
          track.offsetHeight;
          track.classList.remove("is-snapping");
        }
      }
      function stepBy(delta) {
        clearTimeout(settleT);
        normalizePos();
        pos += delta;
        voiceIdx[key] = ((pos - PAD) % total + total) % total;
        applyTransform(pos, false);
        settleT = setTimeout(normalizePos, reduceMotion ? 0 : 460);
      }
      function goTo(idx, instant) {
        clearTimeout(settleT);
        var next = ((idx % total) + total) % total;
        voiceIdx[key] = next;
        pos = PAD + next;
        applyTransform(pos, !!instant);
      }

      navBar.addEventListener("click", function (e) {
        var stepBtn = e.target.closest("[data-vstep]");
        if (stepBtn) stepBy(parseInt(stepBtn.getAttribute("data-vstep"), 10));
      });
      stage.addEventListener("click", function (e) {
        var clicked = e.target.closest(".voice");
        if (!clicked) return;
        var idx = allItems.indexOf(clicked);
        if (idx >= 0 && idx !== pos) stepBy(idx - pos);
      });
      var touchX = null;
      stage.addEventListener("touchstart", function (e) {
        if (e.touches && e.touches.length === 1) touchX = e.touches[0].clientX;
      }, { passive: true });
      stage.addEventListener("touchend", function (e) {
        if (touchX == null || !e.changedTouches || !e.changedTouches.length) return;
        var dx = e.changedTouches[0].clientX - touchX;
        touchX = null;
        if (Math.abs(dx) > 42) stepBy(dx < 0 ? 1 : -1);
      }, { passive: true });

      panel._goTo = goTo;
      panel._recenter = function () { applyTransform(pos, true); };
    });
    if (!window._voiceResizeBound) {
      window._voiceResizeBound = true;
      window.addEventListener("resize", function () {
        var cur = $("#voice-panels [data-vpanel='" + voiceTab + "']");
        if (cur && cur._recenter) cur._recenter();
      });
    }
  }
  function renderVoices() {
    initVoiceSliders();
    var tabs = $$("#voice-tabs [data-vtab]");
    if (!tabs.length) return;
    tabs.forEach(function (b) { b.setAttribute("aria-selected", b.getAttribute("data-vtab") === voiceTab ? "true" : "false"); });
    $$("#voice-panels [data-vpanel]").forEach(function (p) {
      var on = p.getAttribute("data-vpanel") === voiceTab;
      p.hidden = !on;
      if (on && p._goTo) requestAnimationFrame(function () { p._goTo(voiceIdx[voiceTab] || 0, true); });
    });
  }
  var vtabsEl = $("#voice-tabs");
  if (vtabsEl) vtabsEl.addEventListener("click", function (e) {
    var b = e.target.closest("[data-vtab]"); if (!b) return;
    voiceTab = b.getAttribute("data-vtab");
    renderVoices();
  });

  /* ---------------- 12 Built with: institution logo showcase & dual-row carousel ---------------- */
  var INST_COLORS = { pe: "#1F8A65", ib: "#2E6DA8", cdd: "#7B6691", ins: "#C75D54" };
  var INSTITUTIONS = [
    { id: "blackstone", name: "Blackstone", zh: "黑石", cat: "pe",
      svg: '<svg viewBox="0 0 184 34" aria-hidden="true"><rect x="1" y="7" width="4" height="20" rx="1" fill="#1A1D24"/><text x="12" y="25" font-family="Georgia, Times, serif" font-size="22.5" font-weight="700" letter-spacing="-0.4" fill="#1A1D24">Blackstone</text></svg>' },
    { id: "goldman", name: "Goldman Sachs", zh: "高盛", cat: "ib",
      svg: '<svg viewBox="0 0 202 34" aria-hidden="true"><rect x="1" y="2" width="34" height="30" rx="2.5" fill="#2E6DA8"/><text x="31.5" y="15" text-anchor="end" font-family="Georgia, Times, serif" font-size="6.1" font-weight="600" fill="#FFFFFF">Goldman</text><text x="31.5" y="24.5" text-anchor="end" font-family="Georgia, Times, serif" font-size="6.1" font-weight="600" fill="#FFFFFF">Sachs</text><text x="44" y="23.5" font-family="Georgia, Times, serif" font-size="18.5" font-weight="600" letter-spacing="-0.2" fill="#1A1D24">Goldman Sachs</text></svg>' },
    { id: "mckinsey", name: "McKinsey & Company", zh: "麦肯锡", cat: "cdd",
      svg: '<svg viewBox="0 0 124 36" aria-hidden="true"><text x="2" y="15" font-family="Georgia, Times, serif" font-size="16" font-weight="500" letter-spacing="-0.1" fill="#1A1D24">McKinsey</text><text x="18" y="31" font-family="Georgia, Times, serif" font-size="16" font-weight="500" letter-spacing="-0.1" fill="#1A1D24">&amp; Company</text></svg>' },
    { id: "equitable", name: "Equitable", zh: "Equitable", cat: "ins",
      svg: '<svg viewBox="0 0 176 34" aria-hidden="true"><circle cx="15" cy="17" r="11" fill="none" stroke="#2E6DA8" stroke-width="2"/><path d="M8 20.5a8.5 8.5 0 0 1 14 0" fill="none" stroke="#2E6DA8" stroke-width="1.9"/><line x1="6.5" y1="20.5" x2="23.5" y2="20.5" stroke="#1A1D24" stroke-width="1.5"/><text x="35" y="22.5" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="16.5" font-weight="600" letter-spacing="2.2" fill="#1A1D24">EQUITABLE</text></svg>' },
    { id: "tpg", name: "TPG", zh: "TPG", cat: "pe",
      svg: '<svg viewBox="0 0 104 34" aria-hidden="true"><rect x="1" y="6.5" width="21" height="21" rx="4.5" fill="#1A1D24"/><path d="M6.5 13h10M11.5 13v9.5" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/><text x="31" y="24" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="21" font-weight="700" letter-spacing="2" fill="#1A1D24">TPG</text></svg>' },
    { id: "morganstanley", name: "Morgan Stanley", zh: "摩根士丹利", cat: "ib",
      svg: '<svg viewBox="0 0 184 34" aria-hidden="true"><text x="2" y="24" font-family="Georgia, Times, serif" font-size="21" font-weight="700" letter-spacing="-0.4" fill="#1A1D24">Morgan Stanley</text></svg>' },
    { id: "bcg", name: "BCG", zh: "BCG", cat: "cdd",
      svg: '<svg viewBox="0 0 88 34" aria-hidden="true"><text x="2" y="25" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="23.5" font-weight="800" letter-spacing="1.2" fill="#1F8A65">BCG</text></svg>' },
    { id: "baincapital", name: "Bain Capital", zh: "贝恩资本", cat: "pe",
      svg: '<svg viewBox="0 0 176 34" aria-hidden="true"><path d="M13 5 24 17 13 29 2 17Z" fill="none" stroke="#2E6DA8" stroke-width="2.1"/><circle cx="13" cy="17" r="3" fill="#2E6DA8"/><text x="33" y="24" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="20.5" font-weight="700" letter-spacing="-0.3" fill="#1A1D24">Bain</text><text x="79" y="24" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="20.5" font-weight="400" letter-spacing="-0.2" fill="#4D5260">Capital</text></svg>' },
    { id: "jpmorgan", name: "J.P. Morgan", zh: "摩根大通", cat: "ib",
      svg: '<svg viewBox="0 0 164 34" aria-hidden="true"><text x="2" y="24.5" font-family="Georgia, Times, serif" font-size="22.5" font-weight="600" letter-spacing="-0.3" fill="#1A1D24">J.P.</text><text x="41" y="24.5" font-family="Georgia, Times, serif" font-size="22.5" font-weight="500" letter-spacing="-0.3" fill="#1A1D24">Morgan</text></svg>' },
    { id: "bainco", name: "Bain & Company", zh: "贝恩", cat: "cdd",
      svg: '<svg viewBox="0 0 196 34" aria-hidden="true"><circle cx="13" cy="17" r="10.5" fill="none" stroke="#C94A4A" stroke-width="2.2"/><path d="M13 10.5v13M9.5 14l3.5-3.5 3.5 3.5" fill="none" stroke="#C94A4A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><text x="32" y="22.5" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="15.5" font-weight="700" letter-spacing="1.1" fill="#1A1D24">BAIN &amp; COMPANY</text></svg>' },
    { id: "intact", name: "Intact Insurance", zh: "Intact Insurance", cat: "ins",
      svg: '<svg viewBox="0 0 186 34" aria-hidden="true"><rect x="2" y="6" width="9" height="9" rx="1.8" fill="#1F8A65"/><rect x="13" y="6" width="9" height="9" rx="1.8" fill="#5BB090"/><rect x="2" y="17" width="9" height="9" rx="1.8" fill="#5BB090"/><rect x="13" y="17" width="9" height="9" rx="1.8" fill="#1A1D24"/><text x="31" y="22" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="20" font-weight="700" letter-spacing="-0.4" fill="#1A1D24">intact</text><text x="90" y="22" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="11.5" font-weight="500" letter-spacing="1.3" fill="#717787">INSURANCE</text></svg>' },
    { id: "warburg", name: "Warburg Pincus", zh: "华平", cat: "pe",
      svg: '<svg viewBox="0 0 188 34" aria-hidden="true"><line x1="2" y1="6" x2="2" y2="28" stroke="#4F5A8E" stroke-width="2.4"/><line x1="7" y1="6" x2="7" y2="28" stroke="#9BA5CC" stroke-width="1.4"/><text x="16" y="23.5" font-family="Georgia, Times, serif" font-size="19.5" font-weight="600" letter-spacing="-0.2" fill="#1A1D24">Warburg Pincus</text></svg>' },
    { id: "citi", name: "Citi", zh: "花旗", cat: "ib",
      svg: '<svg viewBox="0 0 76 34" aria-hidden="true"><path d="M27 12.5C32.5 6.5 44.5 6.5 50 12.5" fill="none" stroke="#C94A4A" stroke-width="2.8" stroke-linecap="round"/><text x="8" y="26.5" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="23.5" font-weight="600" letter-spacing="0.4" fill="#2E6DA8">citi</text></svg>' },
    { id: "rga", name: "RGA", zh: "RGA", cat: "ins",
      svg: '<svg viewBox="0 0 104 34" aria-hidden="true"><path d="M4 24.5 13 8.5l9 16H4Z" fill="none" stroke="#4F5A8E" stroke-width="2" stroke-linejoin="round"/><path d="M10 21 13 15.2 16 21h-6Z" fill="#4F5A8E"/><text x="30" y="24" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="21" font-weight="700" letter-spacing="2" fill="#1A1D24">RGA</text></svg>' }
  ];

  var instState = { cat: "all", paused: false, hover: false, raf: 0, offsets: [0, 0], targets: [0, 0], lastTs: 0 };
  function instCardHTML(item) {
    var title = LANG === "zh" && item.zh !== item.name ? item.name + "（" + item.zh + "）" : item.name;
    return '<article class="inst-card" title="' + esc(title) + '">' +
      '<div class="inst-logo" role="img" aria-label="' + esc(title) + '">' + item.svg + "</div></article>";
  }
  function renderInstitutions() {
    var root = $("#inst-showcase");
    if (!root) return;
    if (instState.raf) { cancelAnimationFrame(instState.raf); instState.raf = 0; }
    var cats = [
      { id: "all", label: S.instAll, n: INSTITUTIONS.length },
      { id: "pe",  label: S.instCatShort.pe,  n: INSTITUTIONS.filter(function (x) { return x.cat === "pe"; }).length },
      { id: "ib",  label: S.instCatShort.ib,  n: INSTITUTIONS.filter(function (x) { return x.cat === "ib"; }).length },
      { id: "cdd", label: S.instCatShort.cdd, n: INSTITUTIONS.filter(function (x) { return x.cat === "cdd"; }).length },
      { id: "ins", label: S.instCatShort.ins, n: INSTITUTIONS.filter(function (x) { return x.cat === "ins"; }).length }
    ];
    var isCarousel = instState.cat === "all";
    var row1 = INSTITUTIONS.slice(0, 7);
    var row2 = INSTITUTIONS.slice(7, 14);
    var filtered = isCarousel ? INSTITUTIONS : INSTITUTIONS.filter(function (x) { return x.cat === instState.cat; });

    var pauseIcon = instState.paused
      ? '<svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="7 5 19 12 7 19 7 5" fill="currentColor" stroke="none"/></svg>'
      : '<svg viewBox="0 0 24 24" aria-hidden="true"><line x1="9" y1="6" x2="9" y2="18"/><line x1="15" y1="6" x2="15" y2="18"/></svg>';

    root.innerHTML =
      '<div class="inst-bar">' +
        '<div class="inst-cats" role="tablist">' +
          cats.map(function (c) {
            return '<button class="inst-cat" type="button" role="tab" data-icat="' + c.id + '" aria-selected="' + (instState.cat === c.id ? "true" : "false") + '">' +
              esc(c.label) + '<span class="inst-cat-n">' + c.n + "</span></button>";
          }).join("") +
        "</div>" +
        '<div class="inst-ctrl"' + (isCarousel ? "" : " hidden") + ">" +
          '<button class="inst-btn" type="button" data-inst-step="-1" aria-label="' + esc(S.instPrev) + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>' +
          '<button class="inst-btn" type="button" data-inst-toggle="1" aria-pressed="' + (instState.paused ? "true" : "false") + '" aria-label="' + esc(instState.paused ? S.instPlay : S.instPause) + '">' + pauseIcon + "</button>" +
          '<button class="inst-btn" type="button" data-inst-step="1" aria-label="' + esc(S.instNext) + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>' +
        "</div>" +
      "</div>" +
      (isCarousel
        ? '<div class="inst-marquee" id="inst-marquee">' +
            '<div class="inst-row"><div class="inst-track" data-row="0">' + row1.map(instCardHTML).join("") + row1.map(instCardHTML).join("") + "</div></div>" +
            '<div class="inst-row"><div class="inst-track" data-row="1">' + row2.map(instCardHTML).join("") + row2.map(instCardHTML).join("") + "</div></div>" +
          "</div>"
        : '<div class="inst-grid">' + filtered.map(instCardHTML).join("") + "</div>");

    if (isCarousel) startInstCarousel();
  }
  function startInstCarousel() {
    var tracks = $$("#inst-marquee .inst-track");
    if (tracks.length < 2) return;
    var speeds = [28, -24]; /* px per second: row 0 left, row 1 right */
    instState.lastTs = 0;
    /* initialise row 1 halfway so right-scroll starts filled */
    requestAnimationFrame(function () {
      var w1 = tracks[1].scrollWidth / 2;
      if (w1 > 0 && instState.offsets[1] === 0 && instState.targets[1] === 0) {
        instState.offsets[1] = w1 * 0.5;
        instState.targets[1] = w1 * 0.5;
      }
    });
    function tick(ts) {
      if (!instState.lastTs) instState.lastTs = ts;
      var dt = Math.min(0.05, (ts - instState.lastTs) / 1000);
      instState.lastTs = ts;
      var moving = !reduceMotion && !instState.paused && !instState.hover;
      for (var i = 0; i < 2; i++) {
        var half = tracks[i].scrollWidth / 2;
        if (!half) continue;
        if (moving) instState.targets[i] += speeds[i] * dt;
        var diff = instState.targets[i] - instState.offsets[i];
        instState.offsets[i] += Math.abs(diff) < 0.15 ? diff : diff * 0.14;
        var wrapped = ((instState.offsets[i] % half) + half) % half;
        tracks[i].style.transform = "translate3d(" + (-wrapped).toFixed(2) + "px, 0, 0)";
      }
      instState.raf = requestAnimationFrame(tick);
    }
    instState.raf = requestAnimationFrame(tick);
  }
  var instRoot = $("#inst-showcase");
  if (instRoot) {
    instRoot.addEventListener("click", function (e) {
      var catBtn = e.target.closest("[data-icat]");
      if (catBtn) {
        instState.cat = catBtn.getAttribute("data-icat");
        renderInstitutions();
        return;
      }
      var togBtn = e.target.closest("[data-inst-toggle]");
      if (togBtn) {
        instState.paused = !instState.paused;
        togBtn.setAttribute("aria-pressed", instState.paused ? "true" : "false");
        togBtn.setAttribute("aria-label", instState.paused ? S.instPlay : S.instPause);
        togBtn.innerHTML = instState.paused
          ? '<svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="7 5 19 12 7 19 7 5" fill="currentColor" stroke="none"/></svg>'
          : '<svg viewBox="0 0 24 24" aria-hidden="true"><line x1="9" y1="6" x2="9" y2="18"/><line x1="15" y1="6" x2="15" y2="18"/></svg>';
        return;
      }
      var stepBtn = e.target.closest("[data-inst-step]");
      if (stepBtn) {
        var dir = parseInt(stepBtn.getAttribute("data-inst-step"), 10);
        instState.targets[0] += dir * 320;
        instState.targets[1] -= dir * 320;
      }
    });
    instRoot.addEventListener("mouseenter", function () { instState.hover = true; });
    instRoot.addEventListener("mouseleave", function () { instState.hover = false; });
    instRoot.addEventListener("focusin", function () { instState.hover = true; });
    instRoot.addEventListener("focusout", function () { instState.hover = false; });
  }

  /* ---------------- citation ---------------- */
  var copyBtn = $("#copy-cite");
  if (copyBtn) copyBtn.addEventListener("click", function () {
    var text = $("#cite-text").textContent;
    function done() { copyBtn.textContent = S.copied; setTimeout(function () { copyBtn.textContent = S.copyBib; }, 1800); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, done);
    else { var ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); } catch (e) {} ta.remove(); done(); }
  });

  /* ---------------- language switch: land on the same section, keep the view ---------------- */
  var KEEP = "fle.keep";
  function restoreView() {
    try {
      var raw = sessionStorage.getItem(KEEP);
      if (!raw) return;
      sessionStorage.removeItem(KEEP);
      var k = JSON.parse(raw);
      if (k.tab === "overall" || V[k.tab]) lb.tab = k.tab;
      if (BRIEF_IDX[k.brief] != null) lb.brief = k.brief;
      if (k.sense === "overall" || F.scores[k.sense]) senseTab = k.sense;
      if (k.v === "all" || V[k.v]) state.v = k.v;
      if (k.type === "all" || F.workTypes.indexOf(k.type) >= 0) state.type = k.type;
      if (k.sort && ["default", "hardest", "highest", "files"].indexOf(k.sort) >= 0) state.sort = k.sort;
      if (k.voice && $("#voice-tabs [data-vtab='" + k.voice + "']")) voiceTab = k.voice;
    } catch (e) { /* storage unavailable: start from the defaults */ }
  }
  $$(".lang-switch a[href]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      if (e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      var hash = "", m = location.hash.match(/^#task\/[\w-]+/);
      if (m && dlg.open) hash = m[0];
      else {
        var cur = null;
        $$("main > section[id]").forEach(function (s) { if (s.getBoundingClientRect().top <= 100) cur = s; });
        if (cur && cur.id !== "top") hash = "#" + cur.id;
      }
      try { sessionStorage.setItem(KEEP, JSON.stringify({ tab: lb.tab, brief: lb.brief, sense: senseTab, v: state.v, type: state.type, sort: state.sort, voice: voiceTab })); } catch (err) { /* ignore */ }
      e.preventDefault();
      location.href = a.getAttribute("href") + hash;
    });
  });

  /* Deep links to a section (e.g. after a language switch) jump straight there instead of
     animating through the whole page; in-page navigation keeps the smooth scrolling. */
  if (/^#[\w-]+$/.test(location.hash) && document.getElementById(location.hash.slice(1))) {
    var rootStyle = document.documentElement.style;
    rootStyle.scrollBehavior = "auto";
    window.addEventListener("load", function () { setTimeout(function () { rootStyle.scrollBehavior = ""; }, 400); });
  }

  /* ---------------- boot ---------------- */
  restoreView();
  renderTaxonomy();
  renderFilters();
  renderTasks();
  renderLeaderboard();
  renderSense();
  renderFindings();
  /* ---------------- 04 Approach: interactive step progression animation ---------------- */
  function initPipeline() {
    var pipe = $(".pipeline");
    if (!pipe) return;
    var steps = $$(".step", pipe);
    if (!steps.length) return;
    var active = 0, timer = 0, paused = false, inView = false;

    function setStep(idx) {
      active = ((idx % steps.length) + steps.length) % steps.length;
      var frac = steps.length > 1 ? active / (steps.length - 1) : 1;
      pipe.style.setProperty("--pipe-p", frac.toFixed(4));
      steps.forEach(function (st, i) {
        st.classList.toggle("is-active", i === active);
        st.classList.toggle("is-done", i < active);
      });
    }
    function start() {
      if (reduceMotion || timer || paused || !inView) return;
      timer = setInterval(function () { setStep(active + 1); }, 2200);
    }
    function stop() {
      if (timer) { clearInterval(timer); timer = 0; }
    }

    steps.forEach(function (st, i) {
      st.addEventListener("mouseenter", function () { paused = true; stop(); setStep(i); });
      st.addEventListener("click", function () { setStep(i); });
    });
    pipe.addEventListener("mouseleave", function () { paused = false; start(); });

    setStep(0);
    if ("IntersectionObserver" in window && !reduceMotion) {
      var po = new IntersectionObserver(function (entries) {
        inView = entries[0].isIntersecting;
        if (inView) { setStep(active); start(); }
        else stop();
      }, { threshold: 0.25 });
      po.observe(pipe);
    }
  }

  /* ---------------- 03 Why: fast scroll-triggered typewriter reveal on .why-punch ---------------- */
  function initWhyTypewriter() {
    var el = $(".why-punch");
    if (!el || reduceMotion) return;
    var fullText = el.textContent.trim();
    el.setAttribute("aria-label", fullText);
    var chars = [];
    function wrapNode(node) {
      if (node.nodeType === 3) {
        var frag = document.createDocumentFragment();
        var str = node.nodeValue || "";
        for (var i = 0; i < str.length; i++) {
          var sp = document.createElement("span");
          sp.className = "tw-ch";
          sp.setAttribute("aria-hidden", "true");
          sp.textContent = str[i];
          if (str[i] === ":" || str[i] === "：") sp.dataset.pause = "130";
          chars.push(sp);
          frag.appendChild(sp);
        }
        node.parentNode.replaceChild(frag, node);
      } else if (node.nodeType === 1) {
        Array.prototype.slice.call(node.childNodes).forEach(wrapNode);
      }
    }
    Array.prototype.slice.call(el.childNodes).forEach(wrapNode);
    el.classList.add("is-tw");

    var started = false;
    var speed = LANG === "zh" ? 32 : 16;
    function revealAll() {
      started = true;
      chars.forEach(function (c) { c.classList.add("on"); c.classList.remove("is-cur"); });
      el.classList.add("tw-done");
    }
    function run() {
      if (started) return;
      started = true;
      var i = 0;
      function step() {
        if (i > 0) chars[i - 1].classList.remove("is-cur");
        if (i >= chars.length) {
          if (chars.length) chars[chars.length - 1].classList.add("is-cur", "is-blink");
          setTimeout(function () {
            if (chars.length) chars[chars.length - 1].classList.remove("is-cur", "is-blink");
            el.classList.add("tw-done");
          }, 480);
          return;
        }
        var ch = chars[i];
        ch.classList.add("on", "is-cur");
        var extra = ch.dataset.pause ? parseInt(ch.dataset.pause, 10) : 0;
        i += 1;
        setTimeout(step, speed + extra);
      }
      step();
    }

    if (!("IntersectionObserver" in window)) { revealAll(); return; }
    if (el.getBoundingClientRect().top < window.innerHeight * 0.15) { revealAll(); return; }
    var io = new IntersectionObserver(function (entries) {
      if (entries[0].isIntersecting) {
        io.disconnect();
        run();
      }
    }, { threshold: 0.35, rootMargin: "0px 0px -8% 0px" });
    io.observe(el);
  }

  renderVoices();
  renderMatrix();
  renderInstitutions();
  initPipeline();
  initWhyTypewriter();
  observe(document);
  route();
})();
