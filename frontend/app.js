const question = document.getElementById("question");
const askButton = document.getElementById("ask-button");
const result = document.getElementById("result");
const neo4jStatus = document.getElementById("neo4j-status");
const ollamaStatus = document.getElementById("ollama-status");
const dashboardContent = document.getElementById("dashboard-content");
const dashboardError = document.getElementById("dashboard-error");
const dashboardUpdated = document.getElementById("dashboard-updated");
const refreshDashboardButton = document.getElementById("refresh-dashboard");

const countFormatter = new Intl.NumberFormat("id-ID");
const currencyFormatter = new Intl.NumberFormat("id-ID", {
  style: "currency",
  currency: "IDR",
  maximumFractionDigits: 0,
});

function formatCount(value) {
  return countFormatter.format(Number(value) || 0);
}

function formatCurrency(value) {
  return currencyFormatter.format(Number(value) || 0);
}

function renderKpis(summary) {
  const cards = [
    ["Total transaksi", formatCount(summary.totalOrders), "Seluruh pesanan"],
    ["Total pembayaran", formatCurrency(summary.totalRevenue), "Akumulasi nilai pembayaran"],
    ["Rata-rata pembayaran", formatCurrency(summary.averageOrderValue), "Per pesanan dengan nilai tercatat"],
    ["Pesanan batal", formatCount(summary.cancelledOrders), `${formatCount(summary.returnedQty)} unit dikembalikan`],
  ];
  document.getElementById("dashboard-kpis").innerHTML = cards.map(([label, value, note]) => `
    <article class="kpi-card">
      <p>${escapeHtml(label)}</p>
      <strong>${escapeHtml(value)}</strong>
      <span>${escapeHtml(note)}</span>
    </article>
  `).join("");
}

function renderCoverage(coverage) {
  const items = [
    ["Provinsi terdata", coverage.provinceCount],
    ["Kota/kabupaten unik", coverage.cityCount],
    ["Kategori produk", coverage.categoryCount],
    ["Metode pembayaran", coverage.paymentMethodCount],
    ["Opsi pengiriman", coverage.shippingOptionCount],
  ];
  document.getElementById("coverage-grid").innerHTML = items.map(([label, value]) => `
    <div class="coverage-item">
      <strong>${formatCount(value)}</strong>
      <span>${escapeHtml(label)}</span>
    </div>
  `).join("");
}

function renderProvinceDetails(provinces, totalOrders, provinceCount) {
  const summary = document.getElementById("province-list-summary");
  const table = document.getElementById("province-table");
  summary.textContent = `Lihat rincian ${formatCount(provinceCount)} provinsi`;
  if (!provinces.length) {
    table.innerHTML = '<p class="chart-empty">Belum ada data provinsi.</p>';
    return;
  }

  const rows = provinces.map((row, index) => {
    const transactions = Number(row.transactions) || 0;
    const share = totalOrders ? ((transactions / totalOrders) * 100).toFixed(1) : "0.0";
    return `
      <tr>
        <td>${index + 1}</td>
        <th scope="row">${escapeHtml(row.province || "Tidak diketahui")}</th>
        <td>${formatCount(transactions)}</td>
        <td>${share}%</td>
      </tr>
    `;
  }).join("");

  table.innerHTML = `
    <div class="table-scroll">
      <table class="detail-table">
        <thead>
          <tr><th scope="col">No.</th><th scope="col">Provinsi</th>
          <th scope="col">Transaksi</th><th scope="col">Bagian dari semua pesanan</th></tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `;
}

function renderBarChart(containerId, rows, labelKey) {
  const container = document.getElementById(containerId);
  if (!rows.length) {
    container.innerHTML = '<p class="chart-empty">Belum ada data untuk ditampilkan.</p>';
    return;
  }
  const max = Math.max(...rows.map((row) => Number(row.transactions) || 0), 1);
  container.innerHTML = rows.map((row) => {
    const value = Number(row.transactions) || 0;
    const width = Math.max((value / max) * 100, value > 0 ? 1 : 0);
    return `
      <div class="bar-row">
        <div class="bar-label">
          <span>${escapeHtml(row[labelKey] || "Tidak diketahui")}</span>
          <strong>${formatCount(value)}</strong>
        </div>
        <div class="bar-track" role="img"
          aria-label="${escapeHtml(row[labelKey] || "Tidak diketahui")}: ${formatCount(value)} transaksi">
          <span class="bar-fill" style="width:${width.toFixed(2)}%"></span>
        </div>
      </div>
    `;
  }).join("");
}

