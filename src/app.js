/* ============================================================
   UI 컨트롤러
   ============================================================ */
(function () {
  "use strict";

  /* 주문 링크 — 카카오톡 채널 '대운박사' (tools/build.py CONFIG 에서 자동으로 채워짐) */
  var ORDER_LINK = "{{KAKAO_URL}}";
  var ORDER_LIVE = /^https?:\/\//i.test(ORDER_LINK);

  /* 판매 상품 3종 — ① 15P 정밀 리포트(유입)
     ② 프리미엄 운세 분석(1인 심층, 업셀) ③ 2인 정밀 궁합(두 사람)
     프리미엄과 궁합은 서로 다른 상품이다 — 버튼·안내를 섞지 않는다. */
  var PRODUCTS = {
    "premium": {
      short: "프리미엄 운세 분석 (100P+)",
      spec: "대운박사 프리미엄 운세 분석 (100P+, 1인 심층 분석서, PDF)",
      vol: "100P+ · 목적별 맞춤 구성",
      price: "{{CONSULT_LABEL}}",
      totalLabel: "가격 · 견적 (부가세 포함)",
      extra: "한 사람의 사주를 100P 이상으로 정밀하게 읽는 상품입니다. 두 사람 궁합까지 원하시면 2인 정밀 궁합으로 따로 접수해 주세요."
    },
    "gunghap": {
      short: "2인 정밀 궁합 (120P+)",
      spec: "대운박사 2인 정밀 궁합 (120P+, 두 사람 궁합 리포트, PDF)",
      vol: "120P+ · 두 사람 사주 궁합",
      price: "{{CONSULT_LABEL}}",
      totalLabel: "가격 · 견적 (부가세 포함)",
      extra: "두 사람의 사주만 맞춰 보는 상품입니다. 한 사람 심층 분석서가 필요하시면 프리미엄 운세 분석으로 접수해 주세요."
    },
    "basic": {
      short: "2027 정미년 재물운 15P 정밀 리포트",
      spec: "대운박사 2027 정미년 재물운 15P 정밀 리포트 (PDF)",
      vol: "15P · A4 PDF",
      price: "{{PRICE_BASIC}}원",
      extra: "더 깊이 보시려면 프리미엄 운세 분석(100P+, 한 사람)이나 2인 정밀 궁합(120P+, 두 사람)으로 이어서 보실 수 있습니다."
    }
  };

  var KAKAO_ICON =
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">' +
    '<path d="M12 3.6C6.6 3.6 2.2 7 2.2 11.2c0 2.6 1.6 4.9 4.1 6.4-.2.8-.8 2.6-.9 3 0 .1 0 .2.2.3.1.1.3.1.4 0 .5-.3 3-1.9 3.6-2.3.7.1 1.5.2 2.4.2 5.4 0 9.8-3.4 9.8-7.6S17.4 3.6 12 3.6z" fill="currentColor"/></svg>';

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  var form = $("#saju-form");
  var yearEl = $("#f-year");
  var monthEl = $("#f-month");
  var dayEl = $("#f-day");
  var timeEl = $("#f-time");
  var nameEl = $("#f-name");
  var errEl = $("#form-error");
  var loading = $("#loading");
  var screenInput = $("#screen-input");
  var screenReport = $("#screen-report");
  var reportRoot = $("#report-root");
  var sticky = $("#sticky-cta");
  var modal = $("#order-modal");
  var toastEl = $("#toast");
  var state = { data: null, it: null, busy: false, category: "wealth" };

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function elColor(e) { return SAJU.EL_COLOR[e]; }
  var EL_DARK = { 목: "#47614F", 화: "#8A4038", 토: "#8A6A38", 금: "#6E706B", 수: "#3A4E59" };
  function elDark(e) { return EL_DARK[e] || SAJU.EL_COLOR[e]; }

  /* ---------------- 날짜 옵션 ---------------- */
  (function buildDateOptions() {
    var now = new Date();
    var maxY = now.getFullYear();
    for (var y = maxY; y >= 1920; y--) {
      var o = document.createElement("option");
      o.value = String(y); o.textContent = y + "년";
      yearEl.appendChild(o);
    }
    for (var m = 1; m <= 12; m++) {
      var om = document.createElement("option");
      om.value = String(m); om.textContent = m + "월";
      monthEl.appendChild(om);
    }
  })();

  function fillDays() {
    var y = Number(yearEl.value), m = Number(monthEl.value);
    var prev = Number(dayEl.value);
    var max = m ? new Date(y || 2000, m, 0).getDate() : 31;
    dayEl.innerHTML = '<option value="">일</option>';
    for (var d = 1; d <= max; d++) {
      var o = document.createElement("option");
      o.value = String(d); o.textContent = d + "일";
      dayEl.appendChild(o);
    }
    if (prev && prev <= max) dayEl.value = String(prev);
  }
  fillDays();
  yearEl.addEventListener("change", fillDays);
  monthEl.addEventListener("change", fillDays);

  /* ---------------- 시간 옵션 ---------------- */
  (function buildTimeOptions() {
    for (var h = 0; h < 24; h++) {
      var b = SAJU.BRANCHES[Math.floor(((h + 1) % 24) / 2)];
      var o = document.createElement("option");
      o.value = String(h);
      o.textContent = pad(h) + "시 · " + b.label;
      timeEl.appendChild(o);
    }
  })();

  /* ---------------- 관심 분야 4종 (재물·직장·연애·건강) ---------------- */
  var categoryEls = $$('input[name="category"]');
  function getCategory() {
    var c = $('input[name="category"]:checked');
    return c && COPY.categories && COPY.categories[c.value] ? c.value : "wealth";
  }
  function applyCategory(key) {
    if (!COPY.categories[key]) key = "wealth";
    var cat = COPY.categories[key];
    var set = function (sel, text) { var n = $(sel); if (n) n.textContent = text; };
    set("#brand-mode", cat.brand);
    set("#hero-kicker", cat.kicker);
    set("#hero-t1", cat.heroT1);
    set("#hero-t2", cat.heroT2);
    set("#hero-lede", cat.lede);
    set("#submit-label", cat.cta);
    set("#load-step-last", cat.loadStep);
  }
  categoryEls.forEach(function (r) {
    r.addEventListener("change", function () {
      if (r.checked) { state.category = r.value; applyCategory(r.value); }
    });
  });
  state.category = getCategory();
  applyCategory(state.category);

  /* ---------------- 토스트 ---------------- */
  var toastTimer = null;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add("is-on");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove("is-on"); }, 2600);
  }

  /* ---------------- 로딩 ---------------- */
  function runLoading(done) {
    loading.classList.add("is-active");
    loading.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    var steps = $$("#load-steps li");
    steps.forEach(function (li) { li.classList.remove("on"); });
    var i = 0;
    steps[0].classList.add("on");
    var timer = setInterval(function () {
      i++;
      if (i < steps.length) steps[i].classList.add("on");
      else clearInterval(timer);
    }, 330);
    setTimeout(function () {
      clearInterval(timer);
      steps.forEach(function (li) { li.classList.add("on"); });
      loading.classList.remove("is-active");
      loading.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
      done();
    }, 1400);
  }

  /* ---------------- 입력 처리 ---------------- */
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (state.busy) return;
    errEl.style.display = "none";
    [yearEl, monthEl, dayEl].forEach(function (n) { n.removeAttribute("aria-invalid"); });

    if (!yearEl.value || !monthEl.value || !dayEl.value) {
      errEl.textContent = "생년월일을 연도·월·일 모두 선택해 주세요.";
      errEl.style.display = "block";
      (!yearEl.value ? yearEl : !monthEl.value ? monthEl : dayEl).setAttribute("aria-invalid", "true");
      (!yearEl.value ? yearEl : !monthEl.value ? monthEl : dayEl).focus();
      return;
    }
    var y = Number(yearEl.value), m = Number(monthEl.value), d = Number(dayEl.value);
    var now = new Date();
    var birth = new Date(y, m - 1, d);
    if (y < 1899 || y > 2040) {
      errEl.textContent = "1899년부터 2040년 사이 생년월일만 계산할 수 있어요.";
      errEl.style.display = "block";
      return;
    }
    if (birth > now) {
      errEl.textContent = "아직 오지 않은 날짜예요. 생년월일을 다시 확인해 주세요.";
      errEl.style.display = "block";
      dayEl.setAttribute("aria-invalid", "true");
      return;
    }

    var unknown = timeEl.value === "unknown";
    var input = {
      year: y, month: m, day: d,
      hour: unknown ? null : Number(timeEl.value),
      minute: 0,
      unknownTime: unknown,
      gender: $('input[name="gender"]:checked').value,
      name: nameEl.value.trim().slice(0, 12)
    };

    var category = getCategory();
    state.category = category;
    applyCategory(category);

    var data;
    try {
      data = SAJU.compute(input);
    } catch (err) {
      errEl.textContent = "계산 중 문제가 생겼어요. 생년월일을 다시 확인해 주세요.";
      errEl.style.display = "block";
      return;
    }

    state.busy = true;
    var btn = $("#submit-btn");
    btn.disabled = true;
    runLoading(function () {
      var it = SAJU.interpret(data, category);
      state.data = data; state.it = it; state.busy = false;
      btn.disabled = false;
      reportRoot.innerHTML = buildReport(data, it);
      showReport();
    });
  });

  function showReport() {
    screenInput.classList.remove("is-active");
    screenReport.classList.add("is-active");
    window.scrollTo({ top: 0, behavior: "auto" });
    $("#tb-note").textContent = "대운박사 · " + (state.it && state.it.cat ? state.it.cat.tab : "2027 리포트");
    bindReport();
    setTimeout(function () { $$(".reveal").forEach(function (n) { n.classList.add("is-in"); }); }, 60);
  }

  function backToInput() {
    screenReport.classList.remove("is-active");
    screenInput.classList.add("is-active");
    sticky.classList.remove("is-on");
    $("#tb-note").textContent = "무료 · 약 1분";
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  /* ---------------- 상품 3종 (세로 스택) ---------------- */
  function productCard(o) {
    var items = o.items.map(function (t) { return "<li>" + t + "</li>"; }).join("");
    return '<article class="prod-card prod-card--' + (o.cls || o.key) + '">' +
      (o.ribbon ? '<div class="prod-ribbon"><span class="r-dot" aria-hidden="true"></span>' + o.ribbon + "</div>" : "") +
      '<div class="prod-body">' +
        '<div class="prod-main">' +
          '<div class="prod-head-row">' +
            '<span class="prod-badge prod-badge--' + o.badgeKind + '">' + o.badge + "</span>" +
            '<span class="prod-vol">' + o.vol + "</span>" +
          "</div>" +
          '<h4 class="prod-title">' + o.name + "</h4>" +
          '<ul class="prod-list">' + items + "</ul>" +
        "</div>" +
        '<div class="prod-aside">' +
          '<div class="prod-price' + (o.priceKind ? " prod-price--" + o.priceKind : "") + '">' +
            (o.priceKicker ? '<span class="prod-pk">' + o.priceKicker + "</span>" : "") +
            "<strong>" + o.price + "</strong>" +
            '<span class="prod-split">' + o.split + "</span>" +
          "</div>" +
          '<a class="btn ' + o.btn + '" data-order="' + o.key + '" href="' + ORDER_LINK +
            '" target="_blank" rel="noopener">' + KAKAO_ICON + "<span>" + o.cta + "</span></a>" +
          '<button class="prod-guide" type="button" data-guide="' + o.key + '">' + o.guide + "</button>" +
        "</div>" +
      "</div>" +
    "</article>";
  }

  function productSection(category) {
    var isLove = category === "love";
    var cards = [
      productCard({
        key: "basic",
        badge: "입문 · 바로 신청",
        badgeKind: "pick",
        vol: "15P",
        name: "2027 정미년 재물운 15P 정밀 리포트",
        items: [
          "사주 원국 · 오행 · 십성 정밀 해석",
          "2027 정미년 <b>재물 · 사업 · 부업운</b>",
          "12개월 월운 · 길일과 주의일 · 개운 가이드",
          "30일 실행 체크리스트 포함 · <b>A4 15쪽 PDF</b>"
        ],
        price: "{{PRICE_BASIC}}원",
        split: "부가세 포함 · 2027 한 해 기준 하루 27원",
        cta: "15P 리포트 신청 · {{PRICE_BASIC}}원",
        guide: "주문 방법 보기",
        btn: "btn--primary"
      }),
      productCard({
        key: "premium",
        cls: "consult",
        badge: "1:1 프리미엄",
        badgeKind: "event",
        vol: "100P+",
        name: "프리미엄 운세 분석 (100P+)",
        items: [
          "한 사람 사주를 <b>100P 이상</b>으로 정밀 해석",
          "앞으로의 <b>10년 대운</b> · 월별 흐름 · 원국·십성·용신",
          "재물·직업·배우자·건강·귀인까지",
          "<b>궁금한 질문 3개 개인 답변</b> 포함",
          "2027 신년 풀패키지로 넓히고 싶으시면 상담에서 함께 설계"
        ],
        priceKicker: "맞춤 구성",
        price: "상담 시 별도 안내",
        priceKind: "consult",
        split: "부가세 포함 견적 · 카톡 상담에서 구성 확정",
        cta: "프리미엄 운세 상담하기",
        guide: "상담 진행 방법 보기",
        btn: "btn--goldline"
      }),
      productCard({
        key: "gunghap",
        cls: "consult",
        ribbon: isLove ? "연애 · 궁합운을 보셨다면 — 두 사람의 사주는 여기서" : "",
        badge: "두 사람",
        badgeKind: "pick",
        vol: "120P+",
        name: "2인 정밀 궁합 (120P+)",
        items: [
          "두 사람 원국을 나란히 놓고 <b>합충·오행 궁합</b> 정밀 해석",
          "두 사람 <b>대운·세운 흐름</b> 비교 — 겹치는 시기와 어긋나는 시기",
          "관계·생활 리듬·재물·갈등 포인트",
          "<b>궁금한 질문 3개 개인 답변</b> 포함",
          "한 사람 심층 분석서는 포함되지 않는 <b>궁합 전용</b> 상품"
        ],
        priceKicker: "맞춤 구성",
        price: "상담 시 별도 안내",
        priceKind: "consult",
        split: "부가세 포함 견적 · 카톡 상담에서 인원·구성 확정",
        cta: "2인 궁합 상담하기",
        guide: "궁합 상담 진행 방법",
        btn: "btn--goldline"
      })
    ].join("");

    var cmpHead = ["", "15P 정밀 리포트", "프리미엄 운세 분석", "2인 정밀 궁합"];
    var cmpSub = ["", "나 한 사람 · 15P", "나 한 사람 · 100P+", "두 사람 · 120P+"];
    var cmpRows = [
      ["타고난 성향·재물 흐름", "✓", "✓", "두 사람 각각"],
      ["2027 정미년 재물운", "12개월 월운", "월운 + 10년 대운", "두 사람 세운 비교"],
      ["재물·직업·배우자·건강·귀인", "—", "✓", "관계·궁합 중심"],
      ["2인 궁합 (합충·대운 비교)", "—", "—", "✓"],
      ["궁금한 질문 3개 답변", "—", "무료 포함", "무료 포함"],
      ["가격", "{{PRICE_BASIC}}원", "상담 시 별도 안내", "상담 시 별도 안내"]
    ];
    function cell(v) {
      if (v === "—") return '<span class="cmp-v is-none">—</span>';
      if (v === "✓") return '<span class="cmp-v is-yes">✓</span>';
      var strike = v.match(/^~~([\d,]+)~~ (.+)$/);
      if (strike) {
        return '<span class="cmp-v"><s class="cmp-anchor">' + strike[1] + "</s> " + strike[2] + "</span>";
      }
      return '<span class="cmp-v">' + v + "</span>";
    }
    var cmpHTML =
      '<div class="cmp-head"><span class="cmp-k"></span>' +
        cmpHead.slice(1).map(function (h, i) {
          return "<span><b>" + h + "</b><em>" + (cmpSub[i + 1] || "") + "</em></span>";
        }).join("") +
      "</div>" +
      cmpRows.map(function (row) {
        return '<div class="cmp-row"><span class="cmp-k">' + row[0] + "</span>" +
          row.slice(1).map(cell).join("") + "</div>";
      }).join("");

    return '<section class="sec product reveal" id="product"><div class="wrap">' +
      '<div class="prod-head">' +
        '<span class="kicker"><span class="k-line"></span>REPORTS · 3</span>' +
        '<h3 class="prod-headline">무료로 뽑아 드린 내 원국,<br><span class="prod-em">어디까지 이어 갈까요</span></h3>' +
        '<p class="prod-sub">24절기 천문 절입 시각까지 반영한 정밀 만세력으로 계산한 <b>내 사주 8자</b>는 이미 나와 있습니다. 같은 원국에서 출발한 <b>15P 정밀 리포트</b>로 바로 받으시거나, 한 사람을 깊게 보는 <b>프리미엄 운세 분석(100P+)</b>, 두 사람을 맞춰 보는 <b>2인 정밀 궁합(120P+)</b> 중에서 고르시면 됩니다. 모두 카카오톡 채널 <b>대운박사</b>로 접수합니다.' + (isLove ? ' <b>연애·궁합운을 보셨다면</b> 두 사람 사주를 나란히 놓고 합충·대운을 비교하는 <b>2인 정밀 궁합(120P+)</b>으로 이어서 확인해 보세요.' : '') + '</p>' +
      "</div>" +
      '<div class="prod-stack">' + cards + "</div>" +
      '<p class="prod-extra"><span class="pe-ico" aria-hidden="true">🔒</span><b>프리미엄 운세 분석과 2인 정밀 궁합은 카톡 상담에서 시작합니다.</b> 한 사람 심층 분석과 두 사람 궁합은 서로 다른 상품입니다 — 지금 필요한 쪽 버튼으로 접수해 주시면 구성을 확인한 뒤 견적을 안내해 드립니다.</p>' +
      '<div class="cmp-block">' +
        '<div class="cmp-title"><span>3종 한눈에 비교</span><em>SWIPE</em></div>' +
        '<div class="cmp-wrap"><div class="cmp">' + cmpHTML + "</div></div>" +
      "</div>" +
      '<dl class="prod-spec">' +
        "<div><dt>판매자</dt><dd>대운컴퍼니 (대표 박경철 · 610-51-01171)</dd></div>" +
        "<div><dt>상품명</dt><dd><b>대운박사 2027 정미년 재물운 15P 정밀 리포트 · 프리미엄 운세 분석(100P+) · 2인 정밀 궁합(120P+)</b> — 모두 PDF 리포트</dd></div>" +
        "<div><dt>결제</dt><dd>15P 리포트 {{PRICE_BASIC}}원(부가세 포함) · 프리미엄 운세 분석·2인 정밀 궁합은 상담에서 구성 확정 후 견적 안내 · 카카오톡 채널 <b>대운박사</b> 접수 후 입금 안내</dd></div>" +
        "<div><dt>발송</dt><dd>입금 확인 후 24시간 안에 이메일로 PDF 발송</dd></div>" +
      "</dl>" +
      '<p class="prod-foot">카톡 채널 <b>대운박사</b>에서 <b>생년월일시·성함</b>만 보내면 접수 완료 · 궁금한 질문 3개도 함께 적어 주세요</p>' +
      "</div></section>";
  }

  /* ---------------- 리포트 렌더 ---------------- */
  function buildReport(r, it) {
    var cat = it.cat;
    var isLove = it.category === "love";
    var name = r.input.name ? esc(r.input.name) : "당신";
    var nameSuffix = r.input.name ? " 님" : "";
    var timeTxt = r.hasTime
      ? pad(r.input.hour) + "시 " + r.pillars.hour.branch.label
      : "시간 모름";
    var genderTxt = r.input.gender === "f" ? "여성" : "남성";
    var born = r.input.year + "." + pad(r.input.month) + "." + pad(r.input.day);
    var dayHanja = it.stemHanja;

    /* 원국 카드 */
    function pillarCard(pos, label, p, tg, isDay) {
      if (!p) {
        return '<div class="pillar is-empty">' +
          '<div class="p-pos">' + label + "</div>" +
          '<div class="p-tg">모름</div>' +
          '<div class="p-glyph" style="background:#EFE9DB"><span style="color:#C9C2B2">?</span></div>' +
          '<div class="p-kr">시주 제외 <em>6자</em></div>' +
          "</div>";
      }
      function block(ch, kr, el, yang) {
        return '<div class="p-glyph" style="background:' + elColor(el) + '14"><span style="color:' + elColor(el) + '">' + ch + "</span></div>" +
          '<div class="p-kr">' + kr + " <em>" + el + "·" + (yang ? "양" : "음") + "</em></div>";
      }
      return '<div class="pillar' + (isDay ? " is-day" : "") + '">' +
        '<div class="p-pos">' + label + "</div>" +
        '<div class="p-tg">' + (tg || "일간") + "</div>" +
        block(p.stem.h, p.stem.k, p.stem.el, p.stem.yang) +
        '<div class="p-rule"></div>' +
        block(p.branch.h, p.branch.k, p.branch.el, p.branch.yang) +
        "</div>";
    }

    var pillarsHTML =
      pillarCard("시", "時 · 시주", r.pillars.hour, r.tenGods.hour ? r.tenGods.hour.gan : null, false) +
      pillarCard("일", "日 · 일주", r.pillars.day, null, true) +
      pillarCard("월", "月 · 월주", r.pillars.month, r.tenGods.month.gan, false) +
      pillarCard("년", "年 · 년주", r.pillars.year, r.tenGods.year.gan, false);

    /* 오행 */
    var pct = r.elementPercent;
    var radar = radarSVG(r.counts, pct);
    var bars = SAJU.ELEMENTS.map(function (e) {
      var p = pct[e];
      var w = Math.round(p / Math.max(1, Math.max.apply(null, SAJU.ELEMENTS.map(function (x) { return pct[x]; }))) * 100);
      return '<div class="el-bar">' +
        '<div class="el-name"><span class="el-dot" style="background:' + elColor(e) + '"></span>' +
        '<span class="el-h">' + SAJU.EL_HANJA[e] + "</span><span>" + e + "</span></div>" +
        '<div class="el-track"><div class="el-fill" style="width:' + w + "%;background:" + elColor(e) + '"></div></div>' +
        '<div class="el-val"><b>' + r.counts[e] + "</b> · " + p + "%</div>" +
        "</div>";
    }).join("");

    var groupsHTML = ["비겁", "식상", "재성", "관성", "인성"].map(function (g) {
      return '<span class="chip">' + g + " <b style='color:#141619'>" + r.groups[g] + "</b></span>";
    }).join("");

    /* 세운 */

    /* 요약 */
    var kwHTML = it.keywords.map(function (k) { return '<span class="kw">' + esc(k) + "</span>"; }).join("");
    var leakHTML = it.leak.slice(0, 3).map(function (t) { return "<li>" + esc(t) + "</li>"; }).join("");
    var earnHTML = it.earn.slice(0, 3).map(function (t) { return "<li>" + esc(t) + "</li>"; }).join("");

    /* 잠금 캘린더 */
    var calHTML = it.months.map(function (m) {
      var w = Math.round((m.score - 40) / 56 * 100);
      return '<div class="cal-cell"><span class="c-m">' + m.name + "</span>" +
        '<div class="c-bar"><i style="height:' + w + '%"></i></div>' +
        '<span class="c-v blur-v">' + m.score + "</span></div>";
    }).join("");
    var cautionHTML = it.caution.map(function (m, i) {
      var w = 44 + (m.score % 17);
      return '<li><span class="c-idx">' + (i + 1) + '</span><span class="redact" style="width:' + w + 'px"></span>' +
        '<span class="redact sm" style="width:30px"></span>' +
        '<span class="lock-mini">🔒</span></li>';
    }).join("");

    var lucky = it.lucky;

    return '' +
      '<article class="report">' +

      /* ---------- 표지 ---------- */
      '<header class="cover">' +
        '<div class="wrap cover-grid">' +
          '<div class="cover-main">' +
          '<p class="kicker kicker--light"><span class="k-line"></span>2027 丁未年 · ' + esc(cat.coverKicker) + '</p>' +
          '<h2 class="cover-title">' + name + nameSuffix + '의<br><span class="gold">' + esc(cat.coverGold) + '</span></h2>' +
          '<div class="cover-meta"><span>' + born + "</span><i>·</i><span>" + timeTxt + "</span><i>·</i><span>" + genderTxt + '</span><i>·</i><span class="cover-cat">' + esc(cat.chip) + "</span><i>·</i><span>양력</span></div>" +
          '<div class="cover-brand"><span class="cb-bar"></span>발행 <b>대운박사</b> · 대운컴퍼니</div>' +
          "</div>" +
          '<div class="score-row">' +
            '<div class="score-num"><strong class="mono-num">' + it.score + '</strong><span>/100</span></div>' +
            '<div class="score-info">' +
              '<div class="s-label">' + esc(cat.scoreLabel) + '</div>' +
              '<div class="s-value">' + esc(it.scoreLabel) + "</div>" +
              '<div class="score-bar"><i style="width:' + it.score + '%"></i></div>' +
            "</div>" +
          "</div>" +
        "</div>" +
      "</header>" +

      /* ---------- 01 원국 ---------- */
      '<section class="sec reveal"><div class="wrap">' +
        '<div class="sec-head"><span class="sec-no">01</span><span class="sec-line"></span><span class="sec-label">Myeongsik · 命式</span></div>' +
        '<h2 class="sec-title">네 기둥, 여덟 글자</h2>' +
        '<p class="sec-desc">태어난 해·달·날·시각을 간지로 옮긴 원국입니다. 오른쪽부터 년·월·일·시이며, 일간이 나를 뜻합니다.</p>' +
        '<div class="pillars">' + pillarsHTML + "</div>" +
        '<div class="pillar-legend"><span><b>위</b> 천간</span><span><b>아래</b> 지지</span><span><b>십성</b> 일간 기준 관계</span><span><b>' + (r.hasTime ? "8자" : "6자") + "</b> 계산 기준</span></div>" +
        '<div class="animal-line">태어난 해는 <b>' + r.pillars.year.stem.h + r.pillars.year.branch.h + "년 · " + r.pillars.year.branch.animal + "띠</b>, 태어난 날은 <b>" + r.pillars.day.stem.h + r.pillars.day.branch.h + "일 · " + r.pillars.day.branch.animal + "의 날</b>입니다. 중심은 <b>" + it.stem.name + "(" + it.stem.hanja + ")</b> — " + esc(it.stem.line) + ".</div>" +
      "</div></section>" +

      /* ---------- 02 오행 ---------- */
      '<section class="sec reveal"><div class="wrap">' +
        '<div class="sec-head"><span class="sec-no">02</span><span class="sec-line"></span><span class="sec-label">Ohaeng · 五行</span></div>' +
        '<h2 class="sec-title">다섯 기운의 균형</h2>' +
        '<p class="sec-desc">' + (r.hasTime ? "여덟 글자" : "여섯 글자(시주 제외)") + "가 어떤 기운에 몰려 있는지 봅니다. 강한 기운은 무기가 되고, 빈 기운은 돈이 새는 자리가 됩니다.</p>" +
        '<div class="el-grid">' +
          '<div class="radar-card">' + radar + '<p class="radar-note">가장 강한 오행을 100으로 둔 상대 비율</p></div>' +
          '<div><div class="el-bars">' + bars + "</div>" +
            '<div style="margin-top:18px;display:flex;flex-wrap:wrap;gap:6px">' + groupsHTML + "</div>" +
          "</div>" +
        "</div>" +
        '<div class="note-box">' + it.notes.map(function (n) {
          return '<div class="note"><span class="mark serif">註</span><span>' + esc(n) + "</span></div>";
        }).join("") + "</div>" +
      "</div></section>" +

      /* ---------- 03 일간 ---------- */
      '<section class="sec reveal"><div class="wrap">' +
        '<div class="sec-head"><span class="sec-no">03</span><span class="sec-line"></span><span class="sec-label">Ilgan · 日干</span></div>' +
        '<h2 class="sec-title">나를 뜻하는 한 글자</h2>' +
        '<div class="stem-card" data-char="' + dayHanja + '">' +
          '<div class="stem-kicker">일간 · Day Master</div>' +
          '<div class="stem-name">' + it.stem.name + "<small>" + it.stem.hanja + " · " + esc(it.stem.image) + "</small></div>" +
          '<div class="stem-tags">' +
            '<span class="chip chip--el" style="background:' + elDark(r.dayElement) + '">' + r.dayElement + " " + SAJU.EL_HANJA[r.dayElement] + "</span>" +
            '<span class="chip">' + (r.dayYang ? "양(陽)" : "음(陰)") + "</span>" +
            '<span class="chip chip--gold">일주 ' + r.pillars.day.stem.h + r.pillars.day.branch.h + "</span>" +
          "</div>" +
          '<p class="stem-desc">' + esc(it.stem.desc) + "</p>" +
        "</div>" +
      "</div></section>" +

      /* ---------- 04 세운 ---------- */
      '<section class="sec reveal"><div class="wrap">' +
        '<div class="sec-head"><span class="sec-no">04</span><span class="sec-line"></span><span class="sec-label">2027 Sewoon · 歲運</span></div>' +
        '<h2 class="sec-title">' + esc(cat.yearTitle) + '</h2>' +
        '<div class="year-card">' +
          '<div class="year-top">' +
            '<div class="year-ganji">' +
              '<div class="ch">丁<small>정화 · 火</small></div>' +
              '<div class="div"></div>' +
              '<div class="ch">未<small>미토 · 土</small></div>' +
            "</div>" +
            '<div class="year-side"><span>歲運</span><b>2027</b></div>' +
          "</div>" +
          '<div class="year-body">' + esc(it.summary) + "</div>" +
          '<div class="year-relations">' +
            '<div class="rel"><div class="r-k">천간 丁</div><div class="r-v">' + r.year2027.gan + '</div><div class="r-d">' + esc(COPY.tenGodDesc[r.year2027.gan]) + "</div></div>" +
            '<div class="rel"><div class="r-k">지지 未</div><div class="r-v">' + r.year2027.zhi + '</div><div class="r-d">' + esc(COPY.tenGodDesc[r.year2027.zhi]) + "</div></div>" +
          "</div>" +
        "</div>" +
        '<div class="year-points">' +
          '<div class="yp-head"><span class="yp-k">2027 포인트 · ' + esc(cat.short) + '</span><span class="yp-sub">원국·십성·세운에서 계산</span></div>' +
          '<ul class="yp-list">' + it.points.map(function (p, i) {
            return '<li><span class="yp-no serif">' + pad(i + 1) + '</span><span>' + esc(p) + '</span></li>';
          }).join("") + '</ul>' +
        "</div>" +
      "</div></section>" +

      /* ---------- 05 3줄 요약 ---------- */
      '<section class="sec reveal"><div class="wrap">' +
        '<div class="sec-head"><span class="sec-no">05</span><span class="sec-line"></span><span class="sec-label">Summary · 三行</span></div>' +
        '<h2 class="sec-title">' + esc(it.head) + "</h2>" +
        '<p class="sec-desc">계산된 원국과 정미년의 관계에서 ' + esc(cat.short) + ' 관점으로 뽑은 세 줄입니다.</p>' +
        '<div class="summary">' +
          '<div class="sum-item"><div class="sum-head"><span class="sum-no">1</span><span class="sum-title">' + esc(cat.summaryTitles[0]) + '</span></div>' +
            '<div class="kw-row">' + kwHTML + "</div></div>" +
          '<div class="sum-item"><div class="sum-head"><span class="sum-no">2</span><span class="sum-title">' + esc(cat.summaryTitles[1]) + '</span></div>' +
            '<ul class="bullets">' + leakHTML + "</ul></div>" +
          '<div class="sum-item"><div class="sum-head"><span class="sum-no">3</span><span class="sum-title">' + esc(cat.summaryTitles[2]) + '</span></div>' +
            '<ul class="bullets">' + earnHTML + "</ul></div>" +
        "</div>" +
      "</div></section>" +

      /* ---------- 잠금 ---------- */
      '<section class="lock-section" id="lock-section">' +
        '<div class="wrap lock-inner">' +
          '<div class="lock-head"><span class="lock-icon">' +
            '<svg width="11" height="13" viewBox="0 0 12 14" fill="none"><path d="M3 6V4.2a3 3 0 1 1 6 0V6M2 6h8v6.5H2z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/></svg>' +
          '</span><span class="lock-eyebrow">Locked · 유료 리포트</span></div>' +
          '<h3 class="lock-title">월별 타이밍과 처방은<br>리포트에 담았습니다</h3>' +
          '<p class="lock-sub">' + esc(cat.lockSub) + '</p>' +
          '<div class="lock-chips"><span><b>12</b>개월 흐름</span><span><b>3</b>개 기회의 달</span><span><b>3</b>개 조정의 달</span><span><b>1</b>개 행운 처방</span></div>' +
          '<div class="lock-cards">' +
            '<div class="lock-card lock-card--wide">' +
              '<h4>2027 월별 재물운 캘린더 <em>12 MONTHS</em></h4>' +
              '<div class="cal">' + calHTML + "</div>" +
              '<div class="cal-legend"><span><i style="background:#D9BF88"></i>기회의 달</span><span><i style="background:#8C7440"></i>보통</span><span><i style="background:#5C5346"></i>조정의 달</span><span class="cal-lock">🔒 실제 값은 리포트에서</span></div>' +
              '<div class="lock-foot"><span>원국 · 세운 · 월운을 합산한 월별 점수</span><em>4 PAGES</em></div>' +
            "</div>" +
            '<div class="lock-card">' +
              '<h4>조심해야 할 3개월 <em>CAUTION</em></h4>' +
              '<ul class="caution-list">' + cautionHTML + "</ul>" +
              '<p class="lock-fine">지출·계약을 줄여야 하는 달</p>' +
            "</div>" +
            '<div class="lock-card">' +
              '<h4>행운 컬러 · 방향 <em>LUCKY</em></h4>' +
              '<div class="lucky-row"><span class="swatch blur-v" style="background:' + lucky.hex + '"></span>' +
              '<span class="swatch blur-v" style="background:' + lucky.hex + ';opacity:.62"></span>' +
              '<span class="swatch blur-v" style="background:' + lucky.hex + ';opacity:.34"></span></div>' +
              '<div class="lucky-meta"><span class="redact sm" style="width:52px;margin:8px auto"></span><span class="redact sm" style="width:36px;margin:8px auto"></span></div>' +
            "</div>" +
          "</div>" +
          '<div class="lock-cta">' +
            '<p class="lock-loss">' + cat.lockLoss + '</p>' +
            (isLove ? '<div class="lock-gunghap-hint"><b>연애 · 궁합운을 보셨다면</b> — 두 사람의 사주를 나란히 놓고 합충·오행·대운을 맞춰 보는 <b>2인 정밀 궁합 (120P+)</b>으로 이어서 확인해 보세요.</div>' : '') +
            (isLove
              ? '<a class="btn btn--primary" data-order="gunghap" href="' + ORDER_LINK + '" target="_blank" rel="noopener">' + KAKAO_ICON + '<span>2인 정밀 궁합 상담하기 · 120P+</span></a>' +
                '<a class="btn btn--ghost" data-order="premium" href="' + ORDER_LINK + '" target="_blank" rel="noopener">프리미엄 운세 분석 상담하기 (100P+)</a>' +
                '<a class="btn btn--ghost" data-order="basic" href="' + ORDER_LINK + '" target="_blank" rel="noopener">내 15P 재물운 리포트 신청 · {{PRICE_BASIC}}원</a>'
              : '<a class="btn btn--primary" data-order="basic" href="' + ORDER_LINK + '" target="_blank" rel="noopener">' + KAKAO_ICON + '<span>내 15P 재물운 리포트 신청 · {{PRICE_BASIC}}원</span></a>' +
                '<a class="btn btn--ghost" data-order="premium" href="' + ORDER_LINK + '" target="_blank" rel="noopener">프리미엄 운세 분석 상담하기 (100P+)</a>' +
                '<a class="btn btn--ghost" data-order="gunghap" href="' + ORDER_LINK + '" target="_blank" rel="noopener">2인 정밀 궁합 상담하기 (120P+)</a>') +
            '<p>카톡 채널 <b>대운박사</b>로 접수 · 생년월일시·성함만 보내면 완료 · 24시간 안에 이메일 발송</p>' +
          "</div>" +
        "</div>" +
      "</section>" +

      /* ---------- 상품 3종 ---------- */
      productSection(it.category) +

      /* ---------- 공유 ---------- */
      '<section class="sec reveal"><div class="wrap">' +
        '<div class="share-card">' +
          "<h3>친구에게도 보여주기</h3>" +
          "<p>내 결과 요약을 복사해서 카톡·문자로 보내면, 친구도 1분 만에 자기 재물운을 볼 수 있어요.</p>" +
          '<div class="share-actions">' +
            '<button class="btn btn--ghost" id="copy-btn">내 결과 요약 복사해서 공유하기</button>' +
          "</div>" +
          '<div class="copy-preview" id="copy-preview">' + esc(shareText()) + "</div>" +
          '<button class="link-btn" id="again-btn">다른 생년월일로 다시 보기</button>' +
        "</div>" +
      "</div></section>" +

      /* ---------- 푸터 ---------- */
      '<footer class="foot"><div class="wrap">' +
        '<div class="biz">' +
          '<div class="biz-head"><span class="biz-seal" aria-hidden="true">大運</span>' +
            '<div class="biz-name">대운박사<small>사주 · 재물운 리포트 브랜드</small></div></div>' +
          '<dl class="biz-facts">' +
            '<div><dt>상호</dt><dd><b>대운컴퍼니</b></dd></div>' +
            '<div><dt>대표</dt><dd>박경철</dd></div>' +
            '<div><dt>사업자등록번호</dt><dd>610-51-01171</dd></div>' +
            '<div><dt>소재지</dt><dd>인천광역시 서구 청라한내로72번길 13, 413-비23호(청라동, 청라 큐브시그니처 2차 오피스텔)</dd></div>' +
            '<div><dt>업태 · 종목</dt><dd>정보통신업 / 포털 및 기타 인터넷 정보 매매 서비스업</dd></div>' +
            '<div><dt>브랜드</dt><dd>대운박사 (카카오톡 채널명)</dd></div>' +
            '<div><dt>문의</dt><dd>카카오톡 채널 대운박사 (pf.kakao.com/_FTqDX)</dd></div>' +
          "</dl>" +
          '<p class="biz-line"><span class="k">판매 상품</span><span>' +
            '<b>대운박사 2027 정미년 재물운 15P 정밀 리포트 (PDF)</b><span class="bz">{{PRICE_BASIC}}원</span><br>' +
            '<b>대운박사 프리미엄 운세 분석 (100P+, 1인 심층 분석서, PDF)</b><span class="bz">{{CONSULT_LABEL}}</span><br>' +
            '<b>대운박사 2인 정밀 궁합 (120P+, 두 사람 궁합 리포트, PDF)</b><span class="bz">{{CONSULT_LABEL}}</span>' +
          "</span></p>" +
          '<p class="biz-line"><span class="k">가격</span><span>{{PRICE_BASIC}}원 · 프리미엄 운세 분석·2인 정밀 궁합은 맞춤 구성 후 상담 시 안내 (모두 부가세 포함) · 1회 결제 · 발송 24시간 이내</span></p>' +
          '<p class="biz-line"><span class="k">주문</span><span>카카오톡 채널 <b>대운박사</b> (pf.kakao.com/_FTqDX)</span></p>' +
        "</div>" +
        '<p class="publisher">이 리포트는 대운박사(운영: 대운컴퍼니)가 발행합니다.</p>' +
        "<h4>계산 기준</h4>" +
        "<ul>" +
          "<li>· 양력 생년월일 기준, 출생 시각은 한국 표준시(KST, UTC+9)</li>" +
          "<li>· 년주는 입춘, 월주는 12절(節) 절입 시각으로 나눕니다</li>" +
          "<li>· 일주는 조자시 적용 — 23시 이후 출생은 다음 날 일주</li>" +
          "<li>· 1987~1988년 서머타임 기간은 별도 보정하지 않습니다</li>" +
          "<li>· 입력값은 서버로 전송되지 않고 브라우저에서만 계산됩니다</li>" +
        "</ul>" +
        '<p class="disc">이 리포트는 명리 해석을 바탕으로 한 참고용 콘텐츠입니다. 투자·금전 결정의 근거로 삼기보다, 한 해의 습관을 점검하는 데 쓰세요.</p>' +
        '<p style="margin-top:14px;color:#A9A49A">© 2027 財物運 · 대운박사 (대운컴퍼니) · Manseiryek Report</p>' +
      "</div></footer>" +

      "</article>";
  }

  /* ---------------- 레이더 차트 ---------------- */
  function radarSVG(counts, pct) {
    var cx = 160, cy = 148, R = 96;
    var els = SAJU.ELEMENTS;
    var angles = [-90, -18, 54, 126, 198].map(function (a) { return (a * Math.PI) / 180; });
    var maxPct = Math.max.apply(null, els.map(function (e) { return pct[e]; })) || 1;

    function pt(i, f) {
      return [cx + Math.cos(angles[i]) * R * f, cy + Math.sin(angles[i]) * R * f];
    }
    function poly(f) {
      var p = [];
      for (var i = 0; i < 5; i++) { var q = pt(i, f); p.push(q[0].toFixed(1) + "," + q[1].toFixed(1)); }
      return p.join(" ");
    }

    var out = '<svg class="radar-svg" viewBox="0 0 320 300" role="img" aria-label="오행 분포 레이더 차트">';
    out += '<defs><linearGradient id="radarFill" x1="0" y1="0" x2="0.4" y2="1">' +
      '<stop offset="0" stop-color="#C8A96A" stop-opacity="0.34"/>' +
      '<stop offset="1" stop-color="#C8A96A" stop-opacity="0.07"/></linearGradient></defs>';
    [0.25, 0.5, 0.75, 1].forEach(function (f) {
      out += '<polygon points="' + poly(f) + '" fill="none" stroke="#DED6C5" stroke-width="0.8"' + (f === 1 ? "" : ' stroke-dasharray="2 3"') + "/>";
    });
    for (var i = 0; i < 5; i++) {
      var q = pt(i, 1);
      out += '<line x1="' + cx + '" y1="' + cy + '" x2="' + q[0].toFixed(1) + '" y2="' + q[1].toFixed(1) + '" stroke="#DED6C5" stroke-width="0.8"/>';
    }
    var dpts = els.map(function (e, k) {
      var f = Math.max(0.06, pct[e] / maxPct);
      var q = pt(k, f);
      return q[0].toFixed(1) + "," + q[1].toFixed(1);
    });
    out += '<polygon points="' + dpts.join(" ") + '" fill="url(#radarFill)" stroke="#B99349" stroke-width="1.4" stroke-linejoin="round"/>';
    els.forEach(function (e, k) {
      var f = Math.max(0.06, pct[e] / maxPct);
      var q = pt(k, f);
      out += '<circle cx="' + q[0].toFixed(1) + '" cy="' + q[1].toFixed(1) + '" r="2.6" fill="#B99349"/>';
      var lp = pt(k, 1.24);
      var anchor = Math.abs(lp[0] - cx) < 6 ? "middle" : lp[0] > cx ? "start" : "end";
      out += '<text x="' + lp[0].toFixed(1) + '" y="' + (lp[1] + 4).toFixed(1) + '" text-anchor="' + anchor +
        '" font-family="Noto Serif KR, serif" font-size="12" fill="' + elColor(e) + '">' + SAJU.EL_HANJA[e] + "</text>";
      out += '<text x="' + lp[0].toFixed(1) + '" y="' + (lp[1] + 17).toFixed(1) + '" text-anchor="' + anchor +
        '" font-size="9.5" fill="#8A8578">' + pct[e] + "%</text>";
    });
    out += "</svg>";
    return out;
  }

  /* ---------------- 공유 텍스트 ---------------- */
  function shareText() {
    var r = state.data, it = state.it;
    if (!r) return "";
    var base = (location.origin || "") + (location.pathname || "");
    return [
      "2027 정미년 · " + (it.cat ? it.cat.shareTitle : "내 사주"),
      it.stem.name + "(" + it.stem.hanja + ") 일간 · " + (it.cat ? it.cat.short : "") + " " + it.score + "/100",
      "키워드 : " + it.keywords.join(" · "),
      '"' + it.head + '"',
      "",
      "1분 무료 사주 → " + base
    ].join("\n");
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.cssText = "position:fixed;left:-9999px;top:0;opacity:0";
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand("copy");
        document.body.removeChild(ta);
        ok ? resolve() : reject(new Error("copy failed"));
      } catch (e) { reject(e); }
    });
  }

  /* ---------------- 모달 ---------------- */
  var lastFocus = null;
  function openModal() {
    lastFocus = document.activeElement;
    modal.classList.add("is-open");
    document.body.style.overflow = "hidden";
    var btn = $(".modal-x", modal);
    if (btn) btn.focus();
  }
  function closeModal() {
    modal.classList.remove("is-open");
    document.body.style.overflow = "";
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  modal.addEventListener("click", function (e) {
    if (e.target.hasAttribute("data-close")) closeModal();
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && modal.classList.contains("is-open")) closeModal();
    if (e.key === "Tab" && modal.classList.contains("is-open")) {
      var f = $$("button, a[href], input, [tabindex]:not([tabindex='-1'])", modal).filter(function (n) { return n.offsetParent !== null; });
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });

  /* ---------------- 주문 (카톡 채널) ---------------- */
  var guideKey = "basic";

  function openGuide(key) {
    var p = PRODUCTS[key] || PRODUCTS["basic"];
    guideKey = key;
    $("#order-title").textContent = p.short + " 신청";
    $("#m-name").textContent = p.spec;
    $("#m-vol").textContent = p.vol;
    $("#m-price").textContent = p.price;
    var extra = $("#m-extra");
    if (extra && p.extra) extra.innerHTML = '<span aria-hidden="true">🔒</span> ' + p.extra;
    var totalLabel = $("#m-total-label");
    if (totalLabel) totalLabel.textContent = p.totalLabel || "결제 금액 (부가세 포함)";
    var totalBox = $("#m-total");
    if (totalBox) totalBox.classList.toggle("m-total--consult", !!p.totalLabel);
    var cta = $("#order-cta");
    var st = $("#order-status");
    if (st) st.hidden = true;
    if (ORDER_LIVE) {
      cta.setAttribute("href", ORDER_LINK);
      cta.hidden = false;
    } else {
      cta.hidden = true;
      if (st) {
        st.hidden = false;
        st.textContent = "주문 링크가 아직 연결되지 않았습니다. 카카오톡 채널 대운박사로 문의해 주시면 안내드립니다.";
      }
    }
    openModal();
  }

  /* 카톡 버튼은 <a target="_blank"> 라서 새 창이 그대로 열린다.
     링크가 없거나 팝업이 막히면 안내 시트로 대신한다. */
  function bindOrderLinks() {
    $$("[data-order]").forEach(function (a) {
      if (a.__bound) return;
      a.__bound = true;
      a.addEventListener("click", function (e) {
        if (!ORDER_LIVE) {
          e.preventDefault();
          openGuide(a.getAttribute("data-order"));
          return;
        }
        toast("카톡 채널 '대운박사'가 새 창으로 열립니다 · 생년월일시·성함만 보내면 접수 완료");
      });
    });
    $$("[data-guide]").forEach(function (b) {
      if (b.__bound) return;
      b.__bound = true;
      b.addEventListener("click", function () { openGuide(b.getAttribute("data-guide")); });
    });
  }

  var orderCta = $("#order-cta");
  if (orderCta) orderCta.addEventListener("click", function (e) {
    if (!ORDER_LIVE) {
      e.preventDefault();
      var st = $("#order-status");
      st.hidden = false;
      st.textContent = "주문 링크가 아직 연결되지 않았습니다. 카카오톡 채널 대운박사로 문의해 주시면 결제 방법과 받으실 이메일을 확인해 보내드립니다.";
      toast("신청·문의: 카카오톡 채널 대운박사");
      return;
    }
    toast(PRODUCTS[guideKey].short + " · 카톡 채널로 이동합니다");
  });

  bindOrderLinks();

  var scrollBound = false;

  /* ---------------- 리포트 이벤트 ---------------- */
  function bindReport() {
    bindOrderLinks();
    var copyBtn = $("#copy-btn");
    if (copyBtn) copyBtn.addEventListener("click", function () {
      var t = shareText();
      copyText(t).then(function () {
        toast("결과 요약을 복사했어요. 붙여넣기만 하면 됩니다.");
        copyBtn.textContent = "복사됨 ✓";
        setTimeout(function () { copyBtn.textContent = "내 결과 요약 복사해서 공유하기"; }, 2400);
      }).catch(function () {
        var pv = $("#copy-preview");
        pv.style.userSelect = "text";
        pv.style.background = "#fff";
        pv.style.border = "1px solid rgba(20,22,26,.25)";
        toast("자동 복사가 막혀 있어요. 아래 문장을 길게 눌러 복사해 주세요.");
      });
    });
    var again = $("#again-btn");
    if (again) again.addEventListener("click", backToInput);

    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) en.target.classList.add("is-in");
        });
      }, { rootMargin: "0px 0px -8% 0px", threshold: 0.12 });
      $$(".reveal").forEach(function (n) { io.observe(n); });
    } else {
      $$(".reveal").forEach(function (n) { n.classList.add("is-in"); });
    }

    if (!scrollBound) { scrollBound = true; window.addEventListener("scroll", onScroll, { passive: true }); }
    onScroll();
  }

  function onScroll() {
    if (!screenReport.classList.contains("is-active")) return;
    var lock = $("#lock-section");
    if (!lock) return;
    var r = lock.getBoundingClientRect();
    var prod = $(".prod-card");
    var cta = $(".lock-cta .btn");
    var prodInView = prod && prod.getBoundingClientRect().top < window.innerHeight * 0.85;
    var ctaInView = cta && cta.getBoundingClientRect().top < window.innerHeight - 90;
    var show = r.top < window.innerHeight * 0.85 && !prodInView && !ctaInView;
    sticky.classList.toggle("is-on", show);
  }

  /* ---------------- 초기 ---------------- */
  window.__saju = { compute: SAJU.compute, interpret: SAJU.interpret, selfTest: SAJU.selfTest, state: state, applyCategory: applyCategory, getCategory: getCategory };
})();
