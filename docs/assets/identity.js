import {
  buildRegistry,
  resolve,
  sourceMappingsFromInputData,
  contractTermsFromInputData,
} from "./engines/identity-engine.mjs";

const dataUrl = new URL("../data/", import.meta.url).href;
const [scenarioDoc, schemesDoc, patternsDoc] = await Promise.all([
  fetch(dataUrl + "identity-resolution-scenarios.json").then((r) => r.json()),
  fetch(dataUrl + "identifier-schemes.json").then((r) => r.json()),
  fetch(dataUrl + "identification-patterns.json").then((r) => r.json()),
]);

const scenarioSelect = document.querySelector("#identity-scenario");
const targetSelect = document.querySelector("#identity-target");
const schemeSelect = document.querySelector("#identity-scheme");
const valueInput = document.querySelector("#identity-value");
const namespaceInput = document.querySelector("#identity-namespace");
const countryInput = document.querySelector("#identity-country");
const micInput = document.querySelector("#identity-mic");
const micKindSelect = document.querySelector("#identity-mic-kind");
const currencyInput = document.querySelector("#identity-currency");
const sourceInput = document.querySelector("#identity-source");
const businessInput = document.querySelector("#identity-business-time");
const knownInput = document.querySelector("#identity-known-at");
const entitledInput = document.querySelector("#identity-entitled");
const output = document.querySelector("#identity-output");

if (scenarioSelect) {
  scenarioDoc.scenarios.forEach((s) => {
    const opt = document.createElement("option");
    opt.value = s.id;
    opt.textContent = s.id + " · " + s.title;
    scenarioSelect.appendChild(opt);
  });
  schemesDoc.schemes.forEach((s) => {
    const opt = document.createElement("option");
    opt.value = s.id;
    opt.textContent = s.id + " · " + s.code;
    schemeSelect.appendChild(opt);
  });
  scenarioSelect.addEventListener("change", loadScenario);
  document.querySelector("#identity-run").addEventListener("click", runResolution);
  loadScenario();
}

function loadScenario() {
  const s = scenarioDoc.scenarios.find((x) => x.id === scenarioSelect.value);
  if (!s) return;
  const r = s.resolutionRequest || {};
  targetSelect.value = r.targetType || "INSTRUMENT";
  const identifier = (r.identifiers || [])[0] || {};
  schemeSelect.value = identifier.schemeId || schemesDoc.schemes[0].id;
  valueInput.value = identifier.value || "";
  namespaceInput.value = identifier.namespaceCode || "";
  sourceInput.value = identifier.sourceSystem || "";
  const context = r.context || {};
  countryInput.value = context.marketCountry || "";
  micInput.value = context.mic?.code || context.operatingMic || context.segmentMic || "";
  micKindSelect.value = context.mic?.kind || "UNSPECIFIED";
  currencyInput.value = context.tradingCurrency || "";
  const temporal = r.temporal || {};
  businessInput.value = temporal.businessEffective || "2026-01-15";
  knownInput.value = temporal.systemKnowledgeTimestamp ? temporal.systemKnowledgeTimestamp.slice(0, 16) : "";
  entitledInput.checked = true;
  renderNarrative(s);
}

function renderNarrative(s) {
  if (!output) return;
  output.innerHTML =
    '<article class="result-panel"><h3>Selected scenario</h3><p>' + escapeHtml(s.narrative) +
    '</p><p><strong>Expected in catalogue:</strong> ' + escapeHtml(s.expectedOutcome) +
    '<br><strong>Patterns:</strong> ' + escapeHtml((s.patternIds || []).join(", ") || "Not listed") + '</p></article>';
}

function restrictedScheme(schemeId) {
  const scheme = schemesDoc.schemes.find((x) => x.id === schemeId);
  return scheme?.licensing?.usageRestrictionCode === "RESTRICTED"
    || scheme?.licensing?.usageRestrictionCode === "REDISTRIBUTION_PROHIBITED";
}

function publicRequest(request) {
  const copy = JSON.parse(JSON.stringify(request));
  if (!entitledInput.checked) {
    copy.identifiers = (copy.identifiers || []).map((i) =>
      restrictedScheme(i.schemeId) ? { ...i, value: "[WITHHELD]" } : i
    );
  }
  return copy;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function runResolution() {
  const s = scenarioDoc.scenarios.find((x) => x.id === scenarioSelect.value);
  const selectedIdentifiers = [{ schemeId: schemeSelect.value, value: valueInput.value.trim() }];
  if (namespaceInput.value.trim()) selectedIdentifiers[0].namespaceCode = namespaceInput.value.trim();
  if (sourceInput.value.trim()) selectedIdentifiers[0].sourceSystem = sourceInput.value.trim();
  const request = {
    targetType: targetSelect.value,
    identifiers: selectedIdentifiers,
    context: {},
    temporal: {
      businessEffective: businessInput.value || "2026-01-15",
      businessTimeGranularity: "DATE",
    },
    lifecyclePolicy: "ACTIVE_ONLY",
  };
  if (countryInput.value.trim()) request.context.marketCountry = countryInput.value.trim();
  if (micInput.value.trim()) request.context.mic = { code: micInput.value.trim(), kind: micKindSelect.value };
  if (currencyInput.value.trim()) request.context.tradingCurrency = currencyInput.value.trim();
  if (knownInput.value.trim()) request.temporal.systemKnowledgeTimestamp = knownInput.value.endsWith("Z")
    ? knownInput.value
    : new Date(knownInput.value + ":00Z").toISOString().replace(".000Z", "Z");
  request.entitlements = entitledInput.checked ? { schemes: "*" } : { schemes: [] };

  const sourceMappings = s ? sourceMappingsFromInputData(s.inputData) : [];
  const contractTerms = s ? contractTermsFromInputData(s.inputData) : {};
  const registry = buildRegistry(
    { universe: scenarioDoc.syntheticUniverse, schemes: schemesDoc.schemes, patterns: patternsDoc.patterns },
    { referenceDate: "2026-01-15", sourceMappings, contractTerms }
  );
  const response = resolve(registry, request);

  const summary = {
    outcome: response.outcome,
    candidates: response.candidates,
    reasonCodes: response.reasonCodes,
    patternIds: response.patternIds,
    temporalContext: response.temporalContext,
  };
  output.innerHTML =
    '<article class="result-panel"><h3>Resolution result</h3><dl>' +
    '<dt>Outcome</dt><dd><strong>' + escapeHtml(response.outcome) + '</strong></dd>' +
    '<dt>Candidate count</dt><dd>' + response.candidates.length + '</dd>' +
    '<dt>Reason codes</dt><dd>' + escapeHtml(response.reasonCodes.join(", ") || "None") + '</dd>' +
    '<dt>Applied pattern IDs</dt><dd>' + escapeHtml(response.patternIds.join(", ") || "None") + '</dd>' +
    '</dl></article>' +
    '<article class="result-panel"><h3>Request JSON</h3><pre>' + escapeHtml(JSON.stringify(publicRequest(request), null, 2)) + '</pre></article>' +
    '<article class="result-panel"><h3>Response JSON</h3><pre>' + escapeHtml(JSON.stringify(response, null, 2)) + '</pre></article>' +
    '<article class="result-panel"><h3>Evidence and temporal context</h3><pre>' +
    escapeHtml(JSON.stringify({ summary, architectureRules: response.patternIds.map((id) => id), entitlements: entitledInput.checked ? "ENTITLED_ILLUSTRATIVE" : "NOT_ENTITLED" }, null, 2)) +
    '</pre></article>';
}