function renderStatusChart(rows) {
  const container = document.getElementById("status-chart");
  if (!rows.length) {
    container.innerHTML = '<p class="chart-empty">Belum ada status pesanan.</p>';
    return;
  }
  const total = rows.reduce((sum, row) => sum + (Number(row.transactions) || 0), 0);
  container.innerHTML = rows.map((row) => {
    const value = Number(row.transactions) || 0;
    const percent = total ? (value / total) * 100 : 0;
    return `
      <div class="status-row">
        <div class="bar-label">
          <span>${escapeHtml(row.status || "Tidak diketahui")}</span>
          <strong>${formatCount(value)} <small>(${percent.toFixed(1)}%)</small></strong>
        </div>
        <div class="bar-track" role="img"
          aria-label="${escapeHtml(row.status || "Tidak diketahui")}: ${percent.toFixed(1)} persen">
          <span class="bar-fill" style="width:${percent.toFixed(2)}%"></span>
        </div>
      </div>
    `;
  }).join("");
}

function renderMonthlyChart(rows) {
  const container = document.getElementById("monthly-chart");
  if (!rows.length) {
    container.innerHTML = '<p class="chart-empty">Belum ada transaksi dengan waktu tercatat.</p>';
    return;
  }

  const width = 760;
  const height = 250;
  const left = 54;
  const right = 18;
  const top = 18;
  const bottom = 38;
  const values = rows.map((row) => Number(row.transactions) || 0);
  const max = Math.max(...values, 1);
  const plotWidth = width - left - right;
  const plotHeight = height - top - bottom;
  const points = rows.map((row, index) => ({
    x: left + (rows.length === 1 ? plotWidth / 2 : (index / (rows.length - 1)) * plotWidth),
    y: top + plotHeight - ((Number(row.transactions) || 0) / max) * plotHeight,
    row,
  }));
  const path = points.map((point, index) =>
    `${index === 0 ? "M" : "L"} ${point.x.toFixed(1)} ${point.y.toFixed(1)}`
  ).join(" ");
  const grid = [0, 1, 2, 3].map((step) => {
    const y = top + (plotHeight / 3) * step;
    const value = Math.round(max * (1 - step / 3));
    return `
      <line x1="${left}" y1="${y}" x2="${width - right}" y2="${y}" class="chart-gridline"></line>
      <text x="${left - 8}" y="${y + 4}" text-anchor="end" class="chart-axis-label">${formatCount(value)}</text>
    `;
  }).join("");
  const labelCount = Math.min(
    7,
    rows.length,
    Math.max(2, Math.floor(container.clientWidth / 100))
  );
  const labelIndexes = new Set(
    Array.from({ length: labelCount }, (_, index) =>
      Math.round((index * (rows.length - 1)) / Math.max(labelCount - 1, 1))
    )
  );
  const labels = points.map((point, index) => {
    if (!labelIndexes.has(index)) return "";
    return `<text x="${point.x}" y="${height - 10}" text-anchor="middle" class="chart-axis-label">${escapeHtml(point.row.month)}</text>`;
  }).join("");
  const circles = points.map((point) => `
    <circle cx="${point.x}" cy="${point.y}" r="4" class="chart-point">
      <title>${escapeHtml(point.row.month)}: ${formatCount(point.row.transactions)} transaksi</title>
    </circle>
  `).join("");

  container.innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img"
      aria-label="Grafik garis tren transaksi bulanan">
      <title>Jumlah transaksi bulanan</title>
      ${grid}
      <path d="${path}" class="chart-line"></path>
      ${circles}
      ${labels}
    </svg>
  `;
}

async function loadDashboard() {
  dashboardContent.setAttribute("aria-busy", "true");
  dashboardError.hidden = true;
  dashboardUpdated.textContent = "Memuat statistik...";
  refreshDashboardButton.disabled = true;
  try {
    const response = await fetch("/api/dashboard");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Statistik tidak dapat dimuat");
    renderKpis(data.summary);
    renderCoverage(data.coverage);
    renderMonthlyChart(data.monthlyTrend);
    renderBarChart("category-chart", data.topCategories, "category");
    renderBarChart("province-chart", data.topProvinces, "province");
    renderProvinceDetails(
      data.provinces,
      data.summary.totalOrders,
      data.coverage.provinceCount
    );
    renderStatusChart(data.orderStatuses);
    renderBarChart("shipping-chart", data.cancellationsByShipping, "shippingOption");
    dashboardUpdated.textContent = `Diperbarui ${new Date().toLocaleTimeString("id-ID", {
      hour: "2-digit",
      minute: "2-digit",
    })} · ${formatCount(data.summary.datedOrders)} transaksi memiliki waktu tercatat`;
  } catch (error) {
    dashboardError.textContent = error.message;
    dashboardError.hidden = false;
    dashboardUpdated.textContent = "Statistik belum tersedia";
  } finally {
    dashboardContent.setAttribute("aria-busy", "false");
    refreshDashboardButton.disabled = false;
  }
}

async function checkHealth() {
  try {
    const response = await fetch("/api/health");
    const data = await response.json();
    neo4jStatus.textContent = `Neo4j: ${data.neo4j ? "terhubung" : "tidak terhubung"}`;
    ollamaStatus.textContent = `Ollama: ${data.ollama ? "siap" : "tidak siap"}`;
    neo4jStatus.className = `status-dot ${data.neo4j ? "online" : "offline"}`;
    ollamaStatus.className = `status-dot ${data.ollama ? "online" : "offline"}`;
  } catch (error) {
    neo4jStatus.textContent = "Status: tidak dapat diperiksa";
  }
}

function escapeHtml(value) {
  const element = document.createElement("span");
  element.textContent = value == null ? "" : String(value);
  return element.innerHTML;
}

function renderRows(rows) {
  if (!rows || rows.length === 0) return "";
  const keys = Object.keys(rows[0]);
  const header = keys.map((key) => `<th>${escapeHtml(key)}</th>`).join("");
  const body = rows.map((row) => (
    `<tr>${keys.map((key) => `<td>${escapeHtml(row[key])}</td>`).join("")}</tr>`
  )).join("");
  return `<div class="answer-table-scroll" tabindex="0" role="region" aria-label="Tabel hasil query">
    <table><thead><tr>${header}</tr></thead><tbody>${body}</tbody></table>
  </div>`;
}

function renderAnswerGraph(graph) {
  if (!graph || !Array.isArray(graph.nodes) || !Array.isArray(graph.relationships)) {
    return "";
  }
  if (graph.nodes.length === 0 || graph.relationships.length === 0) return "";

  const width = 1000;
  const nodeWidth = 170;
  const nodeHeight = 46;
  const top = 60;
  const rowGap = 66;
  const side = 60;
  const layers = graph.layers.filter((type) =>
    graph.nodes.some((node) => node.type === type)
  );
  const groupedNodes = new Map(layers.map((type) => [
    type,
    graph.nodes.filter((node) => node.type === type),
  ]));
  const maxLayerSize = Math.max(...[...groupedNodes.values()].map((nodes) => nodes.length));
  const height = Math.max(300, top + maxLayerSize * rowGap + 26);
  const layerX = new Map(layers.map((type, index) => [
    type,
    side + index * (width - side * 2 - nodeWidth) / Math.max(layers.length - 1, 1),
  ]));
  const positions = new Map();
  const nodeTypeStyles = {
    Order: { fill: "#eaf0eb", stroke: "#567662" },
    ProductCategory: { fill: "#e7f2eb", stroke: "#176b47" },
    Region: { fill: "#edf0f7", stroke: "#566b9a" },
    OrderStatus: { fill: "#f7efe0", stroke: "#a77a31" },
    ShippingOption: { fill: "#f2eaf5", stroke: "#805391" },
  };

  layers.forEach((type) => {
    const nodes = groupedNodes.get(type);
    nodes.forEach((node, index) => {
      positions.set(node.id, {
        x: layerX.get(type),
        y: top + index * rowGap,
      });
    });
  });

  const edgeMarkup = graph.relationships.map((relationship) => {
    const source = positions.get(relationship.source);
    const target = positions.get(relationship.target);
    if (!source || !target) return "";
    return `
      <line
        x1="${source.x + nodeWidth}" y1="${source.y + nodeHeight / 2}"
        x2="${target.x}" y2="${target.y + nodeHeight / 2}"
        class="network-edge" marker-end="url(#network-arrow)">
      </line>
    `;
  }).join("");

  const nodeMarkup = graph.nodes.map((node) => {
    const position = positions.get(node.id);
    if (!position) return "";
    const style = nodeTypeStyles[node.type] || { fill: "#edf0ee", stroke: "#68766f" };
    const label = node.label.length > 23 ? `${node.label.slice(0, 20)}...` : node.label;
    return `
      <g class="network-node">
        <title>${escapeHtml(node.type)}: ${escapeHtml(node.label)}${node.details ? ` — ${escapeHtml(node.details)}` : ""}</title>
        <rect x="${position.x}" y="${position.y}" width="${nodeWidth}" height="${nodeHeight}"
          rx="9" fill="${style.fill}" stroke="${style.stroke}"></rect>
        <text x="${position.x + 10}" y="${position.y + 16}" class="network-node-type">${escapeHtml(node.type)}</text>
        <text x="${position.x + 10}" y="${position.y + 34}" class="network-node-label">${escapeHtml(label)}</text>
      </g>
    `;
  }).join("");

  const relationCounts = new Map();
  graph.relationships.forEach((relationship) => {
    relationCounts.set(
      relationship.type,
      (relationCounts.get(relationship.type) || 0) + 1
    );
  });
  const legend = [...relationCounts.entries()].map(([type, count]) => `
    <span class="relationship-chip">
      <span class="relationship-line" aria-hidden="true"></span>
      <strong>${escapeHtml(type)}</strong>
      <span>${formatCount(count)} relasi</span>
    </span>
  `).join("");
  const graphDescription = `${formatCount(graph.nodes.length)} node dan ${formatCount(graph.relationships.length)} relationship dari sampel Neo4j.`;

  return `
    <figure class="network-graph">
      <figcaption>
        <h3>${escapeHtml(graph.title)}</h3>
        <p>Subgraf nyata dari Neo4j · ${escapeHtml(graphDescription)} · Maksimal ${formatCount(graph.sampleLimit)} pesanan sampel.</p>
      </figcaption>
      <div class="network-scroll" tabindex="0" aria-label="Diagram jaringan; geser horizontal jika diagram melebihi layar">
        <svg viewBox="0 0 ${width} ${height}" role="img"
          aria-label="${escapeHtml(graph.title)}. ${escapeHtml(graphDescription)}">
          <title>${escapeHtml(graph.title)}</title>
          <defs>
            <marker id="network-arrow" markerWidth="8" markerHeight="8"
              refX="7" refY="4" orient="auto" markerUnits="strokeWidth">
              <path d="M 0 0 L 8 4 L 0 8 z" fill="#728078"></path>
            </marker>
          </defs>
          ${edgeMarkup}
          ${nodeMarkup}
        </svg>
      </div>
      <div class="relationship-legend" aria-label="Tipe relationship yang ditampilkan">
        ${legend}
      </div>
    </figure>
  `;
}

function formatChartValue(value, unit) {
  return unit === "rupiah" ? formatCurrency(value) : `${formatCount(value)} ${unit}`;
}

function renderAnswerChart(chart) {
  if (!chart || !Array.isArray(chart.items) || chart.items.length === 0) return "";

  const validItems = chart.items.filter((item) =>
    typeof item.label === "string" && Number.isFinite(Number(item.value))
  );
  if (validItems.length === 0) return "";

  let graph;
  if (chart.type === "line") {
    const width = 720;
    const height = 260;
    const left = 54;
    const right = 18;
    const top = 18;
    const bottom = 54;
    const max = Math.max(...validItems.map((item) => Number(item.value)), 1);
    const plotWidth = width - left - right;
    const plotHeight = height - top - bottom;
    const points = validItems.map((item, index) => ({
      item,
      x: left + (validItems.length === 1 ? plotWidth / 2 : index / (validItems.length - 1) * plotWidth),
      y: top + plotHeight - (Number(item.value) / max) * plotHeight,
    }));
    const path = points.map((point, index) =>
      `${index === 0 ? "M" : "L"} ${point.x.toFixed(1)} ${point.y.toFixed(1)}`
    ).join(" ");
    const labelIndexes = new Set(
      Array.from({ length: Math.min(7, points.length) }, (_, index) =>
        Math.round(index * (points.length - 1) / Math.max(Math.min(7, points.length) - 1, 1))
      )
    );
    const labels = points.map((point, index) => labelIndexes.has(index)
      ? `<text x="${point.x}" y="${height - 12}" text-anchor="middle" class="chart-axis-label">${escapeHtml(point.item.label)}</text>`
      : "").join("");
    const circles = points.map((point) => `
      <circle cx="${point.x}" cy="${point.y}" r="4" class="chart-point">
        <title>${escapeHtml(point.item.label)}: ${escapeHtml(formatChartValue(point.item.value, chart.unit))}</title>
      </circle>
    `).join("");
    graph = `
      <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(chart.title)}">
        <title>${escapeHtml(chart.title)}</title>
        <line x1="${left}" y1="${top + plotHeight}" x2="${width - right}" y2="${top + plotHeight}" class="chart-gridline"></line>
        <path d="${path}" class="chart-line"></path>
        ${circles}
        ${labels}
      </svg>
    `;
  } else {
    const max = Math.max(...validItems.map((item) => Number(item.value)), 1);
    graph = `
      <div class="answer-bars">
        ${validItems.map((item) => {
          const value = Number(item.value);
          const width = Math.max((value / max) * 100, value > 0 ? 1 : 0);
          return `
            <div class="answer-bar-row">
              <div class="bar-label">
                <span>${escapeHtml(item.label)}</span>
                <strong>${escapeHtml(formatChartValue(value, chart.unit))}</strong>
              </div>
              <div class="bar-track" role="img" aria-label="${escapeHtml(item.label)}: ${escapeHtml(formatChartValue(value, chart.unit))}">
                <span class="bar-fill" style="width:${width.toFixed(2)}%"></span>
              </div>
            </div>
          `;
        }).join("")}
      </div>
    `;
  }

  return `
    <figure class="answer-chart">
      <figcaption>
        <h3>${escapeHtml(chart.title)}</h3>
        <p>Visualisasi ringkasan dari hasil query Neo4j; bukan peta relasi graf.</p>
      </figcaption>
      ${graph}
    </figure>
  `;
}

async function ask() {
  const text = question.value.trim();
  if (text.length < 3) {
    result.innerHTML = '<p class="placeholder">Masukkan pertanyaan minimal 3 karakter.</p>';
    return;
  }

  askButton.disabled = true;
  askButton.textContent = "Memproses...";
  result.innerHTML = '<p class="placeholder">Mengambil data dan menyusun jawaban...</p>';
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: text }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Permintaan gagal");
    result.innerHTML = `
      <p class="answer">${escapeHtml(data.answer)}</p>
      ${renderAnswerGraph(data.graph)}
      ${renderAnswerChart(data.chart)}
      ${renderRows(data.rows)}
      <details>
        <summary>Cypher yang dijalankan</summary>
        <pre class="cypher">${escapeHtml(data.cypher)}</pre>
      </details>
    `;
  } catch (error) {
    result.innerHTML = `<p class="placeholder">${escapeHtml(error.message)}</p>`;
  } finally {
    askButton.disabled = false;
    askButton.textContent = "Tanyakan";
  }
}

askButton.addEventListener("click", ask);
refreshDashboardButton.addEventListener("click", loadDashboard);
question.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) ask();
});
checkHealth();
loadDashboard();
