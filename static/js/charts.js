/* Dynamic Chart.js visualization builders for EcoLoop */

window.EcoLoopCharts = window.EcoLoopCharts || {};

const PALETTE = {
  forest: "#124B38",
  deep: "#0B3529",
  secondary: "#246B50",
  sage: "#A8BFA9",
  paleSage: "#EDF3ED",
  gold: "#D8A94F",
  slate: "#6E7F77",
  softGrey: "#E6EAE5",
};

const chartRegistry = new Map();

function destroyExisting(canvasId) {
  const existing = chartRegistry.get(canvasId);
  if (existing) {
    existing.destroy();
    chartRegistry.delete(canvasId);
  }
}

/* Custom plugin: vertical dashed marker + label at break-even point */
const breakEvenMarkerPlugin = {
  id: "breakEvenMarker",
  afterDatasetsDraw(chart, _args, pluginOptions) {
    const beUses = pluginOptions && pluginOptions.breakEvenUses;
    if (!beUses) return;

    const xScale = chart.scales.x;
    const yScale = chart.scales.y;
    if (!xScale || !yScale) return;

    const xPixel = xScale.getPixelForValue(beUses);
    if (xPixel < xScale.left || xPixel > xScale.right) return;

    const ctx = chart.ctx;
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([5, 5]);
    ctx.lineWidth = 2;
    ctx.strokeStyle = PALETTE.gold;
    ctx.moveTo(xPixel, yScale.top);
    ctx.lineTo(xPixel, yScale.bottom);
    ctx.stroke();

    const label = `Break-Even: ${beUses} uses`;
    ctx.font = "600 11px Inter, sans-serif";
    const textWidth = ctx.measureText(label).width;
    const boxW = textWidth + 14;
    const boxH = 22;
    const boxX = Math.min(Math.max(xPixel - boxW / 2, xScale.left + 4), xScale.right - boxW - 4);
    const boxY = yScale.top + 6;

    ctx.fillStyle = PALETTE.deep;
    ctx.beginPath();
    ctx.roundRect(boxX, boxY, boxW, boxH, 5);
    ctx.fill();

    ctx.fillStyle = "#FFFFFF";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(label, boxX + boxW / 2, boxY + boxH / 2);
    ctx.restore();
  },
};

if (window.Chart) {
  Chart.defaults.font.family = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif";
  Chart.defaults.color = "#25342D";
}

EcoLoopCharts.renderComparisonBarChart = function (canvasId, bars, metric) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !window.Chart) return;
  destroyExisting(canvasId);

  const unitMap = {
    carbon: "kg CO₂e",
    energy: "MJ",
    water: "Litres",
  };

  const chart = new Chart(canvas, {
    type: "bar",
    data: {
      labels: bars.map((b) => b.short_label || b.label),
      datasets: [
        {
          label: `Total Impact (${unitMap[metric] || ""})`,
          data: bars.map((b) => b[metric]),
          backgroundColor: bars.map((b) =>
            b.type === "reusable" ? PALETTE.forest : PALETTE.gold
          ),
          borderRadius: 6,
          maxBarThickness: 48,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.parsed.y.toFixed(2)} ${unitMap[metric] || ""}`,
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: "#EEF1EC" },
          title: { display: true, text: unitMap[metric] || "" },
        },
        x: { grid: { display: false } },
      },
    },
  });
  chartRegistry.set(canvasId, chart);
};

EcoLoopCharts.renderBreakEvenLineChart = function (
  canvasId,
  breakEvenObj,
  metricLabel,
  suLabel = "Single-Use",
  reLabel = "Reusable"
) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !window.Chart || !breakEvenObj) return;
  destroyExisting(canvasId);

  const series = breakEvenObj.series || [];
  const beUses = breakEvenObj.break_even_uses;

  const chart = new Chart(canvas, {
    type: "line",
    data: {
      datasets: [
        {
          label: suLabel,
          data: series.map((pt) => ({ x: pt.uses, y: pt.single_use })),
          borderColor: PALETTE.gold,
          backgroundColor: "rgba(216, 169, 79, 0.12)",
          borderWidth: 2.5,
          tension: 0.15,
          pointRadius: 2,
          pointHoverRadius: 5,
        },
        {
          label: reLabel,
          data: series.map((pt) => ({ x: pt.uses, y: pt.reusable })),
          borderColor: PALETTE.forest,
          backgroundColor: "rgba(18, 75, 56, 0.10)",
          borderWidth: 2.8,
          tension: 0.15,
          pointRadius: (ctx) => {
            const raw = ctx.raw;
            return raw && beUses && raw.x === beUses ? 7 : 2;
          },
          pointBackgroundColor: (ctx) => {
            const raw = ctx.raw;
            return raw && beUses && raw.x === beUses ? PALETTE.gold : PALETTE.forest;
          },
          pointBorderColor: "#FFFFFF",
          pointBorderWidth: 1.5,
          pointHoverRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "nearest", intersect: false, axis: "x" },
      plugins: {
        breakEvenMarker: { breakEvenUses: beUses },
        legend: {
          position: "bottom",
          labels: { usePointStyle: true, boxWidth: 10 },
        },
        tooltip: {
          callbacks: {
            title: (items) => `Use Cycle #${items[0].parsed.x}`,
            label: (ctx) =>
              `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(3)} ${breakEvenObj.unit || ""}`,
          },
        },
      },
      scales: {
        x: {
          type: "linear",
          beginAtZero: true,
          grid: { color: "#EEF1EC" },
          title: { display: true, text: "Number of Uses" },
        },
        y: {
          beginAtZero: true,
          grid: { color: "#EEF1EC" },
          title: {
            display: true,
            text: `${metricLabel} (${breakEvenObj.unit || ""})`,
          },
        },
      },
    },
    plugins: [breakEvenMarkerPlugin],
  });
  chartRegistry.set(canvasId, chart);
};

