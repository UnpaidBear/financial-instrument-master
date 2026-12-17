# Jasper Insight portal visual design standard

The corporate website's `jasper-insight/assets/site.css` is the visual reference.
Apply its identity to authoritative templates and styles, then regenerate portal
outputs; do not edit generated pages. Preserve content, public URLs, anchors,
model semantics and demonstrator behaviour.

## Visual language

- Use the dark navy `#0b1118` canvas, `#121d26` surfaces, `#e8edf0` text and
  `#5ad9c6` teal accents. Use restrained, visible borders and muted supporting
  text with adequate contrast.
- Use Segoe UI, Helvetica Neue or Arial; use generous line height, light
  headings, compact uppercase eyebrows and consistent spacing.
- Identify Jasper Insight and the portal in the header. Use flat, bordered
  cards, teal primary actions, underlined content links and visible keyboard
  focus. Keep touch targets practical and layouts responsive.
- Group related navigation links under descriptive, keyboard-operable controls;
  retain direct access to every existing page and include a skip link.
- Allow wide tables and diagrams to scroll horizontally. Keep code, form
  controls, status messages and SPARQL results legible. Where diagram source
  colours assume a light background, retain a light diagram canvas rather
  than changing the meaning or readability of the diagram.

## Migration and assurance

Inventory each portal's sources, links, diagrams, controls and build process.
Apply the identity only to approved portals and retain existing domain content.
Run its build, link and demonstrator tests; verify keyboard navigation,
contrasts and desktop and mobile layouts in a browser before deployment. Check
the deployed result and ensure generated artefacts remain current.
