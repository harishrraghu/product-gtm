/* ═══════════════════════════════════════════════════════════════
   product-intel — landing page behaviour
   No dependencies, no network. One rAF loop for the canvas graph.
   ═══════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  var isNarrow = function () { return window.matchMedia('(max-width: 720px)').matches; };
  var still = function () { return reduceMotion.matches; };

  /* ───────────────────────── nav: transparent → opaque ──────────────────────── */
  (function nav() {
    var el = document.getElementById('nav');
    if (!el) return;
    var tick = function () { el.classList.toggle('is-stuck', window.scrollY > 24); };
    tick();
    window.addEventListener('scroll', tick, { passive: true });
  })();

  /* ───────────────────────── intelligence graph ──────────────────────── */
  (function graph() {
    var canvas = document.getElementById('graph-canvas');
    var figure = document.getElementById('graph');
    var card = document.getElementById('graph-card');
    var cardTitle = document.getElementById('graph-card-title');
    var cardBody = document.getElementById('graph-card-body');
    var cardMeta = document.getElementById('graph-card-meta');
    var hint = document.getElementById('graph-hint');
    if (!canvas || !canvas.getContext) return;
    if (still() || isNarrow()) return;      // CSS shows the text pipeline instead

    var ctx = canvas.getContext('2d');

    // x,y are normalised (0..1) positions inside the canvas box.
    var NODES = [
      { id: 'CODE',        x: .16, y: .18, t: 'the repository, read locally',
        m: 'tree-sitter index · repo paths on every claim' },
      { id: 'PRODUCT',     x: .40, y: .10, t: 'capabilities you actually shipped',
        m: 'IMPLEMENTED / PARTIAL / STUB / MISSING' },
      { id: 'MARKET',      x: .66, y: .16, t: 'category, buyers, expectations',
        m: 'cited web research (source + retrieved date)' },
      { id: 'COMPETITORS', x: .86, y: .34, t: 'who else solves this',
        m: 'named, sourced, never recalled from memory' },
      { id: 'FEATURES',    x: .82, y: .60, t: 'table stakes, gaps, differentiators',
        m: 'matrix.md — your repo vs their claims' },
      { id: 'ICP',         x: .62, y: .78, t: 'a versioned hypothesis',
        m: 'icp-v1, v2, v3 — nothing overwritten' },
      { id: 'ACCOUNTS',    x: .38, y: .86, t: '20–30 real companies',
        m: 'confidence-rated; names never invented' },
      { id: 'CUSTOMER',    x: .14, y: .70, t: 'meetings, transcripts',
        m: 'outreach is drafted; a human sends it' },
      { id: 'SIGNALS',     x: .10, y: .45, t: 'what they actually said',
        m: 'verbatim quotes, weighted by pipeline' },
      { id: 'ENGINEERING', x: .34, y: .44, t: 'a spec a coding agent can run',
        m: 'requires an explicit human decision' }
    ];

    var EDGES = [
      [0,1],[1,2],[2,3],[3,4],[4,5],[5,6],[6,7],[7,8],[8,9],[9,0],
      [1,4],[4,9],[8,5],[2,4]
    ];

    var W = 0, H = 0, dpr = 1;
    var hovered = -1, focused = -1;
    var mx = -1, my = -1;         // pointer, in canvas px
    var par = { x: 0, y: 0 };     // parallax target
    var parNow = { x: 0, y: 0 };
    var t0 = performance.now();
    var running = false, visible = true, onscreen = true;

    function resize() {
      var r = canvas.getBoundingClientRect();
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = r.width; H = r.height;
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function pos(n, time) {
      // slow independent drift per node, plus parallax
      var i = NODES.indexOf(n);
      var dx = Math.sin(time / 3400 + i * 1.7) * 6;
      var dy = Math.cos(time / 4100 + i * 2.3) * 6;
      return {
        x: n.x * W + dx + parNow.x * (0.4 + (i % 3) * 0.22),
        y: n.y * H + dy + parNow.y * (0.4 + (i % 3) * 0.22)
      };
    }

    function neighbours(idx) {
      var set = {};
      if (idx < 0) return set;
      set[idx] = true;
      EDGES.forEach(function (e) {
        if (e[0] === idx) set[e[1]] = true;
        if (e[1] === idx) set[e[0]] = true;
      });
      return set;
    }

    function draw(time) {
      var el = (time - t0);
      ctx.clearRect(0, 0, W, H);

      parNow.x += (par.x - parNow.x) * 0.06;
      parNow.y += (par.y - parNow.y) * 0.06;

      var active = hovered >= 0 ? hovered : focused;
      var near = neighbours(active);
      var pts = NODES.map(function (n) { return pos(n, el); });

      // edges
      EDGES.forEach(function (e) {
        var a = pts[e[0]], b = pts[e[1]];
        var lit = active >= 0 && (e[0] === active || e[1] === active);
        var dim = active >= 0 && !lit;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.lineWidth = lit ? 1.4 : 1;
        ctx.strokeStyle = lit ? 'rgba(156,125,255,.85)'
                             : dim ? 'rgba(134,139,152,.13)' : 'rgba(134,139,152,.34)';
        ctx.stroke();

        // travelling pulse along each edge
        var speed = 5200 + (e[0] * 137 + e[1] * 89) % 2600;
        var p = ((el + e[0] * 900) % speed) / speed;
        var px = a.x + (b.x - a.x) * p;
        var py = a.y + (b.y - a.y) * p;
        ctx.beginPath();
        ctx.arc(px, py, lit ? 2.4 : 1.6, 0, Math.PI * 2);
        ctx.fillStyle = lit ? 'rgba(185,163,255,.95)'
                            : dim ? 'rgba(156,125,255,.16)' : 'rgba(156,125,255,.5)';
        ctx.fill();
      });

      // nodes
      NODES.forEach(function (n, i) {
        var p = pts[i];
        var isActive = i === active;
        var isNear = near[i];
        var dim = active >= 0 && !isNear;

        var r = isActive ? 7 : 5.2;
        if (isActive) {
          ctx.beginPath();
          ctx.arc(p.x, p.y, 15, 0, Math.PI * 2);
          ctx.fillStyle = 'rgba(156,125,255,.13)';
          ctx.fill();
        }
        ctx.beginPath();
        ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
        ctx.fillStyle = isActive ? '#b9a3ff' : isNear ? '#9c7dff'
                      : dim ? 'rgba(134,139,152,.45)' : '#6d55b8';
        ctx.fill();

        ctx.font = '500 10.5px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
        ctx.textAlign = p.x > W * 0.62 ? 'right' : p.x < W * 0.24 ? 'left' : 'center';
        ctx.textBaseline = 'middle';
        var lx = ctx.textAlign === 'right' ? p.x - 11 : ctx.textAlign === 'left' ? p.x + 11 : p.x;
        var ly = ctx.textAlign === 'center' ? p.y - 15 : p.y;
        ctx.fillStyle = isActive ? '#e9eaee' : isNear ? '#a8acb8'
                      : dim ? 'rgba(134,139,152,.4)' : '#868b98';
        ctx.fillText(n.id, lx, ly);
      });

      if (running) requestAnimationFrame(draw);
    }

    function start() {
      if (running) return;
      running = true;
      t0 = performance.now() - 1;
      requestAnimationFrame(draw);
    }
    function stop() { running = false; }
    function sync() { (visible && onscreen) ? start() : stop(); }

    function hitTest(x, y) {
      var el = performance.now() - t0;
      for (var i = 0; i < NODES.length; i++) {
        var p = pos(NODES[i], el);
        if ((p.x - x) * (p.x - x) + (p.y - y) * (p.y - y) < 22 * 22) return i;
      }
      return -1;
    }

    function showCard(i) {
      if (i < 0) { card.hidden = true; if (hint) hint.textContent = 'hover a node'; return; }
      var n = NODES[i];
      cardTitle.textContent = n.id;
      cardBody.textContent = n.t;
      cardMeta.textContent = n.m;
      card.hidden = false;
      if (hint) hint.textContent = focused === i ? 'click to release' : 'click to focus';
    }

    canvas.addEventListener('mousemove', function (ev) {
      var r = canvas.getBoundingClientRect();
      mx = ev.clientX - r.left; my = ev.clientY - r.top;
      par.x = (mx / W - .5) * 16;
      par.y = (my / H - .5) * 16;
      var h = hitTest(mx, my);
      if (h !== hovered) {
        hovered = h;
        canvas.style.cursor = h >= 0 ? 'pointer' : 'default';
        showCard(h >= 0 ? h : focused);
      }
    });

    canvas.addEventListener('mouseleave', function () {
      hovered = -1; par.x = 0; par.y = 0;
      showCard(focused);
    });

    canvas.addEventListener('click', function () {
      focused = (hovered >= 0 && hovered !== focused) ? hovered : -1;
      showCard(hovered >= 0 ? hovered : focused);
    });

    document.addEventListener('visibilitychange', function () {
      visible = !document.hidden; sync();
    });

    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        onscreen = entries[0].isIntersecting; sync();
      }, { threshold: 0.01 }).observe(figure);
    }

    var rt;
    window.addEventListener('resize', function () {
      clearTimeout(rt);
      rt = setTimeout(function () {
        if (isNarrow()) { stop(); return; }
        resize(); sync();
      }, 150);
    });

    resize();
    sync();
  })();

  /* ───────────────────────── hero terminal ──────────────────────── */
  (function terminal() {
    var out = document.getElementById('term-out');
    var btn = document.getElementById('term-replay');
    var host = document.getElementById('term');
    if (!out) return;

    var SCRIPT = [
      { text: '$ product-intel run all --project my-saas', cls: 'cmd', type: true, after: 260 },
      { text: '', after: 60 },
      { text: '  reading repository ../my-saas', cls: 'dim', after: 320 },
      { text: '✓ Repository indexed            1,284 files · 9 languages', cls: 'ok', after: 240 },
      { text: '✓ 27 capabilities discovered    18 implemented · 6 partial · 3 stub', cls: 'ok', after: 240 },
      { text: '✓ Market mapped                 11 sources cited', cls: 'ok', after: 240 },
      { text: '✓ 14 competitors researched     every claim carries a URL', cls: 'ok', after: 240 },
      { text: '✓ Feature matrix built          6 table stakes · 4 gaps · 3 differentiators', cls: 'ok', after: 240 },
      { text: '✓ Pricing + positioning drafted', cls: 'ok', after: 220 },
      { text: '✓ ICP v1 generated              hypothesis, evidence-cited', cls: 'ok', after: 220 },
      { text: '✓ 28 prospect companies found   confidence-rated, no invented names', cls: 'ok', after: 220 },
      { text: '✓ 28 outreach drafts written    0 sent — a human sends every message', cls: 'ok', after: 300 },
      { text: '', after: 120 },
      { text: '  intel/my-saas/roadmap.md', cls: 'dim', after: 180 },
      { text: '  ├── P0  SSO / SAML              table stake · 3 competitors ship it', cls: 'p0', after: 150 },
      { text: '  ├── P0  Audit log export        blocks enterprise review', cls: 'p0', after: 150 },
      { text: '  ├── P1  Usage analytics view    gap · 2 of 4 competitors', cls: '', after: 150 },
      { text: '  ├── P1  Self-host quickstart    leans on your differentiator', cls: '', after: 150 },
      { text: '  └── P2  Managed hosting         defer — contradicts local-first', cls: '', after: 240 },
      { text: '', after: 80 },
      { text: '  14 artifacts written to intel/my-saas/ — plain markdown, yours to edit.', cls: 'dim', after: 0 }
    ];

    var timers = [];
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }

    function esc(s) {
      return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }
    function lineHTML(l) {
      return l.cls ? '<span class="' + l.cls + '">' + esc(l.text) + '</span>' : esc(l.text);
    }

    function renderStatic() {
      clearTimers();
      out.innerHTML = SCRIPT.map(lineHTML).join('\n');
    }

    function play() {
      clearTimers();
      out.innerHTML = '';
      var acc = [];
      var delay = 0;

      SCRIPT.forEach(function (l) {
        if (l.type) {
          // type the command out character by character
          for (var c = 1; c <= l.text.length; c++) {
            (function (n) {
              delay += 22;
              timers.push(setTimeout(function () {
                out.innerHTML = '<span class="cmd">' + esc(l.text.slice(0, n)) +
                                '</span><span class="term__cursor"></span>';
              }, delay));
            })(c);
          }
          delay += (l.after || 0);
          timers.push(setTimeout(function () {
            acc.push(lineHTML(l));
            out.innerHTML = acc.join('\n');
          }, delay));
        } else {
          delay += (l.after || 0) || 120;
          timers.push(setTimeout(function () {
            acc.push(lineHTML(l));
            out.innerHTML = acc.join('\n') + '<span class="term__cursor"></span>';
          }, delay));
        }
      });

      timers.push(setTimeout(function () {
        out.innerHTML = acc.join('\n');
      }, delay + 500));
    }

    if (btn) {
      btn.addEventListener('click', function () {
        still() ? renderStatic() : play();
      });
    }

    if (still()) {
      renderStatic();
      if (btn) btn.textContent = 'SHOW OUTPUT';
      return;
    }

    // autoplay once, when the terminal first scrolls into view
    var fired = false;
    if ('IntersectionObserver' in window && host) {
      var io = new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting && !fired) { fired = true; play(); io.disconnect(); }
      }, { threshold: 0.25 });
      io.observe(host);
    } else {
      play();
    }
  })();

  /* ───────────────────────── pipeline stages ──────────────────────── */
  (function stages() {
    var root = document.getElementById('stages');
    if (!root) return;

    var ART = {
      product: { file: 'intel/my-saas/product.md', kind: 'MARKDOWN + JSON',
        desc: 'What the repository actually implements, with a status on every claim.',
        cmd: 'python product_intel.py run product --project my-saas',
        body: '# PRODUCT\n\n## Capabilities\n- Repo indexing (tree-sitter)      IMPLEMENTED  src/index/\n- Cited web research               IMPLEMENTED  intel/research.py\n- CRM sync                         STUB         providers/crm.py\n\nREADME aspirations are never treated as shipped features.' },
      market: { file: 'intel/my-saas/market.md', kind: 'MARKDOWN',
        desc: 'The category you are actually in, who buys in it, and what they expect by default.',
        cmd: 'python product_intel.py run market --project my-saas',
        body: '# MARKET\n\nCategory: developer-facing intelligence tooling\nBuyer:    Head of Platform / VP Engineering\nExpectation baseline: SSO, audit trail, self-host option\n\n(source: https://…, retrieved: 2026-08-12)   FACT\nSegment growth estimate                       INFERENCE' },
      competitors: { file: 'intel/my-saas/competitors.md', kind: 'MARKDOWN',
        desc: 'Named competitors with sourced claims. Nothing is recalled from memory.',
        cmd: 'python product_intel.py run competitors --project my-saas',
        body: '# COMPETITORS  (14 found)\n\n## Comp A\n  pricing   $49/seat/mo   (source: URL, retrieved: 2026-08-12)\n  SAML      yes            (source: docs URL)\n  self-host no             UNKNOWN — not stated publicly' },
      matrix: { file: 'intel/my-saas/matrix.md', kind: 'MARKDOWN',
        desc: 'Your shipped capabilities against their published ones — the gap made explicit.',
        cmd: 'python product_intel.py run matrix --project my-saas',
        body: '# FEATURE MATRIX\n\n| Capability          | YOU | A | B | C | CLASS          |\n|---------------------|-----|---|---|---|----------------|\n| SSO / SAML          |  ✗  | ✓ | ✓ | ✓ | TABLE STAKE    |\n| Local-first         |  ✓  | ✗ | ✗ | ✗ | DIFFERENTIATOR |\n| Managed hosting     |  ✗  | ✓ | ✓ | ✓ | GAP            |' },
      pricing: { file: 'intel/my-saas/pricing.md', kind: 'MARKDOWN',
        desc: 'What the market charges, what your shape supports, and where you would sit.',
        cmd: 'python product_intel.py run pricing --project my-saas',
        body: '# PRICING\n\nObserved band     $29 – $99 / seat / month   (4 sources)\nMetering shape    seat-based dominant; usage-based emerging\nRecommendation    seat + self-host tier; free OSS core\nRisk              per-seat contradicts local-first story' },
      strategy: { file: 'intel/my-saas/strategy.md', kind: 'MARKDOWN',
        desc: 'Where to compete, what to ignore, and what would have to be true.',
        cmd: 'python product_intel.py run strategy --project my-saas',
        body: '# STRATEGY\n\nPlay        win on local-first + evidence, not on breadth\nConcede     managed hosting for now\nMust close  SSO before any enterprise conversation\nAssumption  buyers will self-host  ← test in first 10 calls' },
      roadmap: { file: 'intel/my-saas/roadmap.md', kind: 'MARKDOWN',
        desc: 'P0/P1/P2 ordered by what blocks a deal, not by what is fun to build.',
        cmd: 'python product_intel.py run roadmap --project my-saas',
        body: '# ROADMAP\n\nP0  SSO / SAML             table stake · 3 competitors ship it\nP0  Audit log export       blocks enterprise review\nP1  Usage analytics view   gap · 2 of 4 competitors\nP2  Managed hosting        defer — contradicts local-first' },
      positioning: { file: 'intel/my-saas/positioning.md', kind: 'MARKDOWN',
        desc: 'The sentence a buyer would repeat to a colleague, and the ones to avoid.',
        cmd: 'python product_intel.py run positioning --project my-saas',
        body: '# POSITIONING\n\nFor    platform teams under a first security review\nWho    cannot send their repository to a vendor\nIt is  a local-first intelligence pipeline\nUnlike hosted analysis tools\nIt     never moves your code off the machine' },
      icp: { file: 'intel/my-saas/icp-v3.md', kind: 'MARKDOWN · VERSIONED',
        desc: 'A hypothesis with a version number. Each revision opens with a cited changelog.',
        cmd: 'python product_intel.py run icp --project my-saas',
        body: '# ICP v3\n\n## Changelog vs v2\n- Narrowed to 40–250 headcount\n  evidence: 3 of 4 calls under 40 had no security review\n\nSegment       Series A–B dev-tool companies\nTrigger       first enterprise security review\nDisqualifier  no self-host requirement' },
      prospects: { file: 'intel/my-saas/prospects.json', kind: 'JSON + MARKDOWN',
        desc: 'Real companies, confidence-rated. If a name cannot be verified, it is not listed.',
        cmd: 'python product_intel.py run prospects --project my-saas',
        body: '[\n  {\n    "company": "Northwind Systems",\n    "why": "public SOC 2 roadmap + self-host docs",\n    "capability_needed": "auth.saml",\n    "confidence": "high",\n    "source": "https://…"\n  }\n]' },
      outreach: { file: 'intel/my-saas/drafts.json', kind: 'JSON · DRAFT-ONLY',
        desc: 'Founder-voice drafts. The tool cannot send: send() raises PermissionError.',
        cmd: 'python product_intel.py run outreach --project my-saas',
        body: '{\n  "account": "Northwind Systems",\n  "status": "DRAFT",\n  "sent_by_tool": false,\n  "note": "OutreachProvider.send() raises PermissionError"\n}\n\n28 drafted · 0 sent · you review and send every one.' },
      brief: { file: 'intel/my-saas/accounts/007-northwind.md', kind: 'MARKDOWN',
        desc: 'One account, researched before the call: what they need and what to ask.',
        cmd: 'python product_intel.py run brief --account "Northwind Systems"',
        body: '# ACCOUNT BRIEF — Northwind Systems\n\nFit         matches icp-v3 (trigger: security review)\nHypothesis  blocked on SAML before procurement\nAsk         "what does your security review require?"\nRisk        may already be committed to Comp A' },
      feedback: { file: 'intel/my-saas/feedback/001-northwind-call.md', kind: 'MARKDOWN + JSON',
        desc: 'A transcript becomes signals with verbatim quotes — and proposed decisions only.',
        cmd: 'python product_intel.py run feedback --transcript call.txt',
        body: '# CUSTOMER SIGNALS\n\nsignal: auth.saml            weight: high\n  "We need SAML before security approval."   00:14:22\n\nPROPOSED DECISION (requires your approval):\n  "Build SAML: 3 deals blocked"\n\nNothing here becomes code without you saying so.' },
      engineer: { file: 'intel/my-saas/engineering/001-build-saml.md', kind: 'MARKDOWN · SPEC',
        desc: 'Your approved decision, turned into a spec a coding agent can execute.',
        cmd: 'python product_intel.py run engineer --decision "Build SAML: 3 deals blocked"',
        body: '# ENGINEERING SPEC — SAML\n\nDecision   "Build SAML: 3 deals blocked"  (human, 2026-08-12)\nTouches    auth/session.py · auth/providers/ · models.py\nAcceptance IdP-initiated + SP-initiated login; audit event per login\nOut of scope  SCIM provisioning\n\nHand this file to Claude Code.' }
    };

    var els = {
      file: document.getElementById('artifact-file'),
      kind: document.getElementById('artifact-kind'),
      desc: document.getElementById('artifact-desc'),
      body: document.getElementById('artifact-body'),
      cmd:  document.getElementById('artifact-cmd')
    };
    var buttons = root.querySelectorAll('.stage');

    function select(btn) {
      var a = ART[btn.dataset.stage];
      if (!a) return;
      buttons.forEach(function (b) { b.classList.toggle('is-active', b === btn); });
      els.file.textContent = a.file;
      els.kind.textContent = a.kind;
      els.desc.textContent = a.desc;
      els.body.textContent = a.body;
      els.cmd.textContent = a.cmd;
    }

    buttons.forEach(function (btn) {
      btn.addEventListener('mouseenter', function () { select(btn); });
      btn.addEventListener('focus', function () { select(btn); });
      btn.addEventListener('click', function () { select(btn); });
    });

    if (buttons[0]) select(buttons[0]);
  })();

  /* ───────────────── scroll reveals: matrix rows + loop steps ──────────────── */
  (function reveals() {
    var table = document.getElementById('matrix-table');
    var steps = Array.prototype.slice.call(document.querySelectorAll('.flow__step'));

    if (still() || !('IntersectionObserver' in window)) {
      if (table) table.classList.add('is-in');
      steps.forEach(function (s) { s.classList.add('is-in'); });
      return;
    }

    if (table) {
      var to = new IntersectionObserver(function (e) {
        if (e[0].isIntersecting) { table.classList.add('is-in'); to.disconnect(); }
      }, { threshold: 0.15 });
      to.observe(table);
    }

    var so = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var i = steps.indexOf(en.target);
        setTimeout(function () { en.target.classList.add('is-in'); }, (i % 4) * 90);
        so.unobserve(en.target);
      });
    }, { threshold: 0.3 });
    steps.forEach(function (s) { so.observe(s); });
  })();

  /* ───────────────────────── ICP hypothesis score ──────────────────────── */
  (function score() {
    var el = document.getElementById('icp-score');
    if (!el) return;
    var TARGET = 92;

    if (still() || !('IntersectionObserver' in window)) { el.textContent = TARGET; return; }

    var io = new IntersectionObserver(function (entries) {
      if (!entries[0].isIntersecting) return;
      io.disconnect();
      var n = 0;
      var step = setInterval(function () {
        n += Math.max(1, Math.round((TARGET - n) / 6));
        if (n >= TARGET) { n = TARGET; clearInterval(step); }
        el.textContent = n;
      }, 34);
    }, { threshold: 0.5 });
    io.observe(el);
  })();

  /* ─────────────────── binary decode at the section boundary ─────────────────── */
  (function decode() {
    var el = document.getElementById('decode-line');
    if (!el) return;
    var WORD = 'BUILD · MEASURE · DECIDE · SHIP';
    var BITS = '01000010 01010101 01001001 01001100 01000100';

    if (still() || !('IntersectionObserver' in window)) {
      el.textContent = WORD; el.classList.add('is-done'); return;
    }
    el.textContent = BITS;

    var io = new IntersectionObserver(function (entries) {
      if (!entries[0].isIntersecting) return;
      io.disconnect();
      var i = 0;
      var glyphs = '01▚▞░▒█';
      var tick = setInterval(function () {
        i++;
        var shown = WORD.slice(0, i);
        var noise = '';
        for (var k = 0; k < Math.max(0, WORD.length - i); k++) {
          noise += glyphs[(Math.random() * glyphs.length) | 0];
        }
        el.textContent = shown + noise;
        if (i >= WORD.length) { clearInterval(tick); el.classList.add('is-done'); }
      }, 45);
    }, { threshold: 0.6 });
    io.observe(el.parentElement);
  })();

  /* ───────────────────────── copy buttons ──────────────────────── */
  (function copy() {
    document.querySelectorAll('.copy').forEach(function (box) {
      var btn = box.querySelector('.copy__btn');
      var text = box.getAttribute('data-copy') || '';
      if (!btn) return;

      btn.addEventListener('click', function () {
        var done = function () {
          btn.textContent = 'COPIED ✓';
          btn.classList.add('is-done');
          setTimeout(function () {
            btn.textContent = 'COPY';
            btn.classList.remove('is-done');
          }, 1600);
        };
        var fallback = function () {
          var ta = document.createElement('textarea');
          ta.value = text;
          ta.setAttribute('readonly', '');
          ta.style.position = 'fixed';
          ta.style.opacity = '0';
          document.body.appendChild(ta);
          ta.select();
          try { document.execCommand('copy'); done(); }
          catch (e) { btn.textContent = 'SELECT'; }
          document.body.removeChild(ta);
        };

        if (navigator.clipboard && window.isSecureContext) {
          navigator.clipboard.writeText(text).then(done, fallback);
        } else {
          fallback();
        }
      });
    });
  })();

})();
