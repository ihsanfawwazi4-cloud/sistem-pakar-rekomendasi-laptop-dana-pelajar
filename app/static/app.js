const PRESETS = {
  student: {
    budget: { code: "G01", cf: 1.0 },
    items: { G05: 1.0, G11: 0.8, G12: 0.8 },
  },
  developer: {
    budget: { code: "G02", cf: 1.0 },
    items: { G06: 1.0, G16: 0.8, G18: 0.8 },
  },
  creator: {
    budget: { code: "G03", cf: 1.0 },
    items: { G08: 0.8, G09: 1.0, G14: 1.0 },
  },
  gamer: {
    budget: { code: "G03", cf: 1.0 },
    items: { G10: 1.0, G15: 1.0, G13: 0.8 },
  },
  mac: {
    budget: { code: "G03", cf: 1.0 },
    items: { G06: 0.8, G11: 1.0, G12: 1.0, G17: 1.0 },
  },
};

let kbData = null;

function createCertaintySelect(factCode, defaultValue = 1.0, disabled = true) {
  const select = document.createElement("select");
  select.className = "cf-select";
  select.dataset.cfFor = factCode;
  select.disabled = disabled;

  const levels = kbData?.certainty_levels || [
    { label: "Sangat Yakin", value: 1.0 },
    { label: "Yakin", value: 0.8 },
    { label: "Cukup Yakin", value: 0.6 },
    { label: "Kurang Yakin", value: 0.4 },
  ];

  levels.forEach((lvl) => {
    const opt = document.createElement("option");
    opt.value = String(lvl.value);
    opt.textContent = `${lvl.label} (${lvl.value})`;
    if (Number(lvl.value) === Number(defaultValue)) {
      opt.selected = true;
    }
    select.appendChild(opt);
  });

  return select;
}

function renderFacts() {
  const budgetContainer = document.getElementById("budget-container");
  const activityContainer = document.getElementById("activity-container");
  const prefContainer = document.getElementById("preference-container");

  budgetContainer.innerHTML = "";
  activityContainer.innerHTML = "";
  prefContainer.innerHTML = "";

  // Opsi "Belum ditentukan" pada anggaran agar user bisa reset pilihan radio.
  const noneRow = document.createElement("div");
  noneRow.className = "fact-item";
  noneRow.innerHTML = `
    <label class="fact-left">
      <input type="radio" name="budget_choice" value="" checked />
      <div>
        <span class="fact-name">Tidak Memilih Anggaran</span>
        <span class="fact-desc">Biarkan sistem menilai dari kebutuhan aktivitas saja.</span>
      </div>
    </label>
  `;
  budgetContainer.appendChild(noneRow);

  kbData.facts.forEach((fact) => {
    const isBudget = fact.category === "budget";
    const row = document.createElement("div");
    row.className = "fact-item";
    row.dataset.factRow = fact.code;

    const label = document.createElement("label");
    label.className = "fact-left";

    const input = document.createElement("input");
    input.type = isBudget ? "radio" : "checkbox";
    if (isBudget) {
      input.name = "budget_choice";
    }
    input.value = fact.code;
    input.dataset.factCode = fact.code;

    const textWrap = document.createElement("div");
    textWrap.innerHTML = `
      <span class="fact-name"><span class="fact-code">${fact.code}</span>${fact.name}</span>
      <span class="fact-desc">${fact.description}</span>
    `;

    label.appendChild(input);
    label.appendChild(textWrap);

    const select = createCertaintySelect(fact.code, 1.0, true);
    row.appendChild(label);
    row.appendChild(select);

    if (isBudget) {
      budgetContainer.appendChild(row);
    } else if (fact.category === "activity") {
      activityContainer.appendChild(row);
    } else {
      prefContainer.appendChild(row);
    }
  });

  bindFactSync();
}

function syncVisualStates() {
  document.querySelectorAll("[data-fact-row]").forEach((row) => {
    const code = row.dataset.factRow;
    const input = row.querySelector(`input[data-fact-code="${code}"]`);
    const select = row.querySelector(`select[data-cf-for="${code}"]`);
    const active = Boolean(input && input.checked);
    row.classList.toggle("selected", active);
    if (select) {
      select.disabled = !active;
    }
  });
}

function bindFactSync() {
  document.querySelectorAll('input[name="budget_choice"], input[type="checkbox"]').forEach((el) => {
    el.addEventListener("change", syncVisualStates);
  });
  syncVisualStates();
}

