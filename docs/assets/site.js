const toggle = document.querySelector(".nav-toggle");
const nav = document.querySelector("#primary-nav");
if (toggle && nav) {
  toggle.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });
}

const searchInput = document.querySelector('[data-search-input="glossary"]');
if (searchInput) {
  searchInput.addEventListener("input", () => {
    const query = searchInput.value.trim().toLowerCase();
    document.querySelectorAll(".glossary-entry").forEach((entry) => {
      entry.hidden = query ? !entry.dataset.search.includes(query) : false;
    });
  });
}
