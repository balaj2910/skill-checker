const $ = (sel, root = document) => root.querySelector(sel);

function apiUrl(path) {
  return path;
}

async function apiGet(path) {
  const res = await fetch(apiUrl(path), { headers: { Accept: "application/json" } });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

async function apiSend(path, opts) {
  const res = await fetch(apiUrl(path), {
    headers: { Accept: "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

async function setTab(name) {
  document.querySelectorAll(".tab").forEach((btn) => {
    const active = btn.dataset.tab === name;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
  });
  document.querySelectorAll(".panel").forEach((panel) => {
    const on = panel.id === `panel-${name}`;
    panel.classList.toggle("hidden", !on);
    panel.toggleAttribute("hidden", !on);
  });
  if (name === "admin") {
    try {
      await loadJobs();
      await loadCandidates();
    } catch (e) {
      $("#job-status").textContent = e.message;
      $("#job-status").classList.add("is-error");
    }
  }
}

function renderResults(payload) {
  const skills = payload.candidate?.extracted_skills || [];
  const chips = $("#skill-chips");
  chips.innerHTML = "";
  skills.forEach((s) => {
    const span = document.createElement("span");
    span.className = "chip";
    span.textContent = s;
    chips.appendChild(span);
  });

  const list = $("#top-matches");
  list.innerHTML = "";
  (payload.top_matches || []).forEach((m, idx) => {
    const li = document.createElement("li");
    li.className = "match";
    li.innerHTML = `
      <div class="match__title">${idx + 1}. ${escapeHtml(m.title)}</div>
      <div class="match__pct">${m.match_percentage}%</div>
      <div class="match__meta">Matched: ${(m.matched_skills || []).map(escapeHtml).join(", ") || "—"}</div>
    `;
    list.appendChild(li);
  });

  const miss = $("#missing-list");
  miss.innerHTML = "";
  (payload.missing_skills_highlight || []).forEach((s) => {
    const item = document.createElement("li");
    item.textContent = s;
    miss.appendChild(item);
  });

  $("#rec-tip").textContent = payload.recommendation_tip || "";
  $("#results").classList.remove("hidden");
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

$("#upload-form")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.currentTarget;
  const status = $("#upload-status");
  const btn = $("#upload-btn");
  status.textContent = "";
  status.classList.remove("is-error");

  const fd = new FormData(form);
  btn.disabled = true;
  try {
    const res = await fetch(apiUrl("/api/upload"), { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Upload failed");
    renderResults(data);
    status.textContent = "Analysis complete.";
  } catch (err) {
    status.textContent = err.message || "Something went wrong.";
    status.classList.add("is-error");
  } finally {
    btn.disabled = false;
  }
});

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    setTab(btn.dataset.tab);
  });
});

function resetJobForm() {
  $("#job-id").value = "";
  $("#job-title").value = "";
  $("#job-desc").value = "";
  $("#job-skills").value = "";
}

async function loadJobs() {
  const { jobs } = await apiGet("/api/jobs");
  const tbody = $("#jobs-table tbody");
  tbody.innerHTML = "";
  jobs.forEach((j) => {
    const tr = document.createElement("tr");
    const skills = JSON.stringify(j.required_skills || []);
    tr.innerHTML = `
      <td>${escapeHtml(j.title)}</td>
      <td><code>${escapeHtml(skills)}</code></td>
      <td class="table-actions">
        <button type="button" class="linkish" data-action="edit" data-id="${j.id}">Edit</button>
        <button type="button" class="linkish" data-action="del" data-id="${j.id}">Delete</button>
      </td>
    `;
    tbody.appendChild(tr);
  });

  tbody.querySelectorAll("button[data-action='edit']").forEach((b) => {
    b.addEventListener("click", () => {
      const id = Number(b.dataset.id);
      const job = jobs.find((x) => x.id === id);
      if (!job) return;
      $("#job-id").value = String(job.id);
      $("#job-title").value = job.title;
      $("#job-desc").value = job.description || "";
      $("#job-skills").value = JSON.stringify(job.required_skills || [], null, 2);
      $("#job-status").textContent = "Editing job #" + job.id;
    });
  });

  tbody.querySelectorAll("button[data-action='del']").forEach((b) => {
    b.addEventListener("click", async () => {
      if (!confirm("Delete this job?")) return;
      const id = b.dataset.id;
      $("#job-status").textContent = "";
      try {
        await apiSend(`/api/admin/jobs/${id}`, { method: "DELETE" });
        await loadJobs();
        $("#job-status").textContent = "Deleted.";
      } catch (err) {
        $("#job-status").textContent = err.message;
        $("#job-status").classList.add("is-error");
      }
    });
  });
}

async function loadCandidates() {
  const box = $("#candidates-body");
  box.innerHTML = "Loading…";
  const { candidates } = await apiGet("/api/admin/candidates");
  box.innerHTML = "";
  if (!candidates.length) {
    box.textContent = "No candidates yet.";
    return;
  }
  candidates.forEach((c) => {
    const div = document.createElement("div");
    div.className = "candidate";
    const name = c.display_name || "Unnamed";
    const best = c.best_match
      ? `${c.best_match.title} · ${c.best_match.match_percentage}%`
      : "—";
    div.innerHTML = `
      <h3>${escapeHtml(name)}</h3>
      <div class="muted small">${escapeHtml(c.original_filename || "")}</div>
      <div class="small">Best match: ${escapeHtml(best)}</div>
      <div class="small muted">Skills: ${(c.extracted_skills || []).map(escapeHtml).join(", ") || "—"}</div>
    `;
    box.appendChild(div);
  });
}

$("#job-form")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const st = $("#job-status");
  st.textContent = "";
  st.classList.remove("is-error");
  let skills;
  try {
    skills = JSON.parse($("#job-skills").value);
  } catch {
    st.textContent = "Skills must be valid JSON array.";
    st.classList.add("is-error");
    return;
  }
  if (!Array.isArray(skills)) {
    st.textContent = "Skills must be a JSON array.";
    st.classList.add("is-error");
    return;
  }
  const payload = {
    title: $("#job-title").value.trim(),
    description: $("#job-desc").value.trim(),
    required_skills: skills,
  };
  const id = $("#job-id").value.trim();
  try {
    if (id) {
      await apiSend(`/api/admin/jobs/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      st.textContent = "Job updated.";
    } else {
      await apiSend("/api/admin/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      st.textContent = "Job created.";
    }
    resetJobForm();
    await loadJobs();
  } catch (err) {
    st.textContent = err.message;
    st.classList.add("is-error");
  }
});

$("#job-reset")?.addEventListener("click", () => {
  resetJobForm();
  $("#job-status").textContent = "";
});

$("#refresh-admin")?.addEventListener("click", async () => {
  try {
    await loadCandidates();
    await loadJobs();
  } catch (e) {
    $("#job-status").textContent = e.message;
    $("#job-status").classList.add("is-error");
  }
});

document.addEventListener("DOMContentLoaded", async () => {
  try {
    await loadJobs();
  } catch {
    /* server may be down */
  }
});
