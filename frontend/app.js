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

// --- Sehir otomatik tamamlama ---------------------------------------------
let destTimer = null;

function hideSuggestions() {
  el("destination-suggestions").classList.add("hidden");
}

function pickDestination(code, label) {
  el("destination").value = code;
  el("destination-search").value = label;
  el("destination-hint").textContent = `Secilen hedef kodu: ${code}`;
  hideSuggestions();
}

async function fetchDestinations(q) {
  const box = el("destination-suggestions");
  try {
    const r = await fetch(`${API}/api/destinations?q=${encodeURIComponent(q)}`);
    const d = await r.json();
    const items = d.destinations || [];
    if (!items.length) {
      hideSuggestions();
      return;
    }
    box.innerHTML = items
      .map(
        (it) => `
        <div class="suggestion" data-code="${it.code}" data-label="${it.name} (${it.code})">
          <span class="s-name">${it.name}</span>
          <span class="s-meta">${it.country || ""} &middot; ${it.code}</span>
        </div>`
      )
      .join("");
    box.classList.remove("hidden");
    box.querySelectorAll(".suggestion").forEach((s) =>
      s.addEventListener("mousedown", (ev) => {
        ev.preventDefault();
        pickDestination(s.dataset.code, s.dataset.label);
      })
    );
  } catch (e) {
    hideSuggestions();
  }
}

function onDestinationInput(e) {
  const v = e.target.value.trim();
  // Kullanici serbest yazarken kodu da guncel tut: 3 harfli kod yazildiysa dogrudan kullan.
  el("destination").value = /^[A-Za-z]{3}$/.test(v) ? v.toUpperCase() : "";
  el("destination-hint").textContent = "Sehir adini yazip listeden secin (kod otomatik gelir).";
  clearTimeout(destTimer);
  if (v.length < 2) {
    hideSuggestions();
    return;
  }
  destTimer = setTimeout(() => fetchDestinations(v), 200);
}

// --- Arama ----------------------------------------------------------------
async function doSearch(e) {
  e.preventDefault();
  el("search-error").textContent = "";

  if (!el("destination").value) {
    el("search-error").textContent =
      "Lutfen listeden bir sehir secin veya 3 harfli hedef kodunu yazin (orn. IST).";
    return;
  }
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
    check_in: el("check-in").value,
    check_out: el("check-out").value,
  };

  try {
    const r = await fetch(`${API}/api/book`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Rezervasyon basarisiz");
    renderVoucher(d);
  } catch (err) {
    el("booking-error").textContent = err.message;
  }
}

// --- Voucher (rezervasyon belgesi) ----------------------------------------
function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

function fmtDate(v) {
  if (!v) return "-";
  const d = new Date(v);
  if (isNaN(d)) return String(v);
  return d.toLocaleDateString("tr-TR", { day: "2-digit", month: "long", year: "numeric" });
}

function nightsBetween(a, b) {
  const d1 = new Date(a);
  const d2 = new Date(b);
  if (isNaN(d1) || isNaN(d2)) return null;
  return Math.max(0, Math.round((d2 - d1) / 86400000));
}

