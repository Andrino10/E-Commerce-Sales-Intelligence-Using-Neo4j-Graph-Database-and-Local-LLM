const question = document.getElementById("question");
const askButton = document.getElementById("ask-button");
const result = document.getElementById("result");
const neo4jStatus = document.getElementById("neo4j-status");
const ollamaStatus = document.getElementById("ollama-status");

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
question.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) ask();
});
checkHealth();