EcoLoopCharts.renderDistributionDoughnutChart = function (
  canvasId,
  reusableStages,
  unit = "kg CO₂e"
) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !window.Chart || !reusableStages) return;
  destroyExisting(canvasId);

  const mfg = Math.max(0, reusableStages.manufacturing || 0);
  const trans = Math.max(0, reusableStages.transportation || 0);
  const wash = Math.max(0, reusableStages.washing || 0);
  const eol = Math.max(0, reusableStages.end_of_life || 0);

  const chart = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: [
        "Manufacturing",
        "Transportation",
        "Usage & Washing",
        "End of Life",
      ],
      datasets: [
        {
          data: [mfg, trans, wash, eol],
          backgroundColor: [
            PALETTE.forest,
            PALETTE.secondary,
            PALETTE.gold,
            PALETTE.sage,
          ],
          borderWidth: 2,
          borderColor: "#FFFFFF",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { usePointStyle: true, padding: 14 },
        },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.label}: ${ctx.parsed.toFixed(3)} ${unit}`,
          },
        },
      },
    },
  });
  chartRegistry.set(canvasId, chart);
};

EcoLoopCharts.renderScenarioOverviewChart = function (
  canvasId,
  scenarioOverview,
  metric = "carbon"
) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !window.Chart || !scenarioOverview) return;
  destroyExisting(canvasId);

  const unitMap = { carbon: "kg CO₂e", energy: "MJ", water: "Litres" };
  const suKey = `single_use_${metric}`;
  const reKey = `reusable_${metric}`;

  const chart = new Chart(canvas, {
    type: "bar",
    data: {
      labels: scenarioOverview.map((s) => s.label),
      datasets: [
        {
          label: "Single-Use",
          data: scenarioOverview.map((s) => s[suKey]),
          backgroundColor: PALETTE.gold,
          borderRadius: 5,
        },
        {
          label: "Reusable",
          data: scenarioOverview.map((s) => s[reKey]),
          backgroundColor: PALETTE.forest,
          borderRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom", labels: { usePointStyle: true } },
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: "#EEF1EC" },
          title: { display: true, text: unitMap[metric] || "" },
        },
        x: { grid: { display: false } },
      },
    },
  });
  chartRegistry.set(canvasId, chart);
};

EcoLoopCharts.renderScenarioGroupChart = function (
  canvasId,
  scenariosList,
  metric = "carbon"
) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !window.Chart || !scenariosList) return;
  destroyExisting(canvasId);

  const unitMap = {
    carbon: "kg CO₂e",
    energy: "MJ",
    water: "Litres",
    cost: "₹ (INR)",
  };

  const reKey = `${metric}_reusable`;
  const suKey = `${metric}_single_use`;

  const chart = new Chart(canvas, {
    type: "bar",
    data: {
      labels: scenariosList.map((s) => s.name),
      datasets: [
        {
          label: "Single-Use Total",
          data: scenariosList.map((s) => s[suKey]),
          backgroundColor: PALETTE.gold,
          borderRadius: 5,
        },
        {
          label: "Reusable Total",
          data: scenariosList.map((s) => s[reKey]),
          backgroundColor: PALETTE.forest,
          borderRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom", labels: { usePointStyle: true } },
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: "#EEF1EC" },
          title: { display: true, text: unitMap[metric] || "" },
        },
        x: { grid: { display: false } },
      },
    },
  });
  chartRegistry.set(canvasId, chart);
};
