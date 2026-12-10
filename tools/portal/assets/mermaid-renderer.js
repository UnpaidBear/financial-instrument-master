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
      diagram.querySelector(".mermaid-output").innerHTML = result.svg;
      status.textContent = "Diagram rendered from canonical Mermaid source.";
      diagram.dataset.rendered = "true";
    } catch (error) {
      status.textContent = `Diagram could not be rendered: ${error.message}`;
      diagram.dataset.rendered = "false";
      console.error("Mermaid diagram rendering failed", error);
    }
  }
});
