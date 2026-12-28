/* Zero-Dependency Local SVG & DOM Chart Renderers (Warm Earth & Status Palette) */

window.ConfigWatchCharts = (() => {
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

  function renderDriftBreakdownChart(container, totals) {
    if (!container) return;
    const missing = Number(totals.missing || 0);
    const changed = Number(totals.changed || 0);
    const extra = Number(totals.extra || 0);
    const typeChanges = Number(totals.type_changes || 0);
    const sum = missing + changed + extra + typeChanges;

    if (sum === 0) {
      container.innerHTML = '<p class="text-muted mb-0">No configuration drift recorded yet.</p>';
      return;
    }

    const parts = [
      { label: "Missing Keys", value: missing, color: COLORS.missing },
      { label: "Changed Values", value: changed, color: COLORS.changed },
      { label: "Extra Keys", value: extra, color: COLORS.extra },
      { label: "Type Shifts", value: typeChanges, color: COLORS.typeChanges },
    ];

    const segHtml = parts
      .filter((p) => p.value > 0)
      .map((p) => {
        const pct = ((p.value / sum) * 100).toFixed(1);
        return `<div class="cw-seg-part" style="width:${pct}%;background:${p.color};" title="${p.label}: ${p.value} (${pct}%)"></div>`;
      })
      .join("");

    const legendHtml = parts
      .map((p) => {
        const pct = Math.round((p.value / sum) * 100);
        return `
          <div class="cw-legend-item">
            <span><span class="cw-legend-dot" style="background:${p.color};"></span>${p.label}</span>
            <strong>${p.value} <span class="text-muted fw-normal">(${pct}%)</span></strong>
          </div>
        `;
      })
      .join("");

    container.innerHTML = `
      <div class="mb-2 d-flex justify-content-between small text-muted">
        <span>Total Drift Events</span>
        <strong>${sum} items</strong>
      </div>
      <div class="cw-seg-bar">${segHtml}</div>
      <div class="cw-legend-list">${legendHtml}</div>
    `;
  }

  function renderRiskTrendChart(container, trendItems) {
    if (!container) return;
    if (!trendItems || trendItems.length === 0) {
      container.innerHTML = '<p class="text-muted mb-0">Run comparisons to visualize risk and drift trends.</p>';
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

    let gridSvg = "";
    [0, 25, 50, 75, 100].forEach((val) => {
      const y = padTop + plotH - (val / 100) * plotH;
      gridSvg += `<line x1="${padLeft}" y1="${y}" x2="${width - 10}" y2="${y}" stroke="${COLORS.grid}" stroke-dasharray="3,3" />`;
      gridSvg += `<text x="${padLeft - 6}" y="${y + 4}" text-anchor="end" font-size="10" fill="${COLORS.text}">${val}</text>`;
    });

    let barsSvg = "";
    trendItems.forEach((item, idx) => {
      const cx = padLeft + idx * groupW + groupW / 2;
      const riskVal = Math.min(100, Math.max(0, Number(item.risk_score || 0)));
      const driftVal = Math.min(100, Math.max(0, Number(item.drift_score || 0)));

      const riskH = (riskVal / 100) * plotH;
      const driftH = (driftVal / 100) * plotH;

      const riskY = padTop + plotH - riskH;
      const driftY = padTop + plotH - driftH;

      const shortLabel = String(item.label || "").slice(0, 14);
      barsSvg += `
        <g>
          <rect x="${cx - barW - 2}" y="${riskY}" width="${barW}" height="${riskH}" rx="3" fill="${COLORS.risk}">
            <title>${item.label} — Risk Score: ${riskVal}</title>
          </rect>
          <rect x="${cx + 2}" y="${driftY}" width="${barW}" height="${driftH}" rx="3" fill="${COLORS.drift}">
            <title>${item.label} — Drift: ${driftVal}%</title>
          </rect>
          <text x="${cx}" y="${height - 10}" text-anchor="middle" font-size="10" fill="${COLORS.text}">${shortLabel}</text>
        </g>
      `;
    });

    container.innerHTML = `
      <div class="d-flex gap-3 mb-2 small">
        <span><span class="cw-legend-dot" style="background:${COLORS.risk};"></span>Risk Score</span>
        <span><span class="cw-legend-dot" style="background:${COLORS.drift};"></span>Drift %</span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" width="100%" height="210" role="img" aria-label="Risk and Drift Trend">
        ${gridSvg}
        ${barsSvg}
      </svg>
    `;
  }

  function renderSectionDriftChart(container, sectionBreakdown) {
    if (!container) return;
    const entries = Object.entries(sectionBreakdown || {});
    if (entries.length === 0) {
      container.innerHTML = '<p class="text-muted mb-0">No section-level drift detected in latest comparison.</p>';
      return;
    }

    const maxTotal = Math.max(...entries.map(([, v]) => v.total || 0), 1);
    const rowsHtml = entries
      .map(([section, counts]) => {
        const wMissing = ((counts.missing / maxTotal) * 100).toFixed(1);
        const wChanged = ((counts.changed / maxTotal) * 100).toFixed(1);
        const wExtra = ((counts.extra / maxTotal) * 100).toFixed(1);
        const wType = ((counts.type_change / maxTotal) * 100).toFixed(1);
        return `
          <div class="mb-2">
            <div class="d-flex justify-content-between small mb-1">
              <code>${section}</code>
              <span class="text-muted">${counts.total} diffs (M:${counts.missing} C:${counts.changed} E:${counts.extra} T:${counts.type_change})</span>
            </div>
            <div class="cw-seg-bar mb-0" style="height: 12px;">
              <div class="cw-seg-part" style="width:${wMissing}%;background:${COLORS.missing};"></div>
              <div class="cw-seg-part" style="width:${wChanged}%;background:${COLORS.changed};"></div>
              <div class="cw-seg-part" style="width:${wExtra}%;background:${COLORS.extra};"></div>
              <div class="cw-seg-part" style="width:${wType}%;background:${COLORS.typeChanges};"></div>
            </div>
          </div>
        `;
      })
      .join("");

    container.innerHTML = rowsHtml;
  }

  return {
    renderDriftBreakdownChart,
    renderRiskTrendChart,
    renderSectionDriftChart,
  };
})();