function resetForm() {
  const noneRadio = document.querySelector('input[name="budget_choice"][value=""]');
  if (noneRadio) noneRadio.checked = true;
  document.querySelectorAll('input[type="checkbox"][data-fact-code]').forEach((cb) => {
    cb.checked = false;
  });
  document.querySelectorAll("select[data-cf-for]").forEach((sel) => {
    sel.value = "1";
  });
  syncVisualStates();
  hideError();
}

function applyPreset(presetKey) {
  const preset = PRESETS[presetKey];
  if (!preset) return;
  resetForm();

  if (preset.budget) {
    const radio = document.querySelector(
      `input[name="budget_choice"][value="${preset.budget.code}"]`
    );
    const sel = document.querySelector(`select[data-cf-for="${preset.budget.code}"]`);
    if (radio) radio.checked = true;
    if (sel) sel.value = String(preset.budget.cf);
  }

  Object.entries(preset.items).forEach(([code, cf]) => {
    const cb = document.querySelector(`input[type="checkbox"][data-fact-code="${code}"]`);
    const sel = document.querySelector(`select[data-cf-for="${code}"]`);
    if (cb) cb.checked = true;
    if (sel) sel.value = String(cf);
  });

  syncVisualStates();
  submitConsultation();
}

function showError(message) {
  const box = document.getElementById("form-error");
  box.textContent = message;
  box.classList.remove("hidden");
}

function hideError() {
  const box = document.getElementById("form-error");
  box.textContent = "";
  box.classList.add("hidden");
}

function collectSelectedFacts() {
  const facts = {};
  const budgetRadio = document.querySelector('input[name="budget_choice"]:checked');
  if (budgetRadio && budgetRadio.value) {
    const sel = document.querySelector(`select[data-cf-for="${budgetRadio.value}"]`);
    facts[budgetRadio.value] = sel ? Number(sel.value) : 1.0;
  }

  document.querySelectorAll('input[type="checkbox"][data-fact-code]:checked').forEach((cb) => {
    const code = cb.dataset.factCode;
    const sel = document.querySelector(`select[data-cf-for="${code}"]`);
    facts[code] = sel ? Number(sel.value) : 1.0;
  });

  return facts;
}

