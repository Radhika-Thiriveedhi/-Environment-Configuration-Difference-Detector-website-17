/* ConfigWatch Global UI Scripts */

document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("cwSidebar");
  const openBtn = document.getElementById("cwSidebarOpen");
  const closeBtn = document.getElementById("cwSidebarClose");

  if (openBtn && sidebar) {
    openBtn.addEventListener("click", () => sidebar.classList.add("open"));
  }
  if (closeBtn && sidebar) {
    closeBtn.addEventListener("click", () => sidebar.classList.remove("open"));
  }

  // Copy-to-clipboard buttons for remediation snippets
  document.querySelectorAll(".cw-copy-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const payload = btn.getAttribute("data-copy") || "";
      try {
        await navigator.clipboard.writeText(payload);
        const orig = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(() => {
          btn.textContent = orig;
        }, 1400);
      } catch {
        btn.textContent = "Select manually";
      }
    });
  });

  // Offline fallback when Bootstrap JS CDN is unavailable
  if (typeof window.bootstrap === "undefined") {
    document.querySelectorAll('[data-bs-toggle="tab"]').forEach((tabBtn) => {
      tabBtn.addEventListener("click", (e) => {
        e.preventDefault();
        const targetSelector = tabBtn.getAttribute("data-bs-target");
        const nav = tabBtn.closest(".nav, .cw-tabs");
        if (nav) {
          nav.querySelectorAll(".cw-tab-btn").forEach((b) => b.classList.remove("active"));
        }
        tabBtn.classList.add("active");
        if (targetSelector) {
          const target = document.querySelector(targetSelector);
          const container = target && target.parentElement;
          if (container) {
            container.querySelectorAll(".tab-pane").forEach((pane) => {
              pane.classList.remove("show", "active");
            });
          }
          if (target) target.classList.add("show", "active");
        }
      });
    });

    document.querySelectorAll('[data-bs-toggle="collapse"]').forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetSelector = btn.getAttribute("data-bs-target");
        const target = targetSelector && document.querySelector(targetSelector);
        if (target) target.classList.toggle("show");
      });
    });

    document.querySelectorAll('[data-bs-dismiss="alert"]').forEach((btn) => {
      btn.addEventListener("click", () => {
        const alertEl = btn.closest(".alert");
        if (alertEl) alertEl.remove();
      });
    });
  }
});
