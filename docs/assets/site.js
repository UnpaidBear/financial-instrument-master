const toggle = document.querySelector(".nav-toggle");
const nav = document.querySelector("#primary-nav");
if (toggle && nav) {
  document.documentElement.classList.add("nav-ready");
  toggle.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });
}

document.querySelectorAll(".nav-group").forEach((group) => {
  group.addEventListener("toggle", () => {
    if (group.open) {
      document.querySelectorAll(".nav-group").forEach((other) => {
        if (other !== group) other.open = false;
      });
    }
  });
  group.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && group.open) {
      group.open = false;
      group.querySelector("summary").focus();
    }
  });
});

const searchInput = document.querySelector('[data-search-input="glossary"]');
if (searchInput) {
  searchInput.addEventListener("input", () => {
    const query = searchInput.value.trim().toLowerCase();
    document.querySelectorAll(".glossary-entry").forEach((entry) => {
      entry.hidden = query ? !entry.dataset.search.includes(query) : false;
    });
  });
}
