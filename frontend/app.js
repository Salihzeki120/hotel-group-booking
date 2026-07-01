const API = ""; // ayni sunucudan servis ediliyor

const el = (id) => document.getElementById(id);
let selectedRate = null;

// --- Yardimci: tarih varsayilanlari ---------------------------------------
function isoDate(offsetDays) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}

// --- Oda gruplari (occupancies) -------------------------------------------
function occupancyRow(rooms = 10, adults = 2, children = 0) {
  const row = document.createElement("div");
  row.className = "occupancy-row";
  row.innerHTML = `
    <label>Oda sayisi<input type="number" min="1" value="${rooms}" class="occ-rooms" /></label>
    <label>Yetiskin/oda<input type="number" min="1" value="${adults}" class="occ-adults" /></label>
    <label>Cocuk/oda<input type="number" min="0" value="${children}" class="occ-children" /></label>
    <button type="button" class="remove-occ">Sil</button>
  `;
  row.querySelector(".remove-occ").addEventListener("click", () => {
    row.remove();
    updateTotal();
  });
  row.querySelectorAll(".occ-rooms").forEach((i) =>
    i.addEventListener("input", updateTotal)
  );
  return row;
}

function readOccupancies() {
  return [...document.querySelectorAll(".occupancy-row")].map((row) => ({
    rooms: parseInt(row.querySelector(".occ-rooms").value || "0", 10),
    adults: parseInt(row.querySelector(".occ-adults").value || "0", 10),
    children: parseInt(row.querySelector(".occ-children").value || "0", 10),
  }));
}

function updateTotal() {
  const total = readOccupancies().reduce((s, o) => s + (o.rooms || 0), 0);
  el("total-rooms").textContent = total;
}

// --- Mod rozeti -----------------------------------------------------------
async function loadHealth() {
  try {
    const r = await fetch(`${API}/api/health`);
    const d = await r.json();
    const badge = el("mode-badge");
    if (d.demo_mode) {
      badge.textContent = `DEMO MOD (mock veri) - min ${d.min_rooms} oda`;
      badge.className = "badge demo";
    } else {
      badge.textContent = `CANLI - Hotelbeds baglantisi aktif - min ${d.min_rooms} oda`;
      badge.className = "badge live";
    }
  } catch (e) {
    el("mode-badge").textContent = "Sunucuya ulasilamadi";
  }
}

// --- Arama ----------------------------------------------------------------
async function doSearch(e) {
  e.preventDefault();
  el("search-error").textContent = "";
  el("search-btn").disabled = true;
  el("search-btn").textContent = "Sorgulaniyor...";

  const payload = {
    destination: el("destination").value.trim(),
    check_in: el("check-in").value,
    check_out: el("check-out").value,
    occupancies: readOccupancies(),
  };

  try {
    const r = await fetch(`${API}/api/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Arama basarisiz");
    renderResults(d);
  } catch (err) {
    el("search-error").textContent = err.message;
  } finally {
    el("search-btn").disabled = false;
    el("search-btn").textContent = "Musaitlik & Fiyat Sorgula";
  }
}

function renderResults(data) {
  const section = el("results-section");
  section.classList.remove("hidden");
  el("results-meta").textContent = `${data.hotels.length} otel bulundu - ${data.total_rooms_requested} oda talebi (${data.check_in} -> ${data.check_out})${data.demo_mode ? " [DEMO]" : ""}`;

  const wrap = el("results");
  wrap.innerHTML = "";
  if (!data.hotels.length) {
    wrap.innerHTML = "<p>Talebi karsilayacak musait otel bulunamadi.</p>";
    return;
  }

  data.hotels.forEach((h) => {
    const card = document.createElement("div");
    card.className = "hotel";
    const rates = h.rates
      .map(
        (rt) => `
      <div class="rate">
        <div>
          <span class="tag">${rt.room_name}</span>
          <span class="tag">${rt.board_name}</span>
          <span class="meta">${rt.rooms} oda musait</span>
        </div>
        <div>
          <span class="price">${rt.net.toFixed(2)} ${rt.currency}</span>
          <button data-key="${rt.rate_key}" data-hotel="${h.name}" data-net="${rt.net}" data-cur="${rt.currency}">Sec</button>
        </div>
      </div>`
      )
      .join("");
    card.innerHTML = `
      <div class="hotel-head">
        <div>
          <h3>${h.name}</h3>
          <div class="meta">${h.category || ""} &middot; ${h.zone_name || ""}, ${h.destination_name || ""}</div>
        </div>
        <div class="price">${h.min_rate.toFixed(2)} ${h.currency}<div class="meta">oda basi (net, en dusuk)</div></div>
      </div>
      <div class="meta">Toplam musait oda: <strong>${h.available_rooms}</strong></div>
      ${rates}
    `;
    wrap.appendChild(card);
  });

  wrap.querySelectorAll(".rate button").forEach((b) =>
    b.addEventListener("click", () => selectRate(b.dataset))
  );
}

// --- Fiyat kontrolu + rezervasyon -----------------------------------------
async function selectRate(ds) {
  selectedRate = ds.key;
  el("booking-section").classList.remove("hidden");
  el("booking-result").classList.add("hidden");
  el("booking-error").textContent = "";
  el("booking-context").textContent = "Fiyat dogrulaniyor...";

  try {
    const r = await fetch(`${API}/api/checkrate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rate_key: ds.key }),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Fiyat kontrolu basarisiz");
    el("booking-context").textContent = `${ds.hotel} - secilen oda paketi dogrulandi (${ds.net} ${ds.cur}). Rezervasyonu tamamlayin.`;
  } catch (err) {
    el("booking-context").textContent = "";
    el("booking-error").textContent = err.message;
  }
  el("booking-section").scrollIntoView({ behavior: "smooth" });
}

async function doBook(e) {
  e.preventDefault();
  el("booking-error").textContent = "";
  if (!selectedRate) {
    el("booking-error").textContent = "Once bir oda paketi secin.";
    return;
  }

  // Grup rezervasyonu: her oda icin bir pax olusturuyoruz.
  const totalRooms = readOccupancies().reduce((s, o) => s + o.rooms, 0);
  const rooms = [];
  for (let i = 1; i <= totalRooms; i++) {
    rooms.push({ room_id: i, type: "AD", name: `Misafir${i}`, surname: "Grup" });
  }

  const payload = {
    holder: { name: el("holder-name").value, surname: el("holder-surname").value },
    rate_key: selectedRate,
    rooms,
    client_reference: "GROUP-" + Date.now(),
  };

  try {
    const r = await fetch(`${API}/api/book`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Rezervasyon basarisiz");
    const out = el("booking-result");
    out.textContent = JSON.stringify(d, null, 2);
    out.classList.remove("hidden");
  } catch (err) {
    el("booking-error").textContent = err.message;
  }
}

// --- Baslangic ------------------------------------------------------------
function init() {
  el("check-in").value = isoDate(30);
  el("check-out").value = isoDate(33);
  el("occupancies").appendChild(occupancyRow());
  updateTotal();
  el("add-occupancy").addEventListener("click", () => {
    el("occupancies").appendChild(occupancyRow(1, 2, 0));
    updateTotal();
  });
  el("search-form").addEventListener("submit", doSearch);
  el("booking-form").addEventListener("submit", doBook);
  loadHealth();
}

document.addEventListener("DOMContentLoaded", init);
