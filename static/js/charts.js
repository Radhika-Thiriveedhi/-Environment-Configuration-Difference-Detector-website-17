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

  function renderRiskTrendChart(container, trendItems) {
    if (!container) return;
    if (!trendItems || trendItems.length === 0) {
      _emptyNotice(container, "Run comparisons to visualize risk and drift trends.");
      return;
    }

    const width = 560;
    const height = 210;
    const padLeft = 36;
    const padBottom = 34;
    const padTop = 18;
    const plotW = width - padLeft - 16;
    const plotH = height - padTop - padBottom;
    const groupW = plotW / trendItems.length;
    const barW = Math.min(22, Math.max(10, groupW * 0.28));

    const legend = _el("div", "d-flex gap-3 mb-2 small");
    [
      { color: COLORS.risk, text: "Risk Score" },
      { color: COLORS.drift, text: "Drift %" },
    ].forEach((row) => {
      const span = _el("span");
      const dot = _el("span", "cw-legend-dot");
      dot.style.background = row.color;
      span.append(dot, document.createTextNode(row.text));
      legend.appendChild(span);
    });

    const svg = _svgEl("svg", {
      viewBox: `0 0 ${width} ${height}`,
      width: "100%",
      height: "210",
      role: "img",
      "aria-label": "Risk and Drift Trend",
    });

    [0, 25, 50, 75, 100].forEach((val) => {
      const y = padTop + plotH - (val / 100) * plotH;
      svg.appendChild(
        _svgEl("line", {
          x1: padLeft,
          y1: y,
          x2: width - 10,
          y2: y,
          stroke: COLORS.grid,
          "stroke-dasharray": "3,3",
        })
      );
      svg.appendChild(
        _svgEl(
          "text",
          {
            x: padLeft - 6,
            y: y + 4,
            "text-anchor": "end",
            "font-size": "10",
            fill: COLORS.text,
          },
          val
        )
      );
    });

    trendItems.forEach((item, idx) => {
      const cx = padLeft + idx * groupW + groupW / 2;
      const riskVal = Math.min(100, Math.max(0, Number(item.risk_score || 0)));
      const driftVal = Math.min(100, Math.max(0, Number(item.drift_score || 0)));
      const riskH = (riskVal / 100) * plotH;
      const driftH = (driftVal / 100) * plotH;
      const group = _svgEl("g", {});

      const rRect = _svgEl("rect", {
        x: cx - barW - 2,
        y: padTop + plotH - riskH,
        width: barW,
        height: riskH,
        rx: 3,
        fill: COLORS.risk,
      });
      rRect.appendChild(_svgEl("title", {}, `${item.label} — Risk Score: ${riskVal}`));

      const dRect = _svgEl("rect", {
        x: cx + 2,
        y: padTop + plotH - driftH,
        width: barW,
        height: driftH,
        rx: 3,
        fill: COLORS.drift,
      });
      dRect.appendChild(_svgEl("title", {}, `${item.label} — Drift: ${driftVal}%`));

      const labelNode = _svgEl(
        "text",
        {
          x: cx,
          y: height - 10,
          "text-anchor": "middle",
          "font-size": "10",
          fill: COLORS.text,
        },
        String(item.label || "").slice(0, 14)
      );
      group.append(rRect, dRect, labelNode);
      svg.appendChild(group);
    });

    container.replaceChildren(legend, svg);
  }

  function renderSectionDriftChart(container, sectionBreakdown) {
    if (!container) return;
    const entries = Object.entries(sectionBreakdown || {});
    if (entries.length === 0) {
      _emptyNotice(container, "No section-level drift detected in latest comparison.");
      return;
    }

    const maxTotal = Math.max(...entries.map(([, v]) => v.total || 0), 1);
    const fragment = document.createDocumentFragment();
    entries.forEach(([section, counts]) => {
      const wrap = _el("div", "mb-2");
      const meta = _el("div", "d-flex justify-content-between small mb-1");
      meta.append(
        _el("code", "", section),
        _el("span", "text-muted", `${counts.total} diffs (M:${counts.missing} C:${counts.changed} E:${counts.extra} T:${counts.type_change})`)
      );
      const bar = _el("div", "cw-seg-bar mb-0");
      bar.style.height = "12px";
      [
        { val: counts.missing, color: COLORS.missing },
        { val: counts.changed, color: COLORS.changed },
        { val: counts.extra, color: COLORS.extra },
        { val: counts.type_change, color: COLORS.typeChanges },
      ].forEach((segSpec) => {
        const part = _el("div", "cw-seg-part");
        part.style.width = `${((segSpec.val / maxTotal) * 100).toFixed(1)}%`;
        part.style.background = segSpec.color;
        bar.appendChild(part);
      });
      wrap.append(meta, bar);
      fragment.appendChild(wrap);
    });

    container.replaceChildren(fragment);
  }

  return {
    renderDriftBreakdownChart,
    renderRiskTrendChart,
    renderSectionDriftChart,
  };
})();
