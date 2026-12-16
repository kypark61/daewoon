/* ============================================================
   만세력 계산 엔진 (외부 요청 없음)
   - 년주: 입춘 기준 / 월주: 12절(節) 절입 시각 기준 / 일주: 율리우스일
   - 시주: 12시진, 조자시(23시 이후 다음 날 일주) 적용
   - 24절기 절입 시각은 jeolgi.js 테이블(천문 계산) 사용
   ============================================================ */
var SAJU = (function () {
  "use strict";

  var ELEMENTS = ["목", "화", "토", "금", "수"];

  var STEMS = [
    { h: "甲", k: "갑", el: "목", yang: true },
    { h: "乙", k: "을", el: "목", yang: false },
    { h: "丙", k: "병", el: "화", yang: true },
    { h: "丁", k: "정", el: "화", yang: false },
    { h: "戊", k: "무", el: "토", yang: true },
    { h: "己", k: "기", el: "토", yang: false },
    { h: "庚", k: "경", el: "금", yang: true },
    { h: "辛", k: "신", el: "금", yang: false },
    { h: "壬", k: "임", el: "수", yang: true },
    { h: "癸", k: "계", el: "수", yang: false }
  ];

  var BRANCHES = [
    { h: "子", k: "자", el: "수", animal: "쥐", hidden: "癸", label: "자시", yang: true },
    { h: "丑", k: "축", el: "토", animal: "소", hidden: "己", label: "축시", yang: false },
    { h: "寅", k: "인", el: "목", animal: "호랑이", hidden: "甲", label: "인시", yang: true },
    { h: "卯", k: "묘", el: "목", animal: "토끼", hidden: "乙", label: "묘시", yang: false },
    { h: "辰", k: "진", el: "토", animal: "용", hidden: "戊", label: "진시", yang: true },
    { h: "巳", k: "사", el: "화", animal: "뱀", hidden: "丙", label: "사시", yang: false },
    { h: "午", k: "오", el: "화", animal: "말", hidden: "丁", label: "오시", yang: true },
    { h: "未", k: "미", el: "토", animal: "양", hidden: "己", label: "미시", yang: false },
    { h: "申", k: "신", el: "금", animal: "원숭이", hidden: "庚", label: "신시", yang: true },
    { h: "酉", k: "유", el: "금", animal: "닭", hidden: "辛", label: "유시", yang: false },
    { h: "戌", k: "술", el: "토", animal: "개", hidden: "戊", label: "술시", yang: true },
    { h: "亥", k: "해", el: "수", animal: "돼지", hidden: "壬", label: "해시", yang: false }
  ];

  var GENERATE = { 목: "화", 화: "토", 토: "금", 금: "수", 수: "목" }; // 목생화
  var CONTROL = { 목: "토", 화: "금", 토: "수", 금: "목", 수: "화" };   // 목극토

  var EL_HANJA = { 목: "木", 화: "火", 토: "土", 금: "金", 수: "水" };
  var EL_COLOR = { 목: "#5F7F6A", 화: "#A8544A", 토: "#B08A4F", 금: "#9A9C97", 수: "#4C6472" };

  function mod(n, m) { return ((n % m) + m) % m; }

  function stemOf(i) { return STEMS[mod(i, 10)]; }
  function branchOf(i) { return BRANCHES[mod(i, 12)]; }

  /* 율리우스일 (정오 기준 정수) */
  function jdn(y, m, d) {
    var a = Math.floor((14 - m) / 12),
      yy = y + 4800 - a,
      mm = m + 12 * a - 3;
    return d + Math.floor((153 * mm + 2) / 5) + 365 * yy +
      Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400) - 32045;
  }

  /* 1월 1일 00:00 기준 경과 분 (해당 연도) */
  function minutesFromJan1(y, m, d, h, mi) {
    var start = jdn(y, 1, 1);
    return (jdn(y, m, d) - start) * 1440 + h * 60 + mi;
  }

  /* 12절 절입 시각(분) — 1월 1일 00:00 KST 기준 */
  function termsOfYear(year) {
    var idx = year - JEOLGI_FROM_YEAR;
    if (idx < 0 || (idx + 1) * 48 > JEOLGI_DATA.length) throw new Error("지원 범위를 벗어난 연도: " + year);
    var row = JEOLGI_DATA.substr(idx * 48, 48), out = [];
    for (var i = 0; i < 12; i++) {
      out.push({ minutes: parseInt(row.substr(i * 4, 4), 36), branch: (i + 1) % 12, i: i });
    }
    return out;
  }

  var TERM_NAMES = ["소한", "입춘", "경칩", "청명", "입하", "망종", "소서", "입추", "백로", "한로", "입동", "대설"];

  /* 십신(十神) */
  function tenGod(dayStemIdx, otherStemIdx) {
    var me = STEMS[dayStemIdx], other = STEMS[otherStemIdx];
    var same = me.yang === other.yang;
    if (me.el === other.el) return same ? "비견" : "겁재";
    if (GENERATE[me.el] === other.el) return same ? "식신" : "상관";
    if (CONTROL[me.el] === other.el) return same ? "편재" : "정재";
    if (CONTROL[other.el] === me.el) return same ? "편관" : "정관";
    return same ? "편인" : "정인";
  }

  function groupOf(tg) { return COPY.tenGodGroup[tg]; }

  /* 사주 네 기둥 계산 */
  function compute(input) {
    var y = input.year, m = input.month, d = input.day;
    var hasTime = !input.unknownTime && input.hour !== null && input.hour !== undefined;
    var h = hasTime ? input.hour : 12;
    var mi = hasTime ? (input.minute || 0) : 0;

    /* ---- 일주 ---- */
    var dayJdn = jdn(y, m, d);
    var joJaSi = hasTime && h >= 23;           // 조자시: 23시부터 다음 날 일주
    if (joJaSi) dayJdn += 1;
    var dayIdx = mod(dayJdn + 49, 60);
    var dayStemIdx = dayIdx % 10, dayBranchIdx = dayIdx % 12;

    /* ---- 년주·월주 ---- */
    var bk = minutesFromJan1(y, m, d, h, mi);   // 1월 1일 00:00 기준 분
    var terms = termsOfYear(y);
    var tIdx = -1;
    for (var i = 0; i < 12; i++) if (bk >= terms[i].minutes) tIdx = i;

    var monthBranchIdx, solarYear;
    if (tIdx === -1) { monthBranchIdx = 0; solarYear = y - 1; }        // 소한 이전 = 전년 자월
    else { monthBranchIdx = (tIdx + 1) % 12; solarYear = tIdx >= 1 ? y : y - 1; }

    var yearIdx = mod(solarYear - 4, 60);
    var yearStemIdx = yearIdx % 10, yearBranchIdx = yearIdx % 12;
    var monthStep = mod(monthBranchIdx - 2, 12);
    var monthStemIdx = mod(2 * yearStemIdx + 2 + monthStep, 10);

    /* ---- 시주 ---- */
    var hourStemIdx = null, hourBranchIdx = null;
    if (hasTime) {
      hourBranchIdx = Math.floor(mod(h + 1, 24) / 2);
      hourStemIdx = mod(2 * (dayStemIdx % 5) + hourBranchIdx, 10);
    }

    /* ---- 오행 분포 (천간 4 + 지지 본기 4) ---- */
    var counts = { 목: 0, 화: 0, 토: 0, 금: 0, 수: 0 };
    var chars = [];
    function push(stemIdx, branchIdx, pos) {
      var s = stemOf(stemIdx), b = branchOf(branchIdx);
      counts[s.el]++; counts[b.el]++;
      chars.push({ pos: pos, stem: s, branch: b });
    }
    push(yearStemIdx, yearBranchIdx, "년");
    push(monthStemIdx, monthBranchIdx, "월");
    push(dayStemIdx, dayBranchIdx, "일");
    if (hasTime) push(hourStemIdx, hourBranchIdx, "시");

    var total = hasTime ? 8 : 6;
    var dayEl = STEMS[dayStemIdx].el;

    /* ---- 십신 배치 ---- */
    var tg = {
      year: { gan: tenGod(dayStemIdx, yearStemIdx), zhi: tenGod(dayStemIdx, STEMS.findIndex(function (x) { return x.h === BRANCHES[yearBranchIdx].hidden; })) },
      month: { gan: tenGod(dayStemIdx, monthStemIdx), zhi: tenGod(dayStemIdx, STEMS.findIndex(function (x) { return x.h === BRANCHES[monthBranchIdx].hidden; })) },
      day: { gan: null, zhi: tenGod(dayStemIdx, STEMS.findIndex(function (x) { return x.h === BRANCHES[dayBranchIdx].hidden; })) },
      hour: hasTime ? { gan: tenGod(dayStemIdx, hourStemIdx), zhi: tenGod(dayStemIdx, STEMS.findIndex(function (x) { return x.h === BRANCHES[hourBranchIdx].hidden; })) } : null
    };

    /* ---- 십신 그룹 카운트 ---- */
    var gc = { 비겁: 0, 식상: 0, 재성: 0, 관성: 0, 인성: 0 };
    ["year", "month", "day", "hour"].forEach(function (p) {
      if (!tg[p]) return;
      if (tg[p].gan) gc[groupOf(tg[p].gan)]++;
      gc[groupOf(tg[p].zhi)]++;
    });

    /* ---- 2027 정미년 ---- */
    var y2027 = { stemIdx: 3, branchIdx: 7 }; // 정미
    var yTG = { gan: tenGod(dayStemIdx, y2027.stemIdx), zhi: tenGod(dayStemIdx, 5) }; // 未 본기 기토(己)
    yTG.ganGroup = groupOf(yTG.gan); yTG.zhiGroup = groupOf(yTG.zhi);

    /* ---- 재물 지수 ---- */
    var tgScore = { 재성: 14, 식상: 10, 관성: 4, 인성: 2, 비겁: -7 };
    var structural = 60 + gc["재성"] * 5 + gc["식상"] * 4 + gc["관성"] * 2 - gc["비겁"] * 3 - gc["인성"] * 1;
    var yearBoost = tgScore[yTG.ganGroup] * 0.6 + tgScore[yTG.zhiGroup] * 0.35;
    var base = COPY.year2027[STEMS[dayStemIdx].h].base;
    var score = Math.round(0.55 * base + 0.45 * (structural + yearBoost));
    score = Math.max(48, Math.min(95, score));

    /* ---- 2027 월운 (12개월) ---- */
    var monthNames = ["1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월"];
    var months = monthNames.map(function (nm, i) {
      var bIdx = (i + 1) % 12;                    // 1월=축, 2월=인 ...
      var step = mod(bIdx - 2, 12);
      var sIdx = mod(2 * 3 + 2 + step, 10);       // 정미년 기준 월간
      var sTG = tenGod(dayStemIdx, sIdx);
      var bTG = tenGod(dayStemIdx, STEMS.findIndex(function (x) { return x.h === BRANCHES[bIdx].hidden; }));
      var sc = Math.round(58 + tgScore[groupOf(sTG)] + tgScore[groupOf(bTG)] * 0.55);
      sc = Math.max(42, Math.min(96, sc));
      return {
        name: nm, stemIdx: sIdx, branchIdx: bIdx,
        stem: STEMS[sIdx], branch: BRANCHES[bIdx],
        ganTG: sTG, zhiTG: bTG, score: sc
      };
    });

    /* ---- 희용신(간이 억부) ---- */
    var producer = Object.keys(GENERATE).find(function (k) { return GENERATE[k] === dayEl; });
    var output = GENERATE[dayEl], wealth = CONTROL[dayEl];
    var officer = Object.keys(CONTROL).find(function (k) { return CONTROL[k] === dayEl; });
    var support = counts[dayEl] + counts[producer];
    var drain = counts[output] + counts[wealth] + counts[officer];
    var strong = support > drain;
    var luckyEl;
    if (strong) {
      luckyEl = [output, wealth, officer].sort(function (a, b) {
        return counts[a] - counts[b] || ([output, wealth, officer].indexOf(a) - [output, wealth, officer].indexOf(b));
      })[0];
    } else {
      luckyEl = counts[producer] <= counts[dayEl] ? producer : dayEl;
    }

    /* ---- 오행 최다·최소 ---- */
    var sorted = ELEMENTS.slice().sort(function (a, b) { return counts[b] - counts[a]; });
    var strongest = sorted[0], weakest = sorted[4];

    return {
      input: {
        year: y, month: m, day: d,
        hour: hasTime ? h : null, minute: hasTime ? mi : 0,
        unknownTime: !hasTime, gender: input.gender, name: input.name || ""
      },
      hasTime: hasTime,
      pillars: {
        hour: hasTime ? { stem: STEMS[hourStemIdx], branch: BRANCHES[hourBranchIdx] } : null,
        day: { stem: STEMS[dayStemIdx], branch: BRANCHES[dayBranchIdx] },
        month: { stem: STEMS[monthStemIdx], branch: BRANCHES[monthBranchIdx] },
        year: { stem: STEMS[yearStemIdx], branch: BRANCHES[yearBranchIdx] }
      },
      idx: { hour: hasTime ? { s: hourStemIdx, b: hourBranchIdx } : null, day: { s: dayStemIdx, b: dayBranchIdx }, month: { s: monthStemIdx, b: monthBranchIdx }, year: { s: yearStemIdx, b: yearBranchIdx } },
      solarYear: solarYear,
      dayStemIdx: dayStemIdx,
      dayElement: dayEl,
      dayYang: STEMS[dayStemIdx].yang,
      counts: counts, total: total,
      tenGods: tg, groups: gc,
      year2027: yTG,
      score: score,
      months: months,
      luckyEl: luckyEl,
      strongest: strongest, weakest: weakest,
      elementPercent: ELEMENTS.reduce(function (o, e) { o[e] = Math.round(counts[e] / total * 1000) / 10; return o; }, {})
    };
  }

  /* ---- 해석 조립 (관심 분야 4종: wealth · career · love · health) ---- */
  var BR_YUKHAP = { 0: 1, 1: 0, 2: 11, 11: 2, 3: 10, 10: 3, 4: 9, 9: 4, 5: 8, 8: 5, 6: 7, 7: 6 };
  var BR_HAE = { 0: 7, 7: 0, 1: 6, 6: 1, 2: 5, 5: 2, 3: 4, 4: 3, 8: 11, 11: 8, 9: 10, 10: 9 };
  var BR_SANGHAP = [[8, 0, 4], [11, 3, 7], [2, 6, 10], [5, 9, 1]];
  var BR_HYUNG = {};
  [[0, 3], [1, 10], [10, 7], [1, 7], [2, 5], [5, 8], [2, 8]].forEach(function (p) {
    BR_HYUNG[p[0] + "-" + p[1]] = 1; BR_HYUNG[p[1] + "-" + p[0]] = 1;
  });

  function relPair(a, b) {
    if (a === b) return "복음";
    if (mod(a - b, 12) === 6) return "충";
    if (BR_YUKHAP[a] === b) return "육합";
    for (var i = 0; i < BR_SANGHAP.length; i++) {
      if (BR_SANGHAP[i].indexOf(a) >= 0 && BR_SANGHAP[i].indexOf(b) >= 0) return "반합";
    }
    if (BR_HYUNG[a + "-" + b]) return "형";
    if (BR_HAE[a] === b) return "해";
    return "무";
  }
  function relWord(rel) {
    return { 육합: "육합", 반합: "반합", 충: "충", 형: "형", 해: "해", 무: "직접 작용 없음", 복음: "같은 자리" }[rel] || rel;
  }
  function uniqList(arr) {
    var out = [], seen = {};
    arr.forEach(function (x) {
      x = String(x == null ? "" : x).trim();
      if (x && !seen[x]) { seen[x] = 1; out.push(x); }
    });
    return out;
  }
  function clampScore(v) { return Math.max(48, Math.min(95, Math.round(v))); }
  function hasBatchim(word) {
    var s = String(word || "");
    if (!s) return false;
    var code = s.charCodeAt(s.length - 1) - 0xAC00;
    return code >= 0 && code < 11172 && code % 28 !== 0;
  }
  function subjParticle(word) { return hasBatchim(word) ? "이" : "가"; }
  function monthSplit(months) {
    var asc = months.slice().sort(function (a, b) { return a.score - b.score; });
    var caution = asc.slice(0, 3).sort(function (a, b) { return a.branchIdx - b.branchIdx; });
    var best = months.slice().sort(function (a, b) { return b.score - a.score; }).slice(0, 3);
    return { caution: caution, best: best };
  }
  function monthLine(best) {
    return best.map(function (m) { return m.name; }).join(" · ");
  }

  /* 분야별 12개월 점수 — 원국·십신·오행·합충 데이터로 계산 (무작위 아님) */
  function buildMonths(r, category) {
    if (category === "wealth") return r.months.slice();
    var isF = r.input.gender === "f";
    var maps = {
      career: { 관성: 12, 인성: 9, 식상: 7, 재성: 5, 비겁: -5 },
      love: isF
        ? { 관성: 12, 재성: 7, 인성: 6, 식상: -3, 비겁: 1 }
        : { 재성: 12, 식상: 9, 관성: 3, 인성: 3, 비겁: -6 }
    };
    return r.months.map(function (m) {
      var sc;
      if (category === "career") {
        var mp = maps.career;
        sc = 60 + mp[groupOf(m.ganTG)] + mp[groupOf(m.zhiTG)] * 0.6;
        var relW = relPair(m.branchIdx, r.idx.month.b);
        if (relW === "육합") sc += 4; else if (relW === "반합") sc += 2;
        else if (relW === "충") sc -= 3;
      } else if (category === "love") {
        var ml = maps.love;
        sc = 60 + ml[groupOf(m.ganTG)] + ml[groupOf(m.zhiTG)] * 0.6;
        var relD = relPair(m.branchIdx, r.idx.day.b);
        sc += { 육합: 6, 반합: 3, 복음: 2, 무: 0, 해: -1, 형: -2, 충: -4 }[relD] || 0;
      } else {
        sc = 70;
        [m.stem.el, m.branch.el].forEach(function (e) {
          if (e === r.luckyEl) sc += 5;
          if (r.counts[e] === 0) sc += 4;
          else if (r.counts[e] >= 3) sc -= 6;
          if (e === r.strongest && r.counts[e] >= 3) sc -= 2;
          if (e === r.weakest) sc += 2;
        });
      }
      return {
        name: m.name, stemIdx: m.stemIdx, branchIdx: m.branchIdx,
        stem: m.stem, branch: m.branch, ganTG: m.ganTG, zhiTG: m.zhiTG,
        score: Math.max(42, Math.min(96, Math.round(sc)))
      };
    });
  }

  function interpret(r, category) {
    category = COPY.categories[category] ? category : "wealth";
    var stemH = STEMS[r.dayStemIdx].h;
    var y = COPY.year2027[stemH];
    var st = COPY.stems[stemH];
    var cat = COPY.categories[category];
    var g = r.groups;
    var yg = r.year2027.ganGroup, zg = r.year2027.zhiGroup;
    var base = y.base;
    var out = {
      category: category,
      cat: cat,
      stem: st,
      stemHanja: stemH,
      year: y,
      keywords: y.keywords.slice(),
      leak: y.leak.slice(),
      earn: y.earn.slice(),
      summary: y.summary,
      head: y.head,
      points: [],
      score: r.score,
      scoreLabel: COPY.scoreLabel(r.score),
      lucky: COPY.lucky[r.luckyEl],
      luckyEl: r.luckyEl,
      notes: []
    };

    /* 오행 편중·구조 코멘트 (모든 분야 공통 — 최대 3개) */
    var c = r.counts;
    var maxV = Math.max.apply(null, ELEMENTS.map(function (e) { return c[e]; }));
    var minV = Math.min.apply(null, ELEMENTS.map(function (e) { return c[e]; }));
    if (maxV - minV >= 3) out.notes.push(COPY.elementNotes[r.strongest + "과다"]);
    if (minV === 0) out.notes.push(COPY.elementNotes[r.weakest + "부족"]);
    if (r.groups["재성"] === 0) {
      out.notes.push("원국에 재성(財星)이 없습니다. 돈이 들어와도 남기는 힘이 약한 구조라, 통장을 나눠 두는 것만으로 결과가 달라집니다.");
    } else if (r.groups["재성"] >= 3) {
      out.notes.push("재성이 세 개 이상입니다. 돈을 다루는 감각이 이미 있으니, 관리 규칙만 붙이면 규모가 커집니다.");
    }
    if (r.groups["비겁"] >= 3) {
      out.notes.push("비겁이 강해 동업·지인 거래에서 몫이 흐려지기 쉽습니다. 지분과 정산을 먼저 적어 두세요.");
    }
    if (r.groups["인성"] >= 3) {
      out.notes.push("인성이 많아 공부·준비에 머물기 쉽습니다. 팔 수 있는 형태로 꺼내야 돈이 됩니다.");
    }
    if (!out.notes.length) {
      out.notes.push("다섯 기운이 비교적 고르게 놓였습니다. 어느 하나에 기대지 않고 균형으로 버는 구조가 맞습니다.");
    }
    out.notes = out.notes.slice(0, 3);

    var months, mc;

    if (category === "wealth") {
      months = r.months.slice();
      mc = monthSplit(months);
      out.points = [
        "2027 세운: 천간 丁 " + r.year2027.gan + " · 지지 未 " + r.year2027.zhi + " — " + COPY.tenGodDesc[r.year2027.gan] + " / " + COPY.tenGodDesc[r.year2027.zhi],
        "원국 재성 " + g.재성 + "개 · 식상 " + g.식상 + "개 — " + (g.재성 === 0 ? "재성이 없어 통장을 나눠 두는 것만으로 결과가 달라집니다." : g.재성 >= 3 ? "돈을 다루는 감각이 이미 있으니 관리 규칙만 붙이면 규모가 커집니다." : "번 만큼 남기는 구조를 만들면 한 해가 안정됩니다."),
        "기회의 달 " + monthLine(mc.best) + " · 조정의 달 " + monthLine(mc.caution) + " — 달별 점수와 처방은 15P 정밀 리포트에서 확인합니다."
      ];

    } else if (category === "career") {
      var ctGan = COPY.careerTG[r.year2027.gan] || COPY.careerTG[r.year2027.zhi];
      var ctZhi = COPY.careerTG[r.year2027.zhi] || ctGan;
      var mRel = relPair(r.idx.month.b, 7);
      var cr = COPY.careerRel[mRel] || COPY.careerRel["무"];
      var cMap = { 관성: 12, 인성: 9, 식상: 7, 재성: 5, 비겁: -5 };
      var cStructural = 58 + g.관성 * 5 + g.인성 * 4 + g.식상 * 4 + g.재성 * 2 - g.비겁 * 4;
      var cBoost = cMap[yg] * 0.75 + cMap[zg] * 0.5;
      var cScore = clampScore(0.4 * base + 0.6 * (cStructural + cBoost + cr.bonus));

      if (mRel === "충") out.head = "자리가 흔들릴 때, 이직의 문이 열리는 해";
      else if (yg === "관성" || zg === "관성") out.head = "책임과 자리가 한 단계 커지는 해";
      else if (yg === "인성" || zg === "인성") out.head = "문서와 자격이 힘을 발휘하는 해";
      else if (yg === "식상" || zg === "식상") out.head = "실력과 표현이 평가로 바뀌는 해";
      else if (yg === "재성" || zg === "재성") out.head = "성과가 보상으로 이어지는 해";
      else out.head = "동료와의 경쟁 속에서 내 자리를 다지는 해";

      out.keywords = uniqList([ctGan.kw, ctZhi.kw, cr.kw]).slice(0, 3);
      out.summary = "정미년의 정화(丁)는 당신에게 " + r.year2027.gan + " — " + ctGan.line + ". 미토(未)는 " + r.year2027.zhi + " — " + ctZhi.line + ". 원국에 관성 " + g.관성 + "개·인성 " + g.인성 + "개·식상 " + g.식상 + "개가 있어, " +
        (g.관성 >= 2 ? "조직의 틀 안에서 책임을 맡을 자리가 이미 마련되어 있습니다. " : g.관성 === 0 ? "직함과 책임을 스스로 만들어야 성과가 남습니다. " : "주어진 역할을 정확히 해내는 것이 먼저입니다. ") +
        "직장궁인 월지 " + r.pillars.month.branch.h + "(" + r.pillars.month.branch.k + ")" + subjParticle(r.pillars.month.branch.k) + " 정미년 未와 " + relWord(mRel) + " — " + cr.line + ".";

      var cLeak = [];
      if (mRel === "충") cLeak.push("자리 변동·조직 개편이 갑자기 찾아와 흔들릴 수 있다");
      if (mRel === "형" || mRel === "해") cLeak.push(cr.kw + " — 감정보다 사실로 말하고 글로 남긴다");
      if (g.관성 === 0) cLeak.push("직함·책임을 스스로 만들지 않으면 성과가 남지 않는다");
      if (g.인성 === 0) cLeak.push("자격·문서가 약해 실력이 증명되기 어렵다");
      if (g.식상 === 0) cLeak.push("산출물·보고가 적어 성과가 묻힌다");
      if (g.비겁 >= 3) cLeak.push("동료와 같은 자리를 두고 경쟁이 붙는다");
      out.leak = uniqList(cLeak.concat(ctGan.leak, ctZhi.leak)).slice(0, 3);

      var cEarn = [];
      if (mRel === "육합" || mRel === "반합") cEarn.push(cr.kw + " — 들어오는 제안은 조건을 문서로 확인하며 받아들인다");
      if (g.관성 >= 2) cEarn.push("조직의 규칙과 보고 체계를 내 편으로 만든다");
      if (g.인성 >= 2) cEarn.push("자격증·사내 교육·문서로 단가를 올린다");
      if (g.식상 >= 2) cEarn.push("성과를 수치와 산출물로 남겨 보여 준다");
      if (g.재성 >= 2) cEarn.push("성과를 보상·연봉 협상으로 연결한다");
      out.earn = uniqList(cEarn.concat(ctZhi.earn, ctGan.earn)).slice(0, 3);

      months = buildMonths(r, "career");
      mc = monthSplit(months);
      out.points = [
        "승진·이동: " + cr.point,
        "문서·자격: 인성 " + g.인성 + "개 — " + (g.인성 === 0 ? "자격증·사내 문서 이수로 실력을 증명할 무기를 먼저 만드세요." : g.인성 >= 3 ? "문서·자격이 넘치니 배운 것을 결과물로 꺼내야 평가가 따라옵니다." : "배운 것을 문서·보고서로 정리하면 평가가 따라옵니다."),
        "보상 타이밍: 기회의 달 " + monthLine(mc.best) + " · 조정의 달 " + monthLine(mc.caution) + " — 12개월 직장운은 15P 정밀 리포트에서 점수와 함께 봅니다."
      ];
      out.notes.unshift("직장·이직운 관점: 원국의 관성(조직·직함) " + g.관성 + "개, 인성(문서·자격) " + g.인성 + "개, 식상(실무·표현) " + g.식상 + "개이며, 직장궁인 월지 " + r.pillars.month.branch.h + "가 정미년 未와 " + relWord(mRel) + "입니다.");
      out.notes = out.notes.slice(0, 4);
      out.score = cScore;
      out.scoreLabel = COPY.scoreLabels.career(cScore);

    } else if (category === "love") {
      var isF = r.input.gender === "f";
      var spouseGroup = isF ? "관성" : "재성";
      var spouseName = isF ? "관성(官星)" : "재성(財星)";
      var spouseCount = g[spouseGroup];
      var rivalGroup = isF ? "식상" : "비겁";
      var dRel = relPair(r.idx.day.b, 7);
      var lr = COPY.loveRel[dRel] || COPY.loveRel["무"];
      var roleMap = COPY.loveRole[isF ? "female" : "male"];
      var roleGan = roleMap[yg] || "";
      var roleZhi = roleMap[zg] || "";
      var lMap = isF ? { 관성: 12, 재성: 7, 인성: 6, 식상: -3, 비겁: 1 } : { 재성: 12, 식상: 9, 관성: 3, 인성: 3, 비겁: -6 };
      var lScore = clampScore(0.35 * base + 0.65 * (56 + spouseCount * 6 + lMap[yg] * 0.75 + lMap[zg] * 0.5 + lr.bonus));

      if (dRel !== "무" && dRel !== "복음") out.head = lr.head;
      else if (yg === spouseGroup || zg === spouseGroup) out.head = "인연이 눈앞에 오는 해";
      else out.head = "내 속도대로 인연을 고르는 해";

      out.keywords = uniqList([
        lr.kw,
        isF ? "남편·연인" : "아내·연인",
        spouseCount >= 2 ? "인연 풍부" : spouseCount === 0 ? "인연 만들기" : "한 사람"
      ]).slice(0, 3);
      out.summary = "정미년의 정화(丁)는 당신에게 " + r.year2027.gan + " — " + roleGan + ". 미토(未)는 " + r.year2027.zhi + " — " + roleZhi + ". 배우자궁인 일지 " + r.pillars.day.branch.h + "(" + r.pillars.day.branch.k + ")" + subjParticle(r.pillars.day.branch.k) + " 정미년 未와 " + relWord(dRel) + " — " + lr.line + ". 원국에 " + spouseName + "이 " + spouseCount + "개" +
        (spouseCount === 0 ? "로 인연의 별이 비어 있어 내가 기준을 세워야 합니다." : spouseCount >= 3 ? "로 인연의 별이 여럿이라 선택을 신중히 해야 합니다." : " 있어 인연의 자리가 한 자리 제대로 들어와 있습니다.");

      var lLeak = [];
      if (g[rivalGroup] >= 3) lLeak.push(isF ? "식상이 강해 상대의 말이 콕콕 박혀 사이가 식을 수 있다" : "비겁이 강해 라이벌에게 마음이 뺏기기 쉬운 해");
      if (dRel === "충") lLeak.push("갑작스러운 다툼·이별 같은 변동이 올 수 있다");
      if (dRel === "형") lLeak.push("쌓아 둔 오해를 넘기면 나중에 크게 번진다");
      if (dRel === "해") lLeak.push("가까울수록 서운함이 커져 말이 날카로워진다");
      if (spouseCount === 0) lLeak.push("인연의 기준이 높아 눈으로만 확인하다 지나친다");
      if (spouseCount >= 3) lLeak.push("인연이 여럿 걸려 선택이 흐려질 수 있다");
      if (yg === rivalGroup || zg === rivalGroup) lLeak.push("2027년 " + (yg === rivalGroup ? "천간 " + r.year2027.gan : "지지 " + r.year2027.zhi) + "이 라이벌 기운이라 마음이 흔들리기 쉽다");
      out.leak = uniqList(lLeak.concat([
        lr.leak,
        "마음을 표현하지 않고 상대가 알아주기만 바라면 관계가 멈춘다",
        "상대의 기분을 살피느라 내 할 말을 미루다 쌓인다",
        "약속 시간과 연락 간격이 어긋나면 오해가 커진다"
      ])).slice(0, 3);

      out.earn = uniqList([
        lr.earn,
        isF ? (g.관성 >= 2 ? "책임을 행동으로 보여 주는 사람이 잘 맞는다" : "말보다 꾸준한 연락으로 신뢰를 쌓는 사람이 잘 맞는다")
            : (g.재성 >= 2 ? "현실을 함께 챙기는 사람이 잘 맞는다" : "표현을 아끼지 않고 마음을 말로 해 주는 사람이 잘 맞는다"),
        "희용신 " + r.luckyEl + "(" + EL_HANJA[r.luckyEl] + ") 기운을 채워 주는 사람이 오래 갑니다"
      ]).slice(0, 3);

      months = buildMonths(r, "love");
      mc = monthSplit(months);
      out.points = [
        "배우자궁(일지 " + r.pillars.day.branch.h + "): 2027 未와 " + relWord(dRel) + " — " + lr.line,
        "인연의 별(" + spouseName + ") " + spouseCount + "개: " + (spouseCount === 0 ? "원국에 없어 인연을 직접 고르고 챙겨야 합니다." : spouseCount >= 3 ? "여럿이라 한 사람을 정하는 기준이 중요합니다." : "한 자리 제대로 있어 2027년에 " + (yg === spouseGroup || zg === spouseGroup ? "그 별이 다시 들어옵니다." : "그 별을 지키는 것이 중요합니다.")),
        "인연 시기: 기회의 달 " + monthLine(mc.best) + " · 조정의 달 " + monthLine(mc.caution) + " — 12개월 흐름과 두 사람 궁합(합충·대운)은 2인 정밀 궁합 (120P+)에서 확인합니다."
      ];
      out.notes.unshift("연애·궁합운 관점: " + (isF ? "여성" : "남성") + " 사주의 인연 별은 " + spouseName + "이고 원국에 " + spouseCount + "개, 배우자궁은 일지 " + r.pillars.day.branch.h + "이며 정미년 未와 " + relWord(dRel) + " 관계입니다. 궁합은 두 사람 사주를 함께 놓고 봅니다.");
      out.notes = out.notes.slice(0, 4);
      out.score = lScore;
      out.scoreLabel = COPY.scoreLabels.love(lScore);

    } else { /* health — 건강·2027 총운 */
      var counts = r.counts, total = r.total;
      var avg = total / 5, dev = 0;
      ELEMENTS.forEach(function (e) { dev += Math.abs(counts[e] - avg); });
      var maxEl = r.strongest, minEl = r.weakest;
      var heMax = COPY.healthEl[maxEl], heMin = COPY.healthEl[minEl];
      var balanced = dev <= 1.6;
      var yBonus = 0;
      if (r.luckyEl === "화" || r.luckyEl === "토") yBonus += 4;
      if (counts.화 === 0) yBonus += 1;
      if (maxEl === "화" && counts.화 >= 3) yBonus -= 5;
      if (maxEl === "토" && counts.토 >= 3) yBonus -= 4;
      if (minEl === "화" || minEl === "토") yBonus += 3;
      var hScore = clampScore(0.45 * r.score + 0.55 * (94 - dev * 4.8 + yBonus));

      if (balanced) out.head = "다섯 기운이 고른 해 — 무리 없이 지나가는 2027";
      else if (maxEl === "화" && counts.화 >= 3) out.head = "열이 넘치는 해 — 식히는 것이 보약";
      else if (maxEl === "토" && counts.토 >= 3) out.head = "무거움이 쌓이는 해 — 가볍게 비우는 것이 보약";
      else if (minEl === "화" || minEl === "토") out.head = "비어 있던 기운을 2027이 채워 주는 해";
      else out.head = "빠진 기운을 채우는 만큼 편안한 해";

      out.keywords = [
        balanced ? "오행 균형" : maxEl + " 과다 주의",
        minEl + " 보강 · " + heMin.short,
        (r.luckyEl === "화" || r.luckyEl === "토") ? "2027 기운 보충" : "생활 리듬"
      ];
      out.summary = "원국 " + total + "자에서 " + maxEl + "(" + EL_HANJA[maxEl] + ")" + subjParticle(maxEl) + " " + counts[maxEl] + "개로 가장 강하고 " + minEl + "(" + EL_HANJA[minEl] + ")" + subjParticle(minEl) + " " + counts[minEl] + "개로 가장 얇습니다. 2027 정미년은 정화(丁)의 화(火)와 미토(未)의 토(土)가 더해지는 해라, " +
        (maxEl === "화" || maxEl === "토"
          ? "이미 강한 " + maxEl + " 기운이 더 커지지 않게 비우는 것이 먼저입니다. "
          : "2027의 화·토 기운이 내 원국의 " + (r.luckyEl === "화" || r.luckyEl === "토" ? "희용신을 채워 주어 회복이 빠릅니다. " : "균형을 어떻게 건드리는지 살펴야 합니다. ")) +
        "2027 총운 지수는 오행 균형과 세운을 함께 본 값입니다.";

      var overYear = (maxEl === "화" && counts.화 >= 3) || (maxEl === "토" && counts.토 >= 3);
      var yCaution = (maxEl === "화" && counts.화 >= 3)
        ? "2027 정화(丁)가 불을 더해 두근거림·불면·염증이 오기 쉬우니 늦은 카페인과 밤샘을 끊으세요."
        : (maxEl === "토" && counts.토 >= 3)
          ? "2027 미토(未)가 흙을 더해 소화·체중·무거움이 오기 쉬우니 저녁을 가볍게 하고 움직이세요."
          : (minEl === "화" && counts.화 === 0)
            ? "원국에 화가 없는데 2027 화 기운이 갑자기 들어와 적응이 필요하다"
            : "2027의 화·토 기운이 강한 달에 과로가 겹치기 쉽다";
      var hLeak = [yCaution, heMin.lack];
      if (!overYear) hLeak.push(heMax.excess);
      else hLeak.push("수면 7시간과 물 1.5L를 지키는 것만으로 2027의 과한 기운을 눌러 줍니다.");
      out.leak = uniqList(hLeak).slice(0, 3);
      out.earn = uniqList([
        heMin.care,
        heMax.care,
        "2027년에는 " + (r.luckyEl === "화" || r.luckyEl === "토"
          ? "희용신 " + r.luckyEl + " 기운이 들어오는 달에 회복이 빠릅니다. 그때 무리한 일정을 몰아 잡으세요."
          : "화·토 기운이 넘치는 달에는 일정을 10% 줄이고 잠을 먼저 챙기세요.")
      ]).slice(0, 3);

      months = buildMonths(r, "health");
      mc = monthSplit(months);
      out.points = [
        "강한 기운(" + maxEl + " " + counts[maxEl] + "개): " + heMax.excess,
        "얇은 기운(" + minEl + " " + counts[minEl] + "개): " + heMin.care,
        "2027 총운: 오행 균형·세운 합산 " + hScore + "점 — 기회의 달 " + monthLine(mc.best) + " · 조정의 달 " + monthLine(mc.caution) + ". 12개월 건강·총운은 15P 정밀 리포트에 담았습니다."
      ];
      out.notes.unshift("건강·2027 총운 관점: 원국 " + total + "자의 오행 분포는 목 " + counts.목 + "·화 " + counts.화 + "·토 " + counts.토 + "·금 " + counts.금 + "·수 " + counts.수 + "이며, 가장 강한 " + maxEl + "과 가장 얇은 " + minEl + "이 균형의 열쇠입니다.");
      out.notes = out.notes.slice(0, 4);
      out.score = hScore;
      out.scoreLabel = COPY.scoreLabels.health(hScore);
    }

    out.months = months;
    out.caution = mc.caution;
    out.best = mc.best;
    return out;
  }

  /* ---- 자체 검증 (개발용) ---- */
  function selfTest() {
    var cases = [
      { d: [1990, 6, 24], want: "경오 임오 경신" },
      { d: [2000, 1, 1], want: "기묘 병자 무오" },
      { d: [2024, 1, 1], want: "계묘 갑자 갑자" },
      { d: [2026, 12, 15], want: "병오 경자 계해" },
      { d: [1980, 6, 24], want: "경신 임오 무진" },
      { d: [1930, 1, 1], want: "기사 병자 신해" },
      { d: [1962, 6, 24], want: "임인 병오 계사" },
      { d: [1988, 12, 31], want: "무진 갑자 경신" },
      { d: [1990, 2, 5], want: "경오 무인 신축" },
      { d: [2027, 2, 3], want: "병오 신축 계축" }
    ];
    return cases.map(function (c) {
      var r = compute({ year: c.d[0], month: c.d[1], day: c.d[2], hour: 12, minute: 0, unknownTime: false, gender: "m", name: "" });
      var got = [r.pillars.year, r.pillars.month, r.pillars.day].map(function (p) { return p.stem.k + p.branch.k; }).join(" ");
      return { date: c.d.join("-"), want: c.want || "", got: got, ok: !c.want || got === c.want };
    });
  }

  return {
    compute: compute,
    interpret: interpret,
    tenGod: tenGod,
    selfTest: selfTest,
    termsOfYear: termsOfYear,
    TERM_NAMES: TERM_NAMES,
    STEMS: STEMS, BRANCHES: BRANCHES, ELEMENTS: ELEMENTS,
    EL_HANJA: EL_HANJA, EL_COLOR: EL_COLOR
  };
})();
