/* Interactive Comparison Workbench Filters, Search & Secret Masking */

document.addEventListener("DOMContentLoaded", () => {
  const filterWrap = document.getElementById("cwDiffFilters");
  const searchInput = document.getElementById("cwDiffSearch");
  const maskToggle = document.getElementById("cwMaskSecrets");
  const table = document.getElementById("cwDiffTable");
  const emptyState = document.getElementById("cwEmptyDiffState");

  if (!table) return;

  const rows = Array.from(table.querySelectorAll("tbody .cw-diff-row"));
  let activeFilter = "diffs";

  const applyFilters = () => {
    const query = (searchInput ? searchInput.value : "").trim().toLowerCase();
    let visibleCount = 0;

    rows.forEach((row) => {
      const status = row.getAttribute("data-status") || "";
      const haystack = row.getAttribute("data-search") || "";

      let matchesStatus = false;
      if (activeFilter === "all") {
        matchesStatus = true;
      } else if (activeFilter === "diffs") {
        matchesStatus = status !== "unchanged";
      } else {
        matchesStatus = status === activeFilter;
      }

      const matchesQuery = !query || haystack.includes(query);
      const show = matchesStatus && matchesQuery;
      row.style.display = show ? "" : "none";
      if (show) visibleCount += 1;
    });

    if (emptyState) {
      emptyState.style.display = visibleCount === 0 ? "block" : "none";
    }
  };

  if (filterWrap) {
    filterWrap.querySelectorAll(".cw-chip-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        filterWrap.querySelectorAll(".cw-chip-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeFilter = btn.getAttribute("data-filter") || "diffs";
        applyFilters();
      });
    });
  }

  if (searchInput) {
    searchInput.addEventListener("input", applyFilters);
  }

  if (maskToggle) {
    maskToggle.addEventListener("change", () => {
      const masked = maskToggle.checked;
      table.querySelectorAll(".cw-val-code").forEach((codeEl) => {
        const nextText = masked
          ? codeEl.getAttribute("data-masked")
          : codeEl.getAttribute("data-raw");
        if (nextText !== null) {
          codeEl.textContent = nextText;
        }
      });
    });
  }

  applyFilters();
});
