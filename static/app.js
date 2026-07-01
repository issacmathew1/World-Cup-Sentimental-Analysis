const form = document.getElementById("matchForm");
const teamAInput = document.getElementById("teamA");
const teamBInput = document.getElementById("teamB");
const analyzeBtn = document.getElementById("analyzeBtn");
const statusBox = document.getElementById("status");
const resultsBox = document.getElementById("results");

let currentReviews = [];
let activeFilter = "all";

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const teamA = teamAInput.value.trim();
  const teamB = teamBInput.value.trim();
  if (!teamA || !teamB) return;

  setStatus(`Reading the room for ${teamA} vs ${teamB}...`, false);
  resultsBox.hidden = true;
  analyzeBtn.disabled = true;
  analyzeBtn.textContent = "Analyzing...";

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ team_a: teamA, team_b: teamB }),
    });
    const data = await response.json();

    if (!response.ok) {
      setStatus(data.error || "Something went wrong. Try again.", true);
      return;
    }

    renderResults(data);
    statusBox.hidden = true;
  } catch (err) {
    setStatus("Could not reach the server. Is the Flask app running?", true);
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.textContent = "Kick off";
  }
});

function setStatus(message, isError) {
  statusBox.hidden = false;
  statusBox.textContent = message;
  statusBox.classList.toggle("error", isError);
}

function renderResults(data) {
  currentReviews = data.reviews;
  const s = data.summary;

  document.getElementById("verdictScore").textContent =
    (s.verdict_score > 0 ? "+" : "") + s.verdict_score;
  document.getElementById("verdictLabel").textContent = s.verdict_label;
  document.getElementById("verdictCount").textContent =
    `${s.total_reviews} reviews analyzed · ${data.query}`;

  document.getElementById("segPositive").style.width = s.positive_pct + "%";
  document.getElementById("segNeutral").style.width = s.neutral_pct + "%";
  document.getElementById("segNegative").style.width = s.negative_pct + "%";

  document.getElementById("pctPositive").textContent = s.positive_pct + "%";
  document.getElementById("pctNeutral").textContent = s.neutral_pct + "%";
  document.getElementById("pctNegative").textContent = s.negative_pct + "%";

  renderReviewList();
  resultsBox.hidden = false;
}

function renderReviewList() {
  const list = document.getElementById("reviewList");
  list.innerHTML = "";

  const filtered = activeFilter === "all"
    ? currentReviews
    : currentReviews.filter(r => r.sentiment === activeFilter);

  if (filtered.length === 0) {
    list.innerHTML = `<li class="review-item"><div class="review-body"><p class="review-text">No reviews in this category.</p></div></li>`;
    return;
  }

  for (const r of filtered) {
    const li = document.createElement("li");
    li.className = "review-item";
    li.innerHTML = `
      <div class="sentiment-flag ${r.sentiment}"></div>
      <div class="review-body">
        <p class="review-text">${escapeHtml(r.text)}</p>
        <div class="review-meta">
          <span class="source-tag">${r.source}</span>
          <span>${escapeHtml(r.source_name || "")}</span>
          <span class="confidence">${Math.round(r.confidence * 100)}% confidence</span>
        </div>
      </div>
    `;
    list.appendChild(li);
  }
}

document.getElementById("filterChips").addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  document.querySelectorAll(".chip").forEach(c => c.classList.remove("active"));
  btn.classList.add("active");
  activeFilter = btn.dataset.filter;
  renderReviewList();
});

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}
