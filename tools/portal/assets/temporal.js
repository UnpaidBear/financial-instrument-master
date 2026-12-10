import { evaluateQuery } from "./engines/temporal-engine.mjs";

const temporalUrl = new URL("../data/", import.meta.url).href;
const [scenarioDoc, rulesDoc] = await Promise.all([
  fetch(temporalUrl + "temporal-resolution-scenarios.json").then((r) => r.json()),
  fetch(temporalUrl + "temporal-rules.json").then((r) => r.json()),
]);

const scenarioSelect = document.querySelector("#temporal-scenario");
const querySelect = document.querySelector("#temporal-query");
const businessInput = document.querySelector("#temporal-business-time");
const granularitySelect = document.querySelector("#temporal-granularity");
const knownInput = document.querySelector("#temporal-known-at");
const output = document.querySelector("#temporal-output");
const timeline = document.querySelector("#temporal-timeline");

if (scenarioSelect) {
  scenarioDoc.scenarios.forEach((s) => {
    const opt = document.createElement("option");
    opt.value = s.id;
    opt.textContent = s.id + " · " + s.title;
    scenarioSelect.appendChild(opt);
  });
  scenarioSelect.addEventListener("change", loadTemporalScenario);
  querySelect.addEventListener("change", loadTemporalQuery);
  document.querySelector("#temporal-run").addEventListener("click", runTemporalQuery);
  loadTemporalScenario();
}

function loadTemporalScenario() {
  const s = scenarioDoc.scenarios.find((x) => x.id === scenarioSelect.value);
  querySelect.replaceChildren();
  if (!s) return;
  s.queries.forEach((q) => {
    const opt = document.createElement("option");
    opt.value = q.id;
    opt.textContent = q.id + " · " + q.queryType;
    querySelect.appendChild(opt);
  });
  loadTemporalQuery();
}

function loadTemporalQuery() {
  const s = scenarioDoc.scenarios.find((x) => x.id === scenarioSelect.value);
  const q = s?.queries.find((x) => x.id === querySelect.value);
  if (!q) return;
  businessInput.value = q.businessTime === null ? "" : (q.businessTime || "");
  granularitySelect.value = q.businessTimeGranularity || s.fixture.defaultGranularity || "DATE";
  knownInput.value = q.knownAt || "";
  renderTemporalContext(s, q);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function runTemporalQuery() {
  const s = scenarioDoc.scenarios.find((x) => x.id === scenarioSelect.value);
  const original = s?.queries.find((x) => x.id === querySelect.value);
  if (!s || !original) return;
  const q = {
    ...original,
    businessTime: businessInput.value === "" ? null : businessInput.value,
    businessTimeGranularity: granularitySelect.value,
    knownAt: knownInput.value || null,
  };
  const response = evaluateQuery(s.fixture, q);
  const appliedRules = (s.temporalRuleIds || []).filter((id) => rulesDoc.rules.some((r) => r.id === id));
  output.innerHTML =
    '<article class="result-panel"><h3>Query outcome</h3><dl><dt>Outcome</dt><dd><strong>' + escapeHtml(response.outcome) +
    '</strong></dd><dt>Values</dt><dd>' + escapeHtml(response.values.join(", ") || "None") +
    '</dd><dt>Identities</dt><dd>' + escapeHtml(response.identities.join(", ") || "None") +
    '</dd><dt>Integrity violations</dt><dd>' + escapeHtml(response.integrityViolations.join(", ") || "None") +
    '</dd><dt>Temporal rules</dt><dd>' + escapeHtml(appliedRules.join(", ") || "None") + '</dd></dl></article>' +
    '<article class="result-panel"><h3>Request JSON</h3><pre>' + escapeHtml(JSON.stringify(q, null, 2)) + '</pre></article>' +
    '<article class="result-panel"><h3>Response JSON</h3><pre>' + escapeHtml(JSON.stringify(response, null, 2)) + '</pre></article>' +
    '<article class="result-panel"><h3>Visible records</h3><pre>' + escapeHtml(JSON.stringify(
      s.fixture.records.filter((r) => response.recordIds.includes(r.id)), null, 2
    )) + '</pre></article>';
  renderTimeline(s.fixture);
}

function renderTemporalContext(s, q) {
  output.innerHTML = '<article class="result-panel"><h3>Selected temporal query</h3><p>' + escapeHtml(s.narrative) +
    '</p><p>Business effective time and system knowledge time are independent controls. This engine never converts a date to a timestamp.</p></article>';
  timeline.replaceChildren();
}

function renderTimeline(fixture) {
  const records = fixture.records.filter((r) =>
    r.validFrom || r.validTo || r.recordedFrom || r.recordedTo
  ).slice(0, 12);
  if (!records.length) {
    timeline.innerHTML = '<p class="notice">No visible temporal intervals are present in this fixture.</p>';
    return;
  }
  const allDates = [];
  records.forEach((r) => [r.validFrom, r.validTo, r.recordedFrom, r.recordedTo].forEach((v) => {
    if (v) allDates.push(v.slice(0, 10));
  }));
  const unique = [...new Set(allDates)].sort();
  const min = unique[0] ? Date.parse(unique[0] + "T00:00:00Z") : 0;
  const max = unique[unique.length - 1] ? Date.parse(unique[unique.length - 1] + "T00:00:00Z") : min + 86400000;
  const span = Math.max(max - min, 86400000);
  const x = (d) => 220 + ((Date.parse(d.slice(0, 10) + "T00:00:00Z") - min) / span) * 680;
  let svg = '<svg viewBox="0 0 940 ' + (52 + records.length * 54) + '" role="img" aria-label="Business validity and recorded validity timeline">';
  svg += '<line x1="220" y1="20" x2="900" y2="20" stroke="#94a3b8"/>';
  records.forEach((r, i) => {
    const y = 42 + i * 54;
    svg += '<text x="8" y="' + (y + 10) + '" font-size="12" fill="#10243e">' + escapeHtml(r.id) + '</text>';
    if (r.validFrom) svg += '<line x1="' + x(r.validFrom) + '" y1="' + y + '" x2="' + (r.validTo ? x(r.validTo) : 900) + '" y2="' + y + '" stroke="#2563eb" stroke-width="8"/>';
    if (r.recordedFrom) svg += '<line x1="' + x(r.recordedFrom) + '" y1="' + (y + 18) + '" x2="' + (r.recordedTo ? x(r.recordedTo) : 900) + '" y2="' + (y + 18) + '" stroke="#64748b" stroke-width="5"/>';
  });
  svg += '<text x="220" y="' + (42 + records.length * 54) + '" font-size="12" fill="#2563eb">Business validity</text>';
  svg += '<text x="450" y="' + (42 + records.length * 54) + '" font-size="12" fill="#64748b">Recorded validity</text></svg>';
  timeline.innerHTML = svg;
}
