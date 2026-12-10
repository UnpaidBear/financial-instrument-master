import { createExplorer } from "./engines/instrument-engine.mjs";

const url = new URL("../data/", import.meta.url).href;
const doc = await fetch(url + "identity-resolution-scenarios.json").then((r) => r.json());
const lifecycleDoc = await fetch(url + "corporate-action-impact.json").then((r) => r.json());
const select = document.querySelector("#instrument-select");
const output = document.querySelector("#instrument-output");
const explorer = createExplorer({
  universe: doc.syntheticUniverse,
  fixture: null,
  registry: null,
  lifecycleModels: lifecycleDoc.lifecycleModels,
});

function esc(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

if (select) {
  explorer.listInstruments().forEach((i) => {
    const opt = document.createElement("option");
    opt.value = i.id;
    opt.textContent = i.id + " · " + i.name;
    select.appendChild(opt);
  });
  select.addEventListener("change", renderInstrument);
  renderInstrument();
}

function renderInstrument() {
  const instrument = explorer.getInstrument(select.value);
  if (!instrument) return;
  const listings = explorer.listListings(instrument.id);
  const lines = explorer.listTradingLines({ instrumentId: instrument.id });
  output.innerHTML =
    '<article class="result-panel"><h3>Financial instrument</h3><p><strong>' + esc(instrument.id) + '</strong><br>' + esc(instrument.name) +
    '</p><p>Conceptual: ' + esc(instrument.architectureRefs.conceptual) +
    ' · Logical: ' + esc(instrument.architectureRefs.logical) +
    ' · Lifecycle: ' + esc(instrument.architectureRefs.lifecycleModel) + '</p></article>' +
    '<article class="result-panel"><h3>Issuer and classifications</h3><p>' + esc(instrument.issuer.status) +
    '<br>' + esc(instrument.classifications.status) + '</p></article>' +
    '<article class="result-panel"><h3>Listings</h3><pre>' + esc(JSON.stringify(listings, null, 2)) + '</pre></article>' +
    '<article class="result-panel"><h3>Trading lines</h3><pre>' + esc(JSON.stringify(lines, null, 2)) + '</pre></article>';
}
