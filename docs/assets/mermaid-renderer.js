/* Mermaid 10.9.3 is hosted locally; canonical Markdown supplies the diagrams. */
document.addEventListener("DOMContentLoaded", async () => {
  const diagrams = document.querySelectorAll(".mermaid-diagram");
  if (!window.mermaid) {
    diagrams.forEach((diagram) => {
      diagram.querySelector(".mermaid-status").textContent = "Diagram could not be rendered: local Mermaid renderer unavailable.";
    });
    return;
  }
  window.mermaid.initialize({
    startOnLoad: false,
    securityLevel: "strict",
    flowchart: { useMaxWidth: false },
    state: { useMaxWidth: false },
    sequence: { useMaxWidth: false },
    er: { useMaxWidth: false },
    class: { useMaxWidth: false },
  });
  for (const [index, diagram] of Array.from(diagrams).entries()) {
    const status = diagram.querySelector(".mermaid-status");
    try {
      const source = diagram.querySelector(".mermaid-source").content.textContent;
      // Mermaid treats semicolons in sequence messages as separators unless escaped.
      const renderSource = source.startsWith("sequenceDiagram")
        ? source.replace(/^(\s*[A-Za-z0-9_]+--?>>[A-Za-z0-9_]+\s*:\s*)([^\n]*)/gm,
            (_, prefix, message) => prefix + message.replace(/;/g, "#59;"))
        : source;
      const result = await window.mermaid.render(`architecture-diagram-${index}`, renderSource);
      const output = diagram.querySelector(".mermaid-output");
      output.innerHTML = result.svg;
      if (diagram.dataset.entityLinks) {
        const links = JSON.parse(diagram.dataset.entityLinks);
        const found = new Set();
        const nodes = output.querySelectorAll("g[data-node='true'], text.er.entityLabel");
        for (const element of nodes) {
          const node = element.matches("text.er.entityLabel") ? element.parentElement : element;
          const name = element.dataset.id || element.textContent;
          const key = name.toLowerCase().replace(/[^a-z0-9]/g, "");
          const id = links[key];
          if (!id) throw new Error(`No conceptual entity link for ${name}`);
          const anchor = document.createElementNS("http://www.w3.org/2000/svg", "a");
          anchor.setAttribute("href", `#${id}`);
          anchor.setAttribute("class", "diagram-entity-link");
          anchor.setAttribute("aria-label", `${id}: ${name}`);
          node.before(anchor);
          anchor.appendChild(node);
          found.add(key);
        }
        const missing = Object.keys(links).filter((key) => !found.has(key));
        if (missing.length) throw new Error(`Diagram entities not rendered: ${missing.join(", ")}`);
      }
      status.textContent = "Diagram rendered from canonical Mermaid source.";
      diagram.dataset.rendered = "true";
    } catch (error) {
      status.textContent = `Diagram could not be rendered: ${error.message}`;
      diagram.dataset.rendered = "false";
      console.error("Mermaid diagram rendering failed", error);
    }
  }
});