function renderResults(data) {
  document.getElementById("empty-state").classList.add("hidden");
  document.getElementById("results-container").classList.remove("hidden");

  const statusBadge = document.getElementById("status-badge");
  const isSuccess = data.status === "success";
  statusBadge.textContent = isSuccess ? "Rekomendasi Ditemukan" : "Belum Ada Kecocokan";
  statusBadge.className = `badge ${isSuccess ? "badge-success" : "badge-warn"}`;

  document.getElementById("summary-message").textContent = data.message;
  document.getElementById("iter-count").textContent = String(data.iterations);

  const recList = document.getElementById("recommendations-list");
  recList.innerHTML = "";

  if (data.recommendations.length === 0) {
    const emptyCard = document.createElement("div");
    emptyCard.className = "card";
    emptyCard.innerHTML = `
      <h3>Tidak Ada Kategori Laptop yang Cocok</h3>
      <p class="muted">
        Kombinasi fakta yang dipilih belum memicu aturan rekomendasi final.
        Tambahkan kriteria anggaran dan minimal satu aktivitas penggunaan.
      </p>
    `;
    recList.appendChild(emptyCard);
  } else {
    data.recommendations.forEach((rec, index) => {
      const card = document.createElement("article");
      card.className = `card rec-card ${index === 0 ? "top-rank" : ""}`;
      card.innerHTML = `
        <div class="rec-header">
          <div>
            <div class="rec-rank">Peringkat #${index + 1} • ${rec.confidence_label}</div>
            <h3>${rec.title} <span class="fact-code">${rec.code}</span></h3>
            <p class="muted">Kisaran Harga: <strong>${rec.price_range}</strong></p>
          </div>
          <div class="rec-score">
            <div class="rec-percent">${rec.percentage}%</div>
            <div class="rec-cf-sub">CF Gabungan: ${rec.cf}</div>
          </div>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width: ${Math.min(100, Math.max(4, rec.percentage))}%"></div>
        </div>
        <p>${rec.summary}</p>
        <div class="specs-grid">
          <div class="spec-box"><div class="spec-key">Prosesor</div><div class="spec-val">${rec.specs.cpu}</div></div>
          <div class="spec-box"><div class="spec-key">RAM</div><div class="spec-val">${rec.specs.ram}</div></div>
          <div class="spec-box"><div class="spec-key">Storage</div><div class="spec-val">${rec.specs.storage}</div></div>
          <div class="spec-box"><div class="spec-key">Grafis (GPU)</div><div class="spec-val">${rec.specs.gpu}</div></div>
          <div class="spec-box"><div class="spec-key">Layar</div><div class="spec-val">${rec.specs.display}</div></div>
        </div>
        <div class="examples-row">
          <span class="presets-label">Contoh Seri:</span>
          ${rec.examples.map((ex) => `<span class="example-tag">${ex}</span>`).join("")}
        </div>
      `;
      recList.appendChild(card);
    });
  }

  // Explanation Facility: Input facts
  const inputWrap = document.getElementById("explain-inputs");
  inputWrap.innerHTML = data.input_facts
    .map(
      (item) =>
        `<span class="fact-pill">${item.code} • ${item.name} (CF=${item.cf_user})</span>`
    )
    .join("");

  // Explanation Facility: Intermediate profiles
  const profilesWrap = document.getElementById("explain-profiles");
  if (data.derived_profiles.length === 0) {
    profilesWrap.innerHTML = `<p class="muted">Tidak ada profil antara yang aktif.</p>`;
  } else {
    profilesWrap.innerHTML = data.derived_profiles
      .map(
        (prof) => `
        <div class="profile-box">
          <strong>${prof.code} — ${prof.name}</strong>
          <div class="muted">CF = ${prof.cf} (${prof.percentage}%)</div>
          <div class="fact-desc">Aturan: ${prof.supporting_rules.join(", ")}</div>
        </div>
      `
      )
      .join("");
  }

  // Explanation Facility: Fired rules table
  const tbody = document.getElementById("fired-rules-tbody");
  if (data.fired_rules.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" class="muted">Belum ada aturan yang terpenuhi.</td></tr>`;
  } else {
    tbody.innerHTML = data.fired_rules
      .map((rule) => {
        const condText = rule.conditions
          .map((c) => `${c.code}(${c.cf})`)
          .join(` ${rule.operator} `);
        const cfClass = rule.cf_rule_result >= 0 ? "cf-pos" : "cf-neg";
        return `
          <tr>
            <td><code>${rule.rule_id}</code></td>
            <td>Iterasi ${rule.iteration} (Tahap ${rule.stage})</td>
            <td>${condText}</td>
            <td>${rule.cf_premise}</td>
            <td>${rule.cf_expert}</td>
            <td class="${cfClass}">${rule.cf_rule_result}</td>
            <td><strong>${rule.conclusion} — ${rule.conclusion_name}</strong><br/><span class="muted">${rule.explanation}</span></td>
          </tr>
        `;
      })
      .join("");
  }

  // Suppressed / penalized recommendations
  const supSection = document.getElementById("suppressed-section");
  const supList = document.getElementById("suppressed-list");
  if (data.suppressed_recommendations && data.suppressed_recommendations.length > 0) {
    supSection.classList.remove("hidden");
    supList.innerHTML = data.suppressed_recommendations
      .map((item) => {
        const reasons = item.penalizing_rules.map((r) => `${r.rule_id}: ${r.explanation}`).join(" | ");
        return `
          <div class="suppressed-item">
            <strong>${item.code} — ${item.title}</strong> (CF akhir: ${item.cf})<br/>
            <span>${reasons || "Tertekan oleh aturan konflik kriteria."}</span>
          </div>
        `;
      })
      .join("");
  } else {
    supSection.classList.add("hidden");
    supList.innerHTML = "";
  }
}

async function submitConsultation(event) {
  if (event) event.preventDefault();
  hideError();

  const facts = collectSelectedFacts();
  if (Object.keys(facts).length === 0) {
    showError("Pilih minimal satu kriteria anggaran atau aktivitas sebelum menganalisis.");
    return;
  }

  try {
    const res = await fetch("/api/recommend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ facts }),
    });
    const data = await res.json();
    if (!res.ok) {
      showError(data.error || "Terjadi kesalahan saat memproses rekomendasi.");
      return;
    }
    renderResults(data);
  } catch (err) {
    showError("Tidak dapat terhubung ke server sistem pakar.");
  }
}

async function init() {
  try {
    const res = await fetch("/api/knowledge-base");
    kbData = await res.json();
    document.getElementById("stat-facts").textContent = String(kbData.facts.length);
    document.getElementById("stat-rules").textContent = String(kbData.rules_count);
    document.getElementById("stat-recs").textContent = String(kbData.recommendations.length);
    renderFacts();
  } catch (err) {
    showError("Gagal memuat basis pengetahuan dari server.");
  }

  document.getElementById("consult-form").addEventListener("submit", submitConsultation);
  document.getElementById("btn-reset").addEventListener("click", resetForm);
  document.querySelectorAll(".chip[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  });
}

document.addEventListener("DOMContentLoaded", init);
