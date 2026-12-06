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
  return `<table><thead><tr>${header}</tr></thead><tbody>${body}</tbody></table>`;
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
