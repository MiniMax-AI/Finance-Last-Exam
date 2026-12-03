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
      allVerticals: "All verticals", anyType: "Any work type", noMatch: "No task matches these filters.",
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
            "Harness and effort settings differ by vertical for some models (see each tab), and a few Insurance cells are still completing, so the overall view is indicative.",
            "Ordinary items pass or fail and carry a weight of 1, 3 or 5. Failed or empty sessions are never scored as zero: they are excluded or re-run."]);
      },
      wCount: function (name, k) { return name + " " + k; },
      scoreNote: "Per-judge hard gates on top of 1/3/5 weighted binary items: a judge scores 0 on any failed gate before judge scores are averaged. Failed or empty sessions are excluded or re-run.",
      senseAria: "Short versus detailed brief scores by model",
      senseTip: function (n, s, l) { return n + ": short " + s + ", detailed " + l; },
      f1k: "Best short-brief score in any vertical",
      f1text: function (list, left) { return "Given the brief a real MD would write, even the strongest model leaves " + left + "% of the expert-defined value on the table. Best by vertical: " + list + "."; },
      pointsUnit: "points", f2k: "Average gain from the detailed brief",
      f2text: "Same task, same rubric: scores jump once the method is spelled out. That gap is the financial sense models do not yet bring on their own.",
      f3k: "Short-brief spread, first to last",
      f3text: function (o) { return "Wide gaps between the strongest and weakest model in every vertical (" + o + "). The benchmark separates models at the frontier instead of saturating."; },
      f4k: function (t) { return "Hardest scored task · " + t + " · short brief"; },
      f4a: "The average across models on the hardest task. ",
      f4ms: "Building a market from scratch out of contradictory expert calls, two prospectus versions and screenshots is still far out of reach. ",
      f4rs: "Under hard gates, no model cleared all three execution and audit checks from the short brief alone. ",
      f4b: function (v) { return "Even with the detailed brief the average reaches only " + v + "."; },
      f5num: "different leaders", f5k: "Short-brief leader by vertical", colon: ": ",
      paren: function (v) { return " (" + v + ")"; },
      f5tail: ". No model leads everywhere; each vertical exposes different strengths and blind spots.",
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
      allVerticals: "全部板块", anyType: "全部工作类型", noMatch: "没有符合筛选条件的任务。",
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
            "部分模型在不同板块使用的 harness 和推理强度不同（见各板块标签页），且保险板块尚有少量单元格在跑，因此总榜仅供参考。",
            "普通评分项只判通过或不通过，权重为 1、3 或 5。失败或空的会话不按零分计：会被剔除或重跑。"]);
      },
      wCount: function (name, k) { return name + " " + k + " 个"; },
      scoreNote: "普通评分项权重 1/3/5，叠加逐评委硬门禁：任一门禁未过则该评审记 0 分，再对各评审取均值。失败或空的会话会被剔除或重跑。",
      senseAria: "各模型短版与详版说明得分对比",
      senseTip: function (n, s, l) { return n + "：短版 " + s + "，详版 " + l; },
      f1k: "各板块中短版说明的最高分",
      f1text: function (list, left) { return "面对真实 MD 会写的那种简短说明，即便是最强的模型，也有 " + left + "% 的专家定义价值没能拿到。各板块最高分：" + list + "。"; },
      pointsUnit: "分", f2k: "详版说明带来的平均提升",
      f2text: "同一任务、同一评分细则：一旦把方法讲清楚，分数就大幅上升。这段差距，正是模型自己还拿不出来的金融判断力。",
      f3k: "短版首尾分差",
      f3text: function (o) { return "每个板块中，最强与最弱模型之间都有明显差距（" + o + "）。这个基准能把前沿模型区分开，而不是趋于饱和。"; },
      f4k: function (t) { return "最难的已评分任务 · " + t + " · 短版"; },
      f4a: "这是各模型在最难任务上的平均分。",
      f4ms: "要从相互矛盾的专家访谈、两版招股书和截图中从零搭出一个市场模型，目前仍远远做不到。",
      f4rs: "在硬门禁下，仅靠短版说明，没有一个模型能同时通过三项执行与核验底线。",
      f4b: function (v) { return "即使给出详版说明，平均分也只有 " + v + "。"; },
      f5num: "个不同的第一名", f5k: "各板块短版第一名", colon: "：",
      paren: function (v) { return "（" + v + "）"; },
      f5tail: "。没有哪个模型在所有板块都领先，每个板块暴露出的长处和盲区各不相同。",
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
  /* scored verticals, in the order of F.verticals (PE / VC, IBD, PM & Risk, Consulting & CDD, Insurance) */
  var DOMAINS = F.verticals.map(function (v) { return v.id; }).filter(function (d) { return F.scores[d]; });

  /* per-task score lookup */
  var TS = {};
  DOMAINS.forEach(function (d) {
    var S = F.scores[d];
    S.tasks.forEach(function (tid, i) {
      var o = { domain: d, short: {}, long: {} };
      Object.keys(S.models).forEach(function (mid) {
        o.short[mid] = S.models[mid].short[i];
        o.long[mid] = S.models[mid].long[i];
      });
      o.meanShort = mean(vals(o.short));
      o.meanLong = mean(vals(o.long));
      TS[tid] = o;
    });
  });

  /* overall = mean over every scored task, so each task counts equally and a vertical weighs in
     proportion to its number of tasks. As within a vertical, a task without a valid score for a
     model is left out of that model's mean. Average = mean of the short and detailed scores. */
  function overallSummary() {
    var res = {};
    F.models.forEach(function (m) {
      var s = [], l = [];
      DOMAINS.forEach(function (d) {
        var r = F.scores[d].models[m.id];
        if (r) { s = s.concat(r.short || []); l = l.concat(r.long || []); }
      });
      var ms = mean(s), ml = mean(l);
      res[m.id] = [ms, ml, ms != null && ml != null ? (ms + ml) / 2 : null];
    });
    return res;
  }
  /* scored verticals where some model has no valid score on a task (named in the overall notes) */
  function gapVerticals() {
    return DOMAINS.filter(function (d) {
      var sc = F.scores[d];
      return Object.keys(sc.models).some(function (mid) {
        return (sc.models[mid].short || []).concat(sc.models[mid].long || []).some(function (v) { return v == null; });
      });
    });
  }
  function summaryFor(tab) { return tab === "overall" ? overallSummary() : F.scores[tab].summary; }

  /* colour scale for heatmap cells */
  var STOPS = [[0, [249, 238, 236]], [15, [248, 244, 235]], [30, [252, 233, 184]], [48, [168, 220, 196]], [65, [43, 174, 122]], [80, [14, 122, 82]]];
  function heat(v) {
    if (v == null) return { bg: "transparent", fg: "#9A9DA6" };
    var x = Math.max(STOPS[0][0], Math.min(STOPS[STOPS.length - 1][0], v)), i = 0;
    while (i < STOPS.length - 2 && x > STOPS[i + 1][0]) i++;
    var a = STOPS[i], b = STOPS[i + 1], t = (x - a[0]) / (b[0] - a[0]);
    var c = a[1].map(function (ch, k) { return Math.round(ch + (b[1][k] - ch) * t); });
    return { bg: "rgb(" + c.join(",") + ")", fg: v >= 66 ? "#FFFFFF" : "#16213A" };
  }

  /* ---------------- nav ---------------- */
  var nav = $("#nav");
  function updateNav() {
    if (window.scrollY < 30) { nav.classList.remove("is-solid", "is-ink"); return; }
    var el = document.elementFromPoint(window.innerWidth / 2, 80);
    var sec = el && el.closest ? el.closest("section, footer") : null;
    var ink = !!sec && (sec.classList.contains("hero") || sec.classList.contains("section-ink") || sec.tagName === "FOOTER");
    nav.classList.toggle("is-ink", ink);
    nav.classList.toggle("is-solid", !ink);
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

  var SECTION_TO_LINK = { why: "#why", approach: "#approach", different: "#approach", coverage: "#tasks", tasks: "#tasks",
    leaderboard: "#leaderboard", sense: "#sense", workspace: "#sense", rubrics: "#sense", findings: "#sense", compare: "#compare", "built-with": "#compare" };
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
  function renderTaxonomy() {
    $("#taxonomy").innerHTML = F.verticals.map(function (v) {
      var tasks = F.tasks.filter(function (t) { return t.v === v.id; });
      var fams = uniq(tasks.map(function (t) { return t.family; }));
      var body = fams.map(function (f) {
        return '<div class="tax-fam"><p class="tax-fam-name">' + esc(f) + "</p>" +
          tasks.filter(function (t) { return t.family === f; }).map(function (t) {
            return '<a class="tax-task" href="#task/' + t.id + '">' + esc(t.title) + "</a>";
          }).join("") + "</div>";
      }).join("");
      return '<div class="tax-col" style="--vc:' + v.color + '"><div class="tax-head"><p class="tax-name">' + esc(v.name) +
        '</p><div class="tax-sub"><span>' + S.nTasks(tasks.length) + '</span><span class="tax-status' + (v.scored ? " live" : "") + '">' +
        (v.scored ? S.scored : S.inEval) + '</span></div><p class="tax-blurb">' + esc(v.blurb) + '</p></div><div class="tax-body">' + body + "</div></div>";
    }).join("");

    var order = ["United States", "United Kingdom", "Europe", "Canada", "Bermuda", "Mainland China", "Hong Kong", "South Korea"];
    var counts = {};
    F.tasks.forEach(function (t) { t.markets.forEach(function (m) { counts[m] = (counts[m] || 0) + 1; }); });
    $("#markets-list").innerHTML = order.filter(function (m) { return counts[m]; }).map(function (m) {
      return esc(term("markets", m)) + ' <span style="color:var(--faint);font-family:var(--mono);font-size:12px">' + counts[m] + "</span>";
    }).join(" · ");
  }

  /* ---------------- task explorer ---------------- */
  var state = { v: "all", type: "all", q: "" };
  function deliverChips(t) {
    return uniq(t.deliver.map(function (d) { return d[0]; })).map(function (k) {
      return '<span class="dchip">' + esc(F.deliverableTypes[k] || k) + "</span>";
    }).join("");
  }
  function cardHTML(t) {
    var v = V[t.v], sc = TS[t.id];
    var meta = deliverChips(t) +
      (t.workspace && t.workspace.files ? '<span class="dchip files">' + S.filesChip(t.workspace.files) + "</span>" : "") +
      (t.rounds ? '<span class="dchip rounds">' + S.roundsChip(t.rounds) + "</span>" : "") +
      (t.rubric && t.rubric.items ? '<span class="dchip files">' + S.itemsChip(t.rubric.items) + "</span>" : "");
    var scores = sc
      ? '<div class="tcard-scores" aria-label="' + esc(S.avgAria) + '">' +
        '<div class="sbar"><span>' + S.short + '</span><span class="sbar-track"><span class="sbar-fill" data-w="' + fmt(sc.meanShort, 2) + '"></span></span><span class="sbar-val">' + fmt(sc.meanShort) + "</span></div>" +
        '<div class="sbar long"><span>' + S.detailed + '</span><span class="sbar-track"><span class="sbar-fill" data-w="' + fmt(sc.meanLong, 2) + '"></span></span><span class="sbar-val">' + fmt(sc.meanLong) + "</span></div></div>"
      : '<div class="tcard-pending">' + S.scoresSoon + "</div>";
    return '<a class="tcard reveal" href="#task/' + t.id + '" style="--vc:' + v.color + '">' +
      '<div class="tcard-top"><span class="tcard-v">' + esc(v.short) + "</span><span>" + esc(typesOf(t).join(" · ")) + "</span></div>" +
      '<h3 class="tcard-title">' + esc(t.title) + "</h3>" +
      '<p class="tcard-fam">' + esc(t.family) + " · " + esc(marketsOf(t).join(S.listSep)) + "</p>" +
      '<p class="tcard-sum">' + esc(t.summary) + "</p>" +
      '<div class="tcard-meta">' + meta + "</div>" + scores + "</a>";
  }
  function matches(t) {
    if (state.v !== "all" && t.v !== state.v) return false;
    if (state.type !== "all" && t.types.indexOf(state.type) < 0) return false;
    if (state.q) {
      var hay = [t.title, t.family, t.summary, t.brief, V[t.v].name, V[t.v].short, t.types.join(" "), t.markets.join(" "),
        t.deliver.map(function (d) { return (F.deliverableTypes[d[0]] || d[0]) + " " + d[1]; }).join(" "),
        (t.hard || []).join(" "), (t.adds || []).join(" ")];
      if (Z) hay.push(t.en.title, t.en.family, typesOf(t).join(" "), marketsOf(t).join(" "), V[t.v].en.name, V[t.v].en.short);
      hay = hay.join(" ").toLowerCase();
      var words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
      for (var i = 0; i < words.length; i++) if (hay.indexOf(words[i]) < 0) return false;
    }
    return true;
  }
  function renderFilters() {
    var vchips = [{ id: "all", label: S.allVerticals, n: F.tasks.length }].concat(F.verticals.map(function (v) {
      return { id: v.id, label: v.short, n: F.tasks.filter(function (t) { return t.v === v.id; }).length, color: v.color };
    }));
    $("#filter-vertical").innerHTML = vchips.map(function (c) {
      return '<button class="chip' + (state.v === c.id ? " active" : "") + '" data-v="' + c.id + '"' + (c.color ? ' style="--vc:' + c.color + '"' : "") + ">" +
        (c.color ? '<span class="chip-dot"></span>' : "") + esc(c.label) + ' <span class="chip-count">' + c.n + "</span></button>";
    }).join("");
    $("#filter-type").innerHTML = ["all"].concat(F.workTypes).map(function (ty) {
      return '<button class="chip sm' + (state.type === ty ? " active" : "") + '" data-type="' + ty + '">' + (ty === "all" ? esc(S.anyType) : esc(term("types", ty))) + "</button>";
    }).join("");
  }
  function renderTasks() {
    var list = F.tasks.filter(matches);
    var grid = $("#task-grid");
    grid.innerHTML = list.length ? list.map(cardHTML).join("") : '<div class="empty">' + S.noMatch + "</div>";
    var scored = list.filter(function (t) { return TS[t.id]; }).length;
    $("#task-count").textContent = S.count(list.length, scored, list.length - scored);
    observe(grid);
  }
  $("#filter-vertical").addEventListener("click", function (e) {
    var b = e.target.closest("[data-v]"); if (!b) return;
    state.v = b.getAttribute("data-v"); renderFilters(); renderTasks();
  });
  $("#filter-type").addEventListener("click", function (e) {
    var b = e.target.closest("[data-type]"); if (!b) return;
    state.type = b.getAttribute("data-type"); renderFilters(); renderTasks();
  });
  var qTimer;
  $("#task-search").addEventListener("input", function (e) {
    clearTimeout(qTimer);
    qTimer = setTimeout(function () { state.q = e.target.value.trim(); renderTasks(); }, 120);
  });

  /* ---------------- task dialog ---------------- */
  var dlg = $("#task-dialog"), dlgInner = $("#td-inner");
  function taskDialogHTML(t) {
    var v = V[t.v], sc = TS[t.id];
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

    var scores = "";
    if (sc) {
      var rows = F.models.map(function (m) { return { m: m, s: sc.short[m.id], l: sc.long[m.id] }; })
        .filter(function (r) { return r.s != null || r.l != null; })
        .sort(function (a, b) { return (b.s == null ? -1 : b.s) - (a.s == null ? -1 : a.s); });
      scores = '<div><p class="td-k">' + S.kScores(fmt(sc.meanShort), fmt(sc.meanLong)) + '</p><div class="td-scores">' +
        '<div class="tds-row th"><span>' + S.model + "</span><span></span><span>" + S.short + "</span><span>" + S.detailed + "</span></div>" +
        rows.map(function (r) {
          return '<div class="tds-row"><span class="tds-name"><span class="lb-dot" style="--mc:' + r.m.color + '"></span>' + esc(r.m.name) + "</span>" +
            '<span class="tds-bars"><i class="s" style="width:' + (r.s || 0) + '%"></i><i class="l" style="width:' + (r.l || 0) + '%"></i></span>' +
            '<span class="tds-v">' + fmt(r.s) + '</span><span class="tds-v l">' + fmt(r.l) + "</span></div>";
        }).join("") + "</div></div>";
    } else {
      scores = '<div class="tcard-pending">' + S.vertPending + "</div>";
    }
    var note = t.note ? '<p class="td-foot">' + esc(t.note) + "</p>" : "";
    var foot = '<p class="td-foot">' + S.dlgFoot + "</p>";
    return head + '<div class="td-body" style="--vc:' + v.color + '"><div class="td-cols">' + briefBlock + second + "</div>" + facts + hardBlock + scores + note + foot + "</div>";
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
        '<span class="lb-model"><span class="lb-dot"></span><span><span class="lb-name">' + esc(r.m.name) + '</span><span class="lb-lab">' + esc(r.m.lab) +
        (harness ? ' · <span class="lb-harness">' + esc(harness) + "</span>" : "") + (r.m.note ? ' · <span class="lb-note">' + esc(r.m.note) + "</span>" : "") + "</span></span></span>" +
        '<span class="lb-bar" aria-hidden="true"><span class="lb-scale"><span class="lb-fill" data-w="' + val.toFixed(2) + '"></span></span></span>' +
        COLS.map(function (c, k) { return '<span class="lb-num' + (c[0] === lb.brief ? " on" : "") + '">' + fmt(r.s[k]) + "</span>"; }).join("") + "</div>";
    }).join("");
    return '<div class="lb-table" role="table">' + head + body + "</div>" +
      '<p class="lb-caption">' + esc(S.ranked(BRIEF_LABEL[lb.brief])) + '<span class="lb-cap-bar">' + esc(S.capBar) + "</span></p>";
  }
  function cellVal(sc, mid) {
    if (lb.brief === "short") return sc.short[mid];
    if (lb.brief === "long") return sc.long[mid];
    var s = sc.short[mid], l = sc.long[mid];
    return s != null && l != null ? (s + l) / 2 : null;
  }
  function heatDomain(d, order) {
    var S = F.scores[d];
    var head = "<tr><th>" + STR[LANG].model + "</th>" + S.tasks.map(function (tid) {
      return '<th><a href="#task/' + tid + '">' + esc(T[tid].title) + "</a></th>";
    }).join("") + "</tr>";
    var body = order.map(function (mid) {
      return "<tr><th>" + esc(M[mid].name) + "</th>" + S.tasks.map(function (tid) {
        var v = cellVal(TS[tid], mid), c = heat(v);
        return '<td><div class="heat-cell" style="background:' + c.bg + ";color:" + c.fg + '">' + fmt(v) + "</div></td>";
      }).join("") + "</tr>";
    }).join("");
    var foot = "<tr><th>" + STR[LANG].modelMean + "</th>" + S.tasks.map(function (tid) {
      var sc = TS[tid], v = lb.brief === "short" ? sc.meanShort : lb.brief === "long" ? sc.meanLong : mean([sc.meanShort, sc.meanLong]);
      return '<td><div class="heat-cell">' + fmt(v) + "</div></td>";
    }).join("") + "</tr>";
    return '<table class="heat-tasks"><thead>' + head + "</thead><tbody>" + body + "</tbody><tfoot>" + foot + "</tfoot></table>";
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
    return "<table><thead>" + head + "</thead><tbody>" + body + "</tbody></table>";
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
    var heatHTML = isOverall ? heatOverall(order) : heatDomain(lb.tab, order);
    panel.innerHTML = '<div class="lb-head"><div><p class="lb-title">' + title + '</p></div><p class="lb-meta">' + meta + "</p></div>" +
      lbTable(summary, isOverall ? null : lb.tab) +
      '<div class="heat-wrap"><div class="heat-title"><h3>' + (isOverall ? S.byVertical : S.byTask) + ' <span style="font-family:var(--mono);font-size:12px;color:var(--muted);letter-spacing:.04em">· ' + esc(S.lower(BRIEF_LABEL[lb.brief])) + "</span></h3>" + '<span class="heat-scale">0<i></i>100</span></div><div class="heat">' + heatHTML + "</div></div>" +
      '<div class="lb-notes">' + notes.map(function (n) { return "<p>" + esc(n) + "</p>"; }).join("") + "</div>";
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
    var hardest = null;
    Object.keys(TS).forEach(function (tid) { if (!hardest || TS[tid].meanShort < TS[hardest].meanShort) hardest = tid; });
    var gmax = Math.max.apply(null, gaps.map(function (g) { return g.v; }));

    var cards = [];
    cards.push('<article class="fcard dark reveal"><p class="fcard-num">' + fmt(bestAll.v) + '<small>/ 100</small></p><p class="fcard-k">' + S.f1k + '</p><p class="fcard-text">' +
      S.f1text(best.map(function (b) { return esc(V[b.d].short) + " " + fmt(b.v); }).join(" · "), Math.round(100 - bestAll.v)) + "</p></article>");
    cards.push('<article class="fcard reveal"><p class="fcard-num">+' + fmt(gapAll) + '<small>' + S.pointsUnit + '</small></p><p class="fcard-k">' + S.f2k + '</p><p class="fcard-text">' + S.f2text + '</p><div class="fcard-bars">' +
      gaps.map(function (g) { return '<div class="fb"><span>' + esc(V[g.d].short) + '</span><span class="fb-track"><span class="fb-fill" data-w="' + (g.v / gmax * 100).toFixed(1) + '"></span></span><span class="fb-val">+' + fmt(g.v) + "</span></div>"; }).join("") + "</div></article>");
    cards.push('<article class="fcard reveal"><p class="fcard-num">' + fmt(widest.v) + '<small>' + S.pointsUnit + '</small></p><p class="fcard-k">' + S.f3k + " · " + esc(V[widest.d].short) + '</p><p class="fcard-text">' +
      S.f3text(spreads.filter(function (s) { return s.d !== widest.d; }).map(function (s) { return esc(V[s.d].short) + " " + fmt(s.v); }).join(" · ")) + "</p></article>");
    cards.push('<article class="fcard wide reveal"><p class="fcard-num">' + fmt(TS[hardest].meanShort) + '<small>/ 100</small></p><p class="fcard-k">' + S.f4k(esc(T[hardest].title)) + '</p><p class="fcard-text">' + S.f4a +
      (hardest === "market-sizing" ? S.f4ms : hardest === "redemption-shock" ? S.f4rs : "") + S.f4b(fmt(TS[hardest].meanLong)) + "</p></article>");
    cards.push('<article class="fcard wide reveal"><p class="fcard-num">' + uniq(best.map(function (b) { return b.mid; })).length + '<small>' + S.f5num + '</small></p><p class="fcard-k">' + S.f5k + '</p><p class="fcard-text">' +
      best.map(function (b) { return "<b>" + esc(V[b.d].short) + "</b>" + S.colon + esc(M[b.mid].name) + S.paren(fmt(b.v)); }).join(" · ") +
      S.f5tail + "</p></article>");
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

  /* ---------------- expert panel tabs (by vertical) ---------------- */
  var voiceTab = "hf";
  function renderVoices() {
    var tabs = $$("#voice-tabs [data-vtab]");
    if (!tabs.length) return;
    tabs.forEach(function (b) { b.setAttribute("aria-selected", b.getAttribute("data-vtab") === voiceTab ? "true" : "false"); });
    $$("#voice-panels [data-vpanel]").forEach(function (p) {
      var on = p.getAttribute("data-vpanel") === voiceTab;
      p.hidden = !on;
    });
  }
  var vtabsEl = $("#voice-tabs");
  if (vtabsEl) vtabsEl.addEventListener("click", function (e) {
    var b = e.target.closest("[data-vtab]"); if (!b) return;
    voiceTab = b.getAttribute("data-vtab");
    renderVoices();
  });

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
      try { sessionStorage.setItem(KEEP, JSON.stringify({ tab: lb.tab, brief: lb.brief, sense: senseTab, v: state.v, type: state.type, voice: voiceTab })); } catch (err) { /* ignore */ }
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
  renderVoices();
  renderMatrix();
  observe(document);
  route();
})();