function renderVoucher(data) {
  const b = (data && data.booking) || data || {};
  const hotel = b.hotel || {};
  const rooms = hotel.rooms || [];
  const currency = b.currency || hotel.currency || "EUR";
  const total = b.totalNet ?? hotel.totalNet ?? "";
  const pending = b.pendingAmount;
  const isDemo = String(b.reference || "").toUpperCase().startsWith("DEMO");
  const nights = nightsBetween(hotel.checkIn, hotel.checkOut);

  // Oda satirlari (her oda tipi + fiyat paketi)
  let roomRows = "";
  let totalRoomCount = 0;
  rooms.forEach((room) => {
    (room.rates || []).forEach((rt) => {
      const cnt = parseInt(rt.rooms || 0, 10) || 0;
      totalRoomCount += cnt;
      const pax = [rt.adults ? `${rt.adults} yetiskin` : "", rt.children ? `${rt.children} cocuk` : ""]
        .filter(Boolean)
        .join(" + ") || "-";
      roomRows += `
        <tr>
          <td>${esc(room.name || room.code || "-")}</td>
          <td>${esc(rt.boardName || "-")}</td>
          <td class="num">${cnt}</td>
          <td>${esc(pax)}</td>
          <td class="num">${esc(Number(rt.net).toFixed ? Number(rt.net).toFixed(2) : rt.net)} ${esc(currency)}</td>
        </tr>`;
    });
  });
  if (!roomRows) {
    roomRows = `<tr><td colspan="5">Oda detayi bulunamadi.</td></tr>`;
  }

  // Iptal politikasi (varsa ilk odadan)
  let cancelNote = "";
  const firstRate = rooms[0] && rooms[0].rates && rooms[0].rates[0];
  const cp = firstRate && firstRate.cancellationPolicies && firstRate.cancellationPolicies[0];
  if (cp) {
    cancelNote = `<p class="voucher-note">Iptal kosulu: <strong>${fmtDate(cp.from)}</strong> tarihinden sonra <strong>${esc(cp.amount)} ${esc(currency)}</strong> ceza uygulanir.</p>`;
  }

  const holderName = `${(b.holder && b.holder.name) || ""} ${(b.holder && b.holder.surname) || ""}`.trim() || "-";
  const location = [hotel.zoneName, hotel.destinationName].filter(Boolean).join(", ") || "-";
  const supplier = (hotel.supplier && hotel.supplier.name) || "";

  const html = `
    <div class="voucher-doc">
      <div class="voucher-top">
        <div>
          <div class="voucher-brand">Grup Otel Rezervasyonu</div>
          <div class="voucher-title">REZERVASYON VOUCHER</div>
        </div>
        <div class="voucher-status">
          <span class="status-pill">${esc(b.status || "CONFIRMED")}</span>
          ${isDemo ? '<span class="demo-pill">DEMO</span>' : ""}
        </div>
      </div>

      <div class="voucher-ref">
        <div><span class="lbl">Rezervasyon No</span><span class="val big">${esc(b.reference || "-")}</span></div>
        <div><span class="lbl">Musteri Referansi</span><span class="val">${esc(b.clientReference || "-")}</span></div>
        <div><span class="lbl">Olusturma Tarihi</span><span class="val">${fmtDate(b.creationDate)}</span></div>
      </div>

      <div class="voucher-hotel">
        <h3>${esc(hotel.name || "-")} ${hotel.categoryName ? `<span class="cat">${esc(hotel.categoryName)}</span>` : ""}</h3>
        <div class="voucher-grid">
          <div><span class="lbl">Konum</span><span class="val">${esc(location)}</span></div>
          <div><span class="lbl">Kayitli Kisi</span><span class="val">${esc(holderName)}</span></div>
          <div><span class="lbl">Giris</span><span class="val">${fmtDate(hotel.checkIn)}</span></div>
          <div><span class="lbl">Cikis</span><span class="val">${fmtDate(hotel.checkOut)}</span></div>
          <div><span class="lbl">Gece</span><span class="val">${nights == null ? "-" : nights}</span></div>
          <div><span class="lbl">Toplam Oda</span><span class="val">${totalRoomCount}</span></div>
        </div>
      </div>

      <table class="voucher-table">
        <thead>
          <tr><th>Oda Tipi</th><th>Pansiyon</th><th class="num">Oda</th><th>Kisi/oda</th><th class="num">Tutar</th></tr>
        </thead>
        <tbody>${roomRows}</tbody>
      </table>

      ${cancelNote}

      <div class="voucher-total">
        <div class="tot-line"><span>Toplam Tutar (net)</span><span class="tot-amount">${esc(Number(total).toFixed ? Number(total).toFixed(2) : total)} ${esc(currency)}</span></div>
        ${pending != null ? `<div class="tot-line muted-line"><span>Odenecek Tutar</span><span>${esc(Number(pending).toFixed ? Number(pending).toFixed(2) : pending)} ${esc(currency)}</span></div>` : ""}
      </div>

      ${supplier ? `<p class="voucher-supplier">Tedarikci: ${esc(supplier)}</p>` : ""}
      <p class="voucher-foot">Bu belge otomatik olarak olusturulmustur.${isDemo ? " DEMO modunda uretilmistir (gercek rezervasyon degildir)." : ""}</p>
    </div>

    <div class="voucher-actions no-print">
      <button type="button" id="print-voucher">Yazdir / PDF</button>
      <button type="button" id="new-booking" class="secondary">Yeni Rezervasyon</button>
    </div>
  `;

  const v = el("voucher");
  v.innerHTML = html;
  v.classList.remove("hidden");

  const raw = el("raw-json");
  el("booking-result").textContent = JSON.stringify(data, null, 2);
  raw.classList.remove("hidden");

  el("print-voucher").addEventListener("click", () => window.print());
  el("new-booking").addEventListener("click", () => {
    v.classList.add("hidden");
    raw.classList.add("hidden");
    el("booking-section").classList.add("hidden");
    selectedRate = null;
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  v.scrollIntoView({ behavior: "smooth" });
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

  // Sehir otomatik tamamlama
  el("destination-search").value = "Istanbul (IST)";
  el("destination").value = "IST";
  el("destination-search").addEventListener("input", onDestinationInput);
  el("destination-search").addEventListener("focus", (e) => {
    if (e.target.value.trim().length >= 2) fetchDestinations(e.target.value.trim());
  });
  el("destination-search").addEventListener("blur", () => setTimeout(hideSuggestions, 150));

  el("search-form").addEventListener("submit", doSearch);
  el("booking-form").addEventListener("submit", doBook);
  loadHealth();
}

document.addEventListener("DOMContentLoaded", init);
