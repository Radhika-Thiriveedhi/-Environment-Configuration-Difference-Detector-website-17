/* Hydrates Dashboard Charts from Server-Embedded JSON Payload */

document.addEventListener("DOMContentLoaded", () => {
  const payloadEl = document.getElementById("cwChartPayload");
  if (!payloadEl || !window.ConfigWatchCharts) return;

  try {
    const payload = JSON.parse(payloadEl.textContent || "{}");
    window.ConfigWatchCharts.renderDriftBreakdownChart(
      document.getElementById("cwDriftBreakdownChart"),
      payload.drift_totals || {}
    );
    window.ConfigWatchCharts.renderRiskTrendChart(
      document.getElementById("cwRiskTrendChart"),
      payload.risk_trend || []
    );
    window.ConfigWatchCharts.renderSectionDriftChart(
      document.getElementById("cwSectionDriftChart"),
      payload.section_breakdown || {}
    );
  } catch (err) {
    console.error("Failed to render ConfigWatch charts:", err);
  }
});
