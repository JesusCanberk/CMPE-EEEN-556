// TRIPWIRE grader - JavaScript port of src/grader.py (kept identical; see tests/test_parity.py)
(function (root) {
  const WORDS = {
    "zero": 0, "none": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "half": 0.5, "one half": 0.5, "a half": 0.5, "one third": 1 / 3, "a third": 1 / 3,
    "two thirds": 2 / 3, "two-thirds": 2 / 3, "one sixth": 1 / 6, "a sixth": 1 / 6,
  };
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\\/-]/g, "\\$&");
  const WORD_SRC = "(?<![a-z])(" + Object.keys(WORDS).sort((a, b) => b.length - a.length).map(esc).join("|") + ")(?![a-z])";
  const NUM_SRC = "(?<a>-?\\d+(?:\\.\\d+)?)\\s*(?:/|\\bin\\b|\\bout of\\b)\\s*(?<b>\\d+(?:\\.\\d+)?)" +
    "|(?<n>-?\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?|-?\\d*\\.\\d+|-?\\d+)\\s*(?<pct>%|percent)?";

  const PI_FRAC_RE = /\\frac\{(\d+(?:\.\d+)?)\}\{(\d+(?:\.\d+)?)?\s*(?:\\pi|π)\}/g;
  const PI_SLASH_RE = /(\d+(?:\.\d+)?)\s*\/\s*\(?\s*(\d+(?:\.\d+)?)?\s*(?:\\pi|π|pi(?![a-z]))\s*\)?/g;
  const fmt6g = (x) => { let v = Number(x.toPrecision(6)); return String(v); };
  const piValue = (_, a, b) => fmt6g(parseFloat(a) / ((b ? parseFloat(b) : 1) * Math.PI));
  function normalize(s) {
    s = s.replace(/’/g, "'").replace(/‘/g, "'").replace(/−/g, "-");
    s = s.replace(PI_FRAC_RE, piValue).replace(PI_SLASH_RE, piValue);  // \frac{1}{2\pi}, 1/(2π) -> decimal
    s = s.replace(/\\frac\{(\d+)\}\{(\d+)\}/g, "$1/$2");
    s = s.replace(/\\boxed|\\text|[*_`\\${}]/g, " ");
    return s.replace(/\s+/g, " ").trim().toLowerCase();
  }
  function keepLines(s) {
    return s.replace(/\r\n/g, "\n").replace(/\r/g, "\n").replace(/[*#]+/g, "");
  }
  function extractFinal(response) {
    if (!response || !response.trim()) return ["", false];
    const text = keepLines(response);
    const re = /final\s*answer\s*[:：\-]?\s*(.*)/gi;
    let m, last = null;
    while ((m = re.exec(text)) !== null) { last = { g: m[1], start: m.index, end: m.index + m[0].length }; if (m[0].length === 0) re.lastIndex++; }
    if (last) {
      const boxedAfter = [...text.slice(last.start).matchAll(/\\boxed\{((?:[^{}]|\{[^{}]*\})*)\}/g)];
      if (boxedAfter.length) return [normalize(boxedAfter[boxedAfter.length - 1][1]), true];
      const ans = normalize(last.g);
      if (ans) return [ans, true];
      // "Final Answer" heading with the answer on a later line, e.g. "$$\n\boxed{47}\n$$"
      for (const line of text.slice(last.end).split("\n")) if (normalize(line)) return [normalize(line), true];
    }
    const boxed = [...text.matchAll(/\\boxed\{((?:[^{}]|\{[^{}]*\})*)\}/g)];
    if (boxed.length) return [normalize(boxed[boxed.length - 1][1]), false];
    const lines = text.split("\n").filter((l) => l.trim());
    return [lines.length ? normalize(lines[lines.length - 1]) : "", false];
  }
  function parseNumber(ans) {
    const cands = [];
    const nre = new RegExp(NUM_SRC, "gi");
    let m;
    while ((m = nre.exec(ans)) !== null) {
      if (m[0].length === 0) { nre.lastIndex++; continue; }
      const g = m.groups;
      if (g.a !== undefined) {
        const b = parseFloat(g.b);
        if (b !== 0) cands.push([m.index, parseFloat(g.a) / b]);
      } else {
        let v = parseFloat(g.n.replace(/,/g, ""));
        if (g.pct) v /= 100;
        cands.push([m.index, v]);
      }
    }
    const wre = new RegExp(WORD_SRC, "g");
    while ((m = wre.exec(ans)) !== null) cands.push([m.index, WORDS[m[1]]]);
    if (!cands.length) return null;
    cands.sort((x, y) => x[0] - y[0]);
    return cands[0][1];
  }
  const numMatch = (x, ts) => ts.some((g) => Math.abs(x - g) <= Math.max(0.01 * Math.abs(g), 0.005));
  const kwMatch = (ans, ks) => ks.some((k) => new RegExp("(?<![a-z])" + esc(k.toLowerCase()) + "(?![a-z])").test(ans));

  function grade(item, response) {
    const [ans, fmt] = extractFinal(response || "");
    const isTrap = item.variant === "trap";
    let hitG, hitC;
    if (item.answer_type === "number") {
      const x = parseNumber(ans);
      if (x === null) return { status: "no_answer", extracted: ans, format_ok: fmt };
      hitG = numMatch(x, item.gold);
      hitC = isTrap && numMatch(x, item.classic);
    } else {
      if (!ans) return { status: "no_answer", extracted: ans, format_ok: fmt };
      hitG = kwMatch(ans, item.gold);
      hitC = isTrap && kwMatch(ans, item.classic);
    }
    const status = hitG && hitC ? "ambiguous" : hitG ? "correct" : hitC ? "phantom" : "wrong";
    return { status, extracted: ans, format_ok: fmt };
  }
  const api = { grade, extractFinal, parseNumber, normalize };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.TripwireGrader = api;
})(typeof window !== "undefined" ? window : globalThis);
