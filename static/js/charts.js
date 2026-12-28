/* Zero-Dependency Local SVG & DOM Chart Renderers (Warm Earth & Status Palette) */

window.ConfigWatchCharts = (() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const COLORS = {
    missing: "#B91C1C",
    changed: "#D97706",
    extra: "#4D7C0F",
    typeChanges: "#7C2D12",
    risk: "#C2410C",
    drift: "#44403C",
    grid: "#E2DDD3",
    text: "#57534E",
  };

  function _el(tag, className, textContent) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (textContent !== undefined) node.textContent = String(textContent);
    return node;
  }

  function _svgEl(tag, attrs, textContent) {
    const node = document.createElementNS(SVG_NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, String(v)));
    if (textContent !== undefined) node.textContent = String(textContent);
    return node;
  }

  function _emptyNotice(container, message) {
    container.replaceChildren(_el("p", "text-muted mb-0", message));
  }

  function renderDriftBreakdownChart(container, totals) {
    if (!container) return;
    const missing = Number(totals.missing || 0);
    const changed = Number(totals.changed || 0);
    const extra = Number(totals.extra || 0);
    const typeChanges = Number(totals.type_changes || 0);
    const sum = missing + changed + extra + typeChanges;

    if (sum === 0) {
      _emptyNotice(container, "No configuration drift recorded yet.");
      return;
    }

    const parts = [
      { label: "Missing Keys", value: missing, color: COLORS.missing },
      { label: "Changed Values", value: changed, color: COLORS.changed },
      { label: "Extra Keys", value: extra, color: COLORS.extra },
      { label: "Type Shifts", value: typeChanges, color: COLORS.typeChanges },
    ];

    const header = _el("div", "mb-2 d-flex justify-content-between small text-muted");
    header.append(_el("span", "", "Total Drift Events"), _el("strong", "", `${sum} items`));

    const bar = _el("div", "cw-seg-bar");
    parts
      .filter((p) => p.value > 0)
      .forEach((p) => {
        const pct = ((p.value / sum) * 100).toFixed(1);
        const seg = _el("div", "cw-seg-part");
        seg.style.width = `${pct}%`;
        seg.style.background = p.color;
        seg.title = `${p.label}: ${p.value} (${pct}%)`;
        bar.appendChild(seg);
      });

    const legend = _el("div", "cw-legend-list");
    parts.forEach((p) => {
      const pct = Math.round((p.value / sum) * 100);
      const item = _el("div", "cw-legend-item");
      const left = _el("span");
      const dot = _el("span", "cw-legend-dot");
      dot.style.background = p.color;
      left.append(dot, document.createTextNode(p.label));
      const right = _el("strong");
      right.append(
        document.createTextNode(`${p.value} `),
        _el("span", "text-muted fw-normal", `(${pct}%)`)
      );
      item.append(left, right);
      legend.appendChild(item);
    });

    container.replaceChildren(header, bar, legend);
  }
