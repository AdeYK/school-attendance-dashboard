// ---------------------------------------------------------------------------
// Background customization (saved in the browser's localStorage)
// ---------------------------------------------------------------------------
const root = document.documentElement;

function applyBackground(color, image) {
  if (color) root.style.setProperty("--bg-color", color);
  root.style.setProperty("--bg-image", image || "none");
}

function loadSavedBackground() {
  const color = localStorage.getItem("attendance-bg-color");
  const image = localStorage.getItem("attendance-bg-image");
  if (color || image) applyBackground(color, image);
}
loadSavedBackground();

const settingsBtn = document.getElementById("settingsBtn");
const settingsPanel = document.getElementById("settingsPanel");
if (settingsBtn && settingsPanel) {
  settingsBtn.addEventListener("click", () => {
    settingsPanel.classList.toggle("hidden");
  });

  document.getElementById("bgColorPicker").addEventListener("input", (e) => {
    applyBackground(e.target.value, "none");
    localStorage.setItem("attendance-bg-color", e.target.value);
    localStorage.removeItem("attendance-bg-image");
  });

  document.querySelectorAll(".preset").forEach((btn) => {
    btn.style.background = btn.dataset.bg;
    btn.addEventListener("click", () => {
      applyBackground(null, btn.dataset.bg);
      localStorage.setItem("attendance-bg-image", btn.dataset.bg);
      localStorage.removeItem("attendance-bg-color");
    });
  });

  document.getElementById("bgImageUpload").addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const value = `url(${reader.result})`;
      applyBackground(null, value);
      localStorage.setItem("attendance-bg-image", value);
      localStorage.removeItem("attendance-bg-color");
    };
    reader.readAsDataURL(file);
  });

  document.getElementById("resetBgBtn").addEventListener("click", () => {
    localStorage.removeItem("attendance-bg-color");
    localStorage.removeItem("attendance-bg-image");
    root.style.setProperty("--bg-color", "#eef2ff");
    root.style.setProperty("--bg-image", "none");
  });
}

// ---------------------------------------------------------------------------
// Live-updating dashboard stats (polls /api/stats every few seconds)
// ---------------------------------------------------------------------------
function startLiveUpdates() {
  const refresh = async () => {
    try {
      const res = await fetch("/api/stats");
      const data = await res.json();

      document.getElementById("stat-total-students").textContent = data.total_students;
      document.getElementById("stat-total-present").textContent = data.total_present;
      document.getElementById("stat-pct").textContent = `${data.attendance_pct}%`;
      document.getElementById("stat-today").textContent = `${data.today_present}/${data.today_total}`;
      document.getElementById("stat-updated").textContent = data.updated_at;
    } catch (err) {
      console.error("Live update failed:", err);
    }
  };

  refresh();
  setInterval(refresh, 5000);
}

// ---------------------------------------------------------------------------
// Behaviour points (+Good / +Bad) on the Students page
// ---------------------------------------------------------------------------
document.querySelectorAll(".btn-point").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const { id, kind } = btn.dataset;
    const res = await fetch(`/students/${id}/points/${kind}`, { method: "POST" });
    if (!res.ok) return;
    const data = await res.json();

    const card = btn.closest(".student-card");
    card.querySelector(".good-count").textContent = data.good_points;
    card.querySelector(".bad-count").textContent = data.bad_points;
  });
});
