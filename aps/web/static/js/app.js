/**
 * APS Platform - Shared Client Application Core
 * Shared helpers: Currency formatting, Modals, Shopee Cookie, Product Detail PDP, Watch Item registration.
 */

// Escape HTML utility for safe attribute and DOM rendering
function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

// Format Rupiah
function formatIDR(val) {
  if (val === null || val === undefined || val === "") return "-";
  return "Rp " + Math.round(Number(val)).toLocaleString("id-ID");
}

// Render Data Freshness Badge
function renderFreshnessBadge(isoDate) {
  if (!isoDate) return '<span class="text-slate-400 text-[10px]">-</span>';
  const dt = new Date(isoDate);
  const diffHours = (new Date() - dt) / (1000 * 60 * 60);

  let color = "bg-emerald-50 text-emerald-700 border-emerald-200/80";
  let label = "Segar (<6 jam)";

  if (diffHours > 24) {
    color = "bg-rose-50 text-rose-700 border-rose-200/80";
    label = "Kadaluwarsa (>24 jam)";
  } else if (diffHours > 6) {
    color = "bg-amber-50 text-amber-700 border-amber-200/80";
    label = "Kemarin (6-24 jam)";
  }

  return `<span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold border ${color}">
            <span class="w-1.5 h-1.5 rounded-full bg-current mr-1"></span> ${label}
          </span>`;
}

let activeShopeeQRSessionId = null;
let shopeeQRPollTimer = null;

// Modal Shopee Cookie
function openShopeeCookieModal() {
  const m = document.getElementById("shopee-cookie-modal");
  if (m) m.classList.remove("hidden");
}

function stopShopeeQRPolling() {
  if (shopeeQRPollTimer) {
    clearInterval(shopeeQRPollTimer);
    shopeeQRPollTimer = null;
  }
  if (activeShopeeQRSessionId) {
    const sid = activeShopeeQRSessionId;
    activeShopeeQRSessionId = null;
    fetch("/api/v1/settings/shopee-qr/cancel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sid })
    }).catch(() => {});
  }
}

function closeShopeeCookieModal() {
  stopShopeeQRPolling();
  const m = document.getElementById("shopee-cookie-modal");
  if (m) m.classList.add("hidden");
}

const APS_CACHE_TTL_MS = 20000;

function showApsToast(message, type = "success") {
  let container = document.getElementById("aps-toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "aps-toast-container";
    container.className = "fixed bottom-5 right-5 z-[95] flex flex-col gap-2 pointer-events-none max-w-sm";
    document.body.appendChild(container);
  }
  const toast = document.createElement("div");
  const isErr = type === "error";
  const isWarn = type === "warning";
  const tone = isErr
    ? "bg-rose-950 text-white border-rose-700"
    : (isWarn ? "bg-amber-950 text-white border-amber-700" : "bg-slate-900 text-white border-emerald-500/50");
  const icon = isErr
    ? "fa-solid fa-circle-exclamation text-rose-400"
    : (isWarn ? "fa-solid fa-triangle-exclamation text-amber-400" : "fa-solid fa-circle-check text-emerald-400");
  toast.className = `pointer-events-auto px-4 py-2.5 rounded-xl border shadow-xl text-xs font-semibold flex items-center space-x-2.5 transition-all duration-200 opacity-0 translate-y-2 ${tone}`;
  toast.innerHTML = `<i class="${icon} shrink-0"></i><span>${escapeHtml(message)}</span>`;
  container.appendChild(toast);
  requestAnimationFrame(() => {
    toast.classList.remove("opacity-0", "translate-y-2");
  });
  setTimeout(() => {
    toast.classList.add("opacity-0", "translate-y-2");
    setTimeout(() => toast.remove(), 220);
  }, 2600);
}

function invalidateApsUiCache() {
  try {
    sessionStorage.removeItem("aps_cache_badges");
    sessionStorage.removeItem("aps_cache_shopee");
  } catch (e) {}
}

function _readUiCache(key) {
  try {
    const raw = sessionStorage.getItem(key);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (Date.now() - (parsed.ts || 0) < APS_CACHE_TTL_MS) return parsed.data;
  } catch (e) {}
  return null;
}

function _writeUiCache(key, data) {
  try {
    sessionStorage.setItem(key, JSON.stringify({ ts: Date.now(), data }));
  } catch (e) {}
}

function _applyShopeeStatusUI(data) {
  const cfg = data && data.configured;
  const badge = document.getElementById("badge-shopee-status");
  const pills = [
    document.getElementById("pill-shopee-status"),
    document.getElementById("pill-shopee-comparator")
  ].filter(Boolean);
  if (cfg) {
    if (badge) {
      badge.className = "px-1.5 py-0.5 rounded text-[9px] font-semibold bg-emerald-100 text-emerald-800";
      badge.innerText = "Aktif (" + data.cookie_count + ")";
    }
    pills.forEach(pill => {
      pill.className = "inline-flex items-center px-2.5 py-1 rounded-full font-medium bg-emerald-50 text-emerald-700 border border-emerald-200/70 text-[11px]";
      pill.innerHTML = '<span class="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1.5"></span> Shopee (Live)';
    });
  } else {
    if (badge) {
      badge.className = "px-1.5 py-0.5 rounded text-[9px] font-semibold bg-amber-100 text-amber-800";
      badge.innerText = "Belum Login";
    }
    pills.forEach(pill => {
      pill.className = "inline-flex items-center px-2.5 py-1 rounded-full font-medium bg-amber-50 text-amber-700 border border-amber-200/70 text-[11px]";
      pill.innerHTML = '<span class="w-1.5 h-1.5 rounded-full bg-amber-500 mr-1.5"></span> Shopee (Standby)';
    });
  }
}

async function checkShopeeCookieStatus(forceRefresh = false) {
  try {
    if (!forceRefresh) {
      const cached = _readUiCache("aps_cache_shopee");
      if (cached) {
        _applyShopeeStatusUI(cached);
        return;
      }
    }
    const res = await fetch("/api/v1/settings/shopee-status");
    const json = await res.json();
    if (json && json.data) {
      _writeUiCache("aps_cache_shopee", json.data);
      _applyShopeeStatusUI(json.data);
    }
  } catch (e) {}
}

function _renderQRState(data) {
  const box = document.getElementById("shopee-qr-box");
  const img = document.getElementById("shopee-qr-img");
  const statusWrap = document.getElementById("shopee-qr-status-wrap");
  const statusText = document.getElementById("shopee-qr-status-text");
  const spinner = document.getElementById("shopee-qr-spinner");

  if (box) box.classList.remove("hidden");
  if (data.qr_image && img && img.getAttribute("src") !== data.qr_image) {
    img.src = data.qr_image;
    img.classList.remove("hidden");
  }
  if (statusText && data.message) {
    statusText.innerText = data.message;
  }

  if (data.status === "success") {
    if (spinner) spinner.className = "fa-solid fa-circle-check text-emerald-600";
    if (statusWrap) statusWrap.className = "flex items-center space-x-1.5 text-xs font-bold text-emerald-700 text-center";
  } else if (data.status === "blocked_captcha" || data.status === "error" || data.status === "expired") {
    if (spinner) spinner.className = "fa-solid fa-triangle-exclamation text-rose-600";
    if (statusWrap) statusWrap.className = "flex items-center space-x-1.5 text-[11px] font-semibold text-rose-700 text-center";
  } else {
    if (spinner) spinner.className = "fa-solid fa-spinner fa-spin text-orange-600";
    if (statusWrap) statusWrap.className = "flex items-center space-x-1.5 text-[11px] font-semibold text-amber-900 text-center";
  }
}

async function startInAppShopeeQR() {
  stopShopeeQRPolling();
  const btn = document.getElementById("btn-auto-shopee");
  const txt = document.getElementById("btn-auto-shopee-text");
  const box = document.getElementById("shopee-qr-box");
  const img = document.getElementById("shopee-qr-img");
  if (btn) btn.disabled = true;
  if (txt) txt.innerText = "Memuat QR Code Shopee...";
  if (box) box.classList.remove("hidden");
  if (img) img.classList.add("hidden");
  _renderQRState({ status: "initializing", message: "Menghubungi Shopee untuk membuat QR Code..." });

  try {
    const res = await fetch("/api/v1/settings/shopee-qr/start", { method: "POST" });
    const json = await res.json();
    if (json.status === "error" && (!json.data || !json.data.qr_image)) {
      _renderQRState({ status: "error", message: (json.errors && json.errors.join(", ")) || "Gagal memuat QR Code Shopee." });
      return;
    }
    const data = json.data || {};
    activeShopeeQRSessionId = data.session_id;
    _renderQRState(data);

    shopeeQRPollTimer = setInterval(async () => {
      if (!activeShopeeQRSessionId) return;
      try {
        const pollRes = await fetch("/api/v1/settings/shopee-qr/status?session_id=" + encodeURIComponent(activeShopeeQRSessionId));
        const pollJson = await pollRes.json();
        const d = pollJson.data || {};
        _renderQRState(d);

        if (d.status === "success") {
          clearInterval(shopeeQRPollTimer);
          shopeeQRPollTimer = null;
          activeShopeeQRSessionId = null;
          checkShopeeCookieStatus(true);
          const chkShopee = document.getElementById("chk-shopee");
          if (chkShopee) chkShopee.checked = true;
          setTimeout(() => {
            closeShopeeCookieModal();
          }, 1200);
        } else if (d.status === "blocked_captcha" || d.status === "error" || d.status === "cancelled") {
          clearInterval(shopeeQRPollTimer);
          shopeeQRPollTimer = null;
        }
      } catch (e) {}
    }, 1500);
  } catch (err) {
    _renderQRState({ status: "error", message: "Gagal menghubungi server: " + err.message });
  } finally {
    if (btn) btn.disabled = false;
    if (txt) txt.innerText = "Tampilkan QR Code Shopee";
  }
}

async function refreshInAppShopeeQR() {
  if (!activeShopeeQRSessionId) {
    return startInAppShopeeQR();
  }
  _renderQRState({ status: "initializing", message: "Memuat ulang kode QR baru..." });
  try {
    await fetch("/api/v1/settings/shopee-qr/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: activeShopeeQRSessionId })
    });
  } catch (e) {
    startInAppShopeeQR();
  }
}

async function startDesktopShopeeLogin() {
  const btn = document.getElementById("btn-desktop-shopee");
  if (btn) btn.disabled = true;
  _renderQRState({ status: "initializing", message: "Mencoba membuka jendela browser desktop..." });

  try {
    const res = await fetch("/api/v1/settings/shopee-auto-login", { method: "POST" });
    let json = {};
    try {
      json = await res.json();
    } catch (e) {
      json = { status: "error", errors: ["Respon server tidak valid."] };
    }
    if (json.status === "success") {
      _renderQRState({ status: "success", message: "✅ Akun Shopee berhasil terhubung dari browser desktop!" });
      checkShopeeCookieStatus(true);
      const chkShopee = document.getElementById("chk-shopee");
      if (chkShopee) chkShopee.checked = true;
      setTimeout(() => closeShopeeCookieModal(), 1200);
    } else {
      const msg = json.errors ? json.errors.join(", ") : "Gagal membuka jendela browser desktop.";
      _renderQRState({ status: "error", message: msg });
    }
  } catch (err) {
    _renderQRState({ status: "error", message: "Error: " + err.message });
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function submitShopeeCookie(e) {
  if (e) e.preventDefault();
  const inputEl = document.getElementById("shopee-cookie-input");
  if (!inputEl) return;
  const val = inputEl.value.trim();
  const btn = document.getElementById("btn-save-shopee-cookie");
  if (btn) {
    btn.disabled = true;
    btn.innerText = "Menyimpan...";
  }

  try {
    const res = await fetch("/api/v1/settings/shopee-cookie", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cookies: val })
    });
    const json = await res.json();
    if (json.status === "success") {
      showApsToast("Cookie Shopee berhasil disimpan! Scraping Shopee kini aktif.");
      closeShopeeCookieModal();
      checkShopeeCookieStatus(true);
      const chkShopee = document.getElementById("chk-shopee");
      if (chkShopee) chkShopee.checked = true;
    } else {
      showApsToast("Gagal: " + (json.errors ? json.errors.join(", ") : "Format cookie tidak dikenali."), "error");
    }
  } catch (err) {
    alert("Error server: " + err.message);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerText = "Simpan Cookie Manual";
    }
  }
}

// Modal Product Detail & Variant (7 Pilar PDP)
function closeProductDetailModal() {
  const m = document.getElementById("product-detail-modal");
  if (m) m.classList.add("hidden");
}

async function openProductDetail(rawUrl, marketplace, itemIndex) {
  const url = decodeURIComponent(rawUrl);
  const modal = document.getElementById("product-detail-modal");
  const loading = document.getElementById("pdm-loading");
  const body = document.getElementById("pdm-body");

  if (!modal || !loading || !body) return;

  modal.classList.remove("hidden");
  document.getElementById("pdm-badge-platform").innerText = (marketplace || "tokopedia").toUpperCase();

  // 1. Cek apakah produk sudah ada di memori browser (lastSearchResults) untuk Instant Render (0ms latency)
  let preData = null;
  const searchCache = window.lastSearchResults || (typeof lastSearchResults !== "undefined" ? lastSearchResults : null);
  if (typeof itemIndex === "number" && searchCache && searchCache[itemIndex]) {
    preData = searchCache[itemIndex];
  } else if (searchCache && Array.isArray(searchCache)) {
    preData = searchCache.find(x => x.product_url === url || decodeURIComponent(x.product_url) === url || encodeURIComponent(x.product_url) === rawUrl);
  }

  if (preData) {
    document.getElementById("pdm-title").innerText = preData.name || "Produk Marketplace";
    document.getElementById("pdm-price").innerText = formatIDR(preData.price_current);
    document.getElementById("pdm-price-range").innerText = "";
    document.getElementById("pdm-store-name").innerText = preData.store_name || "Toko Penjual";
    document.getElementById("pdm-store-city").innerText = preData.store_city || "Indonesia";
    document.getElementById("pdm-btn-link").href = preData.product_url || url;

    // Preliminary variants
    const vContainer = document.getElementById("pdm-variants-container");
    if (preData.size_label) {
      vContainer.innerHTML = `
        <div class="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
          <span class="text-[11px] font-bold text-slate-700 uppercase tracking-wider block mb-2">Ukuran Terdeteksi</span>
          <span class="inline-flex items-center px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-800 shadow-xs">${preData.size_label}</span>
        </div>
      `;
    } else {
      vContainer.innerHTML = `<p class="text-xs text-slate-400 italic bg-slate-50 p-2.5 rounded-xl border border-slate-200/60">Sedang memuat rincian varian...</p>`;
    }

    // Preliminary specs
    const sContainer = document.getElementById("pdm-specs-container");
    sContainer.innerHTML = `
      <div class="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
        <p class="text-[10px] text-slate-400 font-semibold uppercase">Satuan</p>
        <p class="text-xs font-bold text-slate-800 mt-0.5">${preData.unit_category || 'PCS'}</p>
      </div>
      <div class="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
        <p class="text-[10px] text-slate-400 font-semibold uppercase">Harga / Satuan</p>
        <p class="text-xs font-bold text-emerald-700 mt-0.5">${formatIDR(preData.unit_price || preData.price_current)} / ${preData.unit_category || 'PCS'}</p>
      </div>
      <div class="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
        <p class="text-[10px] text-slate-400 font-semibold uppercase">Merchant</p>
        <p class="text-xs font-bold text-slate-800 mt-0.5 truncate">${preData.store_name || '-'}</p>
      </div>
      <div class="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
        <p class="text-[10px] text-slate-400 font-semibold uppercase">Kota Pengiriman</p>
        <p class="text-xs font-bold text-slate-800 mt-0.5">${preData.store_city || 'Indonesia'}</p>
      </div>
      <div class="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
        <p class="text-[10px] text-slate-400 font-semibold uppercase">Performa Penjualan</p>
        <p class="text-xs font-bold text-slate-800 mt-0.5">${preData.sold_text || 'Tersedia'}</p>
      </div>
      <div class="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
        <p class="text-[10px] text-slate-400 font-semibold uppercase">Kondisi</p>
        <p class="text-xs font-bold text-slate-800 mt-0.5">Baru (100% Original)</p>
      </div>
    `;

    document.getElementById("pdm-description").innerText = `Produk ${preData.name} resmi dijual oleh ${preData.store_name || 'Merchant'} yang berlokasi di ${preData.store_city || 'Indonesia'}. Nilai rating toko ${preData.rating || '4.9'} ★ dengan riwayat penjualan ${preData.sold_text || 'terlaris'}.`;
    document.getElementById("pdm-rating-score").innerText = preData.rating ? String(preData.rating) : "4.9";
    document.getElementById("pdm-rating-total").innerText = preData.sold_text ? `(${preData.sold_text})` : "(Memuat rating...)";
    document.getElementById("pdm-satisfaction").innerHTML = `<i class="fa-solid fa-circle-check mr-1 text-emerald-500"></i>Memuat ulasan...`;
    const starsEl = document.getElementById("pdm-stars-distribution");
    if (starsEl) starsEl.innerHTML = `<p class="text-[11px] text-slate-400 italic">Mengambil distribusi bintang 1–5 dari marketplace...</p>`;
    const revEl = document.getElementById("pdm-reviews-list");
    if (revEl) revEl.innerHTML = `<p class="text-[11px] text-slate-400 italic">Mengambil ulasan pembeli terkini...</p>`;

    // Langsung tampilkan modal tanpa menunggu backend
    loading.classList.add("hidden");
    body.classList.remove("hidden");
  } else {
    // Jika belum ada di memori, tampilkan loading spinner
    loading.classList.remove("hidden");
    body.classList.add("hidden");
    document.getElementById("pdm-title").innerText = "Mengambil data produk...";
  }

  // 2. Background Enrichment dari API (Varian detail, ulasan pembeli asli, dan rating breakdown)
  try {
    const res = await fetch("/api/v1/product/detail", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: url, marketplace: marketplace || "tokopedia" })
    });
    const json = await res.json();
    if (json.status !== "success" || !json.data) {
      throw new Error(json.errors ? json.errors.join(", ") : "Gagal mengambil data detail.");
    }

    const d = json.data;
    if (d.product_name && d.product_name !== "Produk Tokopedia") {
      document.getElementById("pdm-title").innerText = d.product_name;
    }
    if (d.price_current && d.price_current > 0) {
      document.getElementById("pdm-price").innerText = d.price_formatted || formatIDR(d.price_current);
    }
    
    if (d.variant_price_min && d.variant_price_max && d.variant_price_min !== d.variant_price_max) {
      document.getElementById("pdm-price-range").innerText = `(Rentang Varian: ${formatIDR(d.variant_price_min)} - ${formatIDR(d.variant_price_max)})`;
    } else {
      document.getElementById("pdm-price-range").innerText = "";
    }

    if (d.store_name) document.getElementById("pdm-store-name").innerText = d.store_name;
    if (d.store_city) document.getElementById("pdm-store-city").innerText = d.store_city;
    document.getElementById("pdm-btn-link").href = d.product_url || url;

    // 1. Render Variant Groups (Ukuran Kemasan, Gilingan, Rasa)
    const vContainer = document.getElementById("pdm-variants-container");
    if (d.variant_groups && d.variant_groups.length > 0) {
      vContainer.innerHTML = d.variant_groups.map(g => `
        <div class="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
          <span class="text-[11px] font-bold text-slate-700 uppercase tracking-wider block mb-2">${g.title}</span>
          <div class="flex flex-wrap gap-2">
            ${(g.options || []).map(opt => `
              <span class="inline-flex items-center px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-800 shadow-xs hover:border-slate-400 transition cursor-default">
                <span>${opt.value}</span>
                ${opt.stock && parseInt(opt.stock) > 0 ? `<span class="ml-1.5 px-1.5 py-0.2 rounded text-[9px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">Stok: ${opt.stock}</span>` : ''}
              </span>
            `).join('')}
          </div>
        </div>
      `).join('');
    } else if (d.variant_options && d.variant_options.length > 0) {
      vContainer.innerHTML = `
        <div class="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
          <span class="text-[11px] font-bold text-slate-700 uppercase tracking-wider block mb-2">Pilihan Varian Produk</span>
          <div class="flex flex-wrap gap-2">
            ${d.variant_options.map(opt => `
              <span class="inline-flex items-center px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-800 shadow-xs">
                <span>${opt.value}</span>
                ${opt.stock ? `<span class="ml-1.5 px-1.5 py-0.2 rounded text-[9px] font-medium bg-slate-100 text-slate-600">Stok: ${opt.stock}</span>` : ''}
              </span>
            `).join('')}
          </div>
        </div>
      `;
    } else if (!preData) {
      vContainer.innerHTML = `<p class="text-xs text-slate-400 italic bg-slate-50 p-2.5 rounded-xl border border-slate-200/60">Produk ini merupakan varian tunggal (Single SKU tanpa pilihan varian tambahan).</p>`;
    }

    // 2. Render Specifications
    const sContainer = document.getElementById("pdm-specs-container");
    const specs = d.specifications || {};
    const specEntries = Object.entries(specs);
    if (specEntries.length > 0) {
      sContainer.innerHTML = specEntries.map(([k, v]) => `
        <div class="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
          <p class="text-[10px] text-slate-400 font-semibold uppercase">${k}</p>
          <p class="text-xs font-bold text-slate-800 mt-0.5 truncate" title="${v}">${v}</p>
        </div>
      `).join('');
    }

    // 3. Render Description
    if (d.description && d.description !== "Tidak ada deskripsi produk.") {
      document.getElementById("pdm-description").innerText = d.description;
    }

    // 4. Render Rating Breakdown & Satisfaction
    const rInfo = d.rating_info || {};
    if (rInfo.score && Number(rInfo.score) > 0) {
      document.getElementById("pdm-rating-score").innerText = rInfo.score;
    } else if (!preData || !preData.rating) {
      document.getElementById("pdm-rating-score").innerText = rInfo.score || "0.0";
    }
    if (rInfo.total_rating && Number(rInfo.total_rating) > 0) {
      document.getElementById("pdm-rating-total").innerText = `(${Number(rInfo.total_rating).toLocaleString('id-ID')} rating ulasan)`;
    } else if (preData && preData.sold_text) {
      document.getElementById("pdm-rating-total").innerText = `(0 ulasan • ${preData.sold_text})`;
    } else {
      document.getElementById("pdm-rating-total").innerText = `(0 ulasan)`;
    }
    if (rInfo.satisfaction) document.getElementById("pdm-satisfaction").innerHTML = `<i class="fa-solid fa-circle-check mr-1 text-emerald-500"></i>${rInfo.satisfaction}`;

    // Stars progress bar (5 to 1)
    const starsContainer = document.getElementById("pdm-stars-distribution");
    const stars = rInfo.stars || {};
    let starHtml = '';
    for (let star = 5; star >= 1; star--) {
      const sObj = stars[star] || { count: 0, pct: 0 };
      const count = typeof sObj === 'object' ? (sObj.count || 0) : sObj;
      const pct = typeof sObj === 'object' ? (sObj.pct || 0) : (rInfo.total_rating ? Math.round((count / rInfo.total_rating) * 100) : 0);
      starHtml += `
        <div class="flex items-center space-x-2 text-xs">
          <span class="w-16 font-semibold text-slate-600 flex items-center justify-end">
            <span>${star}</span>
            <i class="fa-solid fa-star text-amber-400 ml-1 text-[10px]"></i>
          </span>
          <div class="flex-1 bg-slate-200 h-2 rounded-full overflow-hidden">
            <div class="bg-amber-400 h-full rounded-full transition-all duration-500" style="width: ${pct}%"></div>
          </div>
          <span class="w-20 text-[10px] text-slate-400 font-mono text-right">${Number(count).toLocaleString('id-ID')} (${pct}%)</span>
        </div>
      `;
    }
    starsContainer.innerHTML = starHtml;

    // Real Customer Reviews
    const reviewsList = document.getElementById("pdm-reviews-list");
    const revs = rInfo.reviews || [];
    if (revs.length > 0) {
      reviewsList.innerHTML = revs.map(rv => `
        <div class="p-3 rounded-xl bg-white border border-slate-200/80 shadow-xs space-y-1">
          <div class="flex items-center justify-between">
            <div class="flex items-center space-x-1.5">
              <div class="w-5 h-5 rounded-full bg-slate-200 text-slate-600 text-[10px] font-bold flex items-center justify-center">
                ${(rv.user || 'P')[0].toUpperCase()}
              </div>
              <span class="text-xs font-bold text-slate-800">${rv.user}</span>
              <span class="text-[10px] text-slate-400 px-1.5 py-0.2 rounded bg-slate-100 font-medium">${rv.variant || 'Varian Standar'}</span>
            </div>
            <div class="text-amber-400 text-xs">
              ${'★'.repeat(rv.rating || 5)}
            </div>
          </div>
          <p class="text-xs text-slate-700 leading-normal pl-6">"${rv.comment}"</p>
        </div>
      `).join('');
    } else {
      const note = rInfo.reviews_note || "Belum ada komentar ulasan tertulis dari pembeli untuk produk ini.";
      reviewsList.innerHTML = `<p class="text-xs text-slate-400 italic bg-slate-50 p-2.5 rounded-xl border border-slate-200/60">${note}</p>`;
    }

    loading.classList.add("hidden");
    body.classList.remove("hidden");

  } catch (err) {
    console.warn("Background PDP fetch notice:", err.message);
    if (!preData) {
      loading.innerHTML = `
        <div class="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs space-y-2">
          <p class="font-bold">Gagal Mengambil Detail Produk</p>
          <p>${err.message}</p>
          <button onclick="closeProductDetailModal()" class="px-3 py-1 rounded-lg bg-rose-600 text-white font-semibold">Tutup</button>
        </div>
      `;
    } else {
      const starsEl = document.getElementById("pdm-stars-distribution");
      if (starsEl) starsEl.innerHTML = `<p class="text-[11px] text-amber-700 italic">Distribusi rating belum tersedia: ${err.message}</p>`;
      const revEl = document.getElementById("pdm-reviews-list");
      if (revEl) revEl.innerHTML = `<p class="text-xs text-slate-400 italic bg-slate-50 p-2.5 rounded-xl border border-slate-200/60">Ulasan tidak dapat dimuat saat ini.</p>`;
      document.getElementById("pdm-satisfaction").innerHTML = `<i class="fa-solid fa-circle-info mr-1 text-slate-400"></i>Data Ringkas`;
    }
  }
}

// Modal Add Watch Item
function openAddModal() {
  const m = document.getElementById("add-modal");
  if (m) m.classList.remove("hidden");
}

function closeAddModal() {
  const m = document.getElementById("add-modal");
  if (m) m.classList.add("hidden");
}

async function submitAddWatchItem(e) {
  if (e) e.preventDefault();
  const btn = document.getElementById("add-save-btn");
  if (btn) {
    btn.disabled = true;
    btn.innerText = "Menyimpan...";
  }

  const payload = {
    label: document.getElementById("add-label").value.trim(),
    marketplace_slug: document.getElementById("add-marketplace").value,
    input_type: document.getElementById("add-input-type").value,
    keyword_or_url: document.getElementById("add-target").value.trim(),
    unit_category: document.getElementById("add-unit-cat").value,
    unit_quantity: parseFloat(document.getElementById("add-unit-qty").value),
    frequency: "DAILY"
  };

  try {
    const res = await fetch("/api/v1/watch-items", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const json = await res.json();
    if (json.status === "success") {
      closeAddModal();
      document.getElementById("add-watch-item-form").reset();
      invalidateApsUiCache();
      if (typeof loadWatchItems === "function") loadWatchItems();
      updateSidebarBadges(true);
      showApsToast("Produk pantauan berhasil ditambahkan!");
    } else {
      showApsToast("Gagal menambahkan: " + (json.errors ? json.errors.join(", ") : (json.detail ? json.detail.message : "Error")), "error");
    }
  } catch (err) {
    alert("Gagal menyimpan: " + err.message);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerText = "Simpan Pantauan";
    }
  }
}

// Quick Add Result to Watch Items (from Comparator or Research Runs)
async function addResultToWatchItems(url, marketplace, label) {
  let decodedUrl = url;
  try { decodedUrl = decodeURIComponent(url); } catch (e) {}
  let decodedLabel = label || "Produk Pantauan";
  try { decodedLabel = decodeURIComponent(label); } catch (e) {}

  if (!confirm(`Tambahkan produk ini ke daftar Pantauan Rutin Harian?\n\n${decodedLabel}\nURL: ${decodedUrl}`)) {
    return;
  }

  try {
    const res = await fetch("/api/v1/watch-items", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        label: decodedLabel.slice(0, 150),
        marketplace_slug: marketplace || "tokopedia",
        keyword_or_url: decodedUrl,
        input_type: "URL",
        unit_category: "PCS",
        unit_quantity: 1.0,
        frequency: "DAILY"
      })
    });
    const json = await res.json();
    if (json.status === "success") {
      showApsToast("Produk berhasil ditambahkan ke Pantauan Rutin!");
      invalidateApsUiCache();
      if (typeof updateSidebarBadges === "function") {
        updateSidebarBadges(true);
      }
    } else {
      const errMsg = json.errors ? json.errors.join(", ") : (json.detail ? json.detail.message : "Item sudah ada di pantauan");
      showApsToast("Gagal menambahkan: " + errMsg, "error");
    }
  } catch (err) {
    showApsToast("Error server: " + err.message, "error");
  }
}

function _applySidebarBadgesUI(d) {
  const bOwn = document.getElementById("badge-own-count");
  if (bOwn && d.own_count !== undefined) bOwn.innerText = d.own_count;

  const bAlerts = document.getElementById("badge-alerts-count");
  if (bAlerts) {
    if (d.alerts_count > 0) {
      bAlerts.innerText = d.alerts_count;
      bAlerts.className = "px-1.5 py-0.2 rounded-md bg-rose-50 text-[10px] font-bold text-rose-600";
    } else {
      bAlerts.innerText = "0";
      bAlerts.className = "px-1.5 py-0.2 rounded-md bg-slate-100 text-[10px] font-medium text-slate-500";
    }
  }

  const hDot = document.getElementById("header-alert-indicator");
  if (hDot) {
    if (d.alerts_count > 0) hDot.classList.remove("hidden");
    else hDot.classList.add("hidden");
  }

  const bWatch = document.getElementById("badge-watch-count");
  if (bWatch && d.watch_count !== undefined) bWatch.innerText = d.watch_count;
}

// Update Sidebar & Header Badges Live (with 20s sessionStorage cache for fast page switches)
async function updateSidebarBadges(forceRefresh = false) {
  try {
    if (!forceRefresh) {
      const cached = _readUiCache("aps_cache_badges");
      if (cached) {
        _applySidebarBadgesUI(cached);
        return;
      }
    }
    const res = await fetch("/api/v1/system/badges");
    const json = await res.json();
    const d = json.data || {};
    _writeUiCache("aps_cache_badges", d);
    _applySidebarBadgesUI(d);
  } catch (e) {
    console.error("Failed to update sidebar badges:", e);
  }
}

// Legacy alias for compatibility
async function updateSidebarWatchCount(forceRefresh = false) {
  return updateSidebarBadges(forceRefresh);
}

// Filter Sidebar Menu
function filterSidebarMenu() {
  const input = document.getElementById("menu-search-input");
  if (!input) return;
  const q = input.value.toLowerCase();
  const btns = document.querySelectorAll("#sidebar-nav a, #sidebar-nav button");
  btns.forEach(b => {
    const txt = b.innerText.toLowerCase();
    if (txt.includes(q)) {
      b.parentElement.style.display = "";
    } else {
      b.style.display = q ? "none" : "";
    }
  });
}

// Coming Soon Modal / Alert for Admin
function showComingSoon(featureName, description) {
  alert(`[Roadmap Fitur: ${featureName}]\n\n${description}\n\nFitur ini dijadwalkan pada rilis fase berikutnya sesuai PRD.`);
}

// Global Keydown
window.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") {
    const s = document.getElementById("menu-search-input");
    if (s) {
      e.preventDefault();
      s.focus();
    }
  }
});

// Init on DOM Loaded
window.addEventListener("DOMContentLoaded", () => {
  const dateEl = document.getElementById("current-date-badge");
  if (dateEl) {
    const options = { day: 'numeric', month: 'long', year: 'numeric' };
    dateEl.innerText = new Date().toLocaleDateString('id-ID', options);
  }
  checkShopeeCookieStatus();
  updateSidebarWatchCount();
  initOnboardingAndTour();
});


// =============================================================================
// ONBOARDING WELCOME MODAL & INTERACTIVE SIDEBAR SPOTLIGHT CALLOUT TOUR
// =============================================================================
const APS_TOUR_STEPS = [
  {
    selector: "#btn-tab-dashboard",
    title: "Ringkasan Sales",
    category: "Utama • Semua Role",
    badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    href: "/dashboard",
    description: "Pusat pantauan harian setelah login. Menampilkan ringkasan kondisi harga pasar dan prioritas tindakan tim sales hari ini.",
    bullets: [
      "6 KPI Utama: Median Pasar, Posisi Harga Kita, Termurah, Perubahan 24 Jam, Kompetitor Aktif, dan Alert Aktif.",
      "Panel Aksi Hari Ini & Perubahan Harga Terbesar (C5) untuk mengetahui SKU mana yang perlu disesuaikan cepat.",
      "Filter langsung berdasarkan SKU Acuan, Periode, Marketplace (Tokopedia/Shopee), dan Satuan (KG/LITER/PCS)."
    ]
  },
  {
    selector: "#btn-tab-own-products",
    title: "Produk Kita (SKU Internal)",
    category: "Utama • Semua Role",
    badgeClass: "bg-blue-100 text-blue-800 border-blue-200",
    href: "/own-products",
    description: "Master katalog produk Jalanin Web yang menjadi tolok ukur (acuan) perbandingan harga dan margin melawan pasar kompetitor.",
    bullets: [
      "Tambah SKU manual atau upload massal via file CSV sesuai template yang disediakan.",
      "Isi Harga Pokok (HPP/Cost), Harga Target Jual, dan Batas Minimum Margin (%).",
      "Setiap riset pasar & alert undercut otomatis memakai daftar SKU ini sebagai pembanding."
    ]
  },
  {
    selector: "#btn-tab-alerts",
    title: "Peringatan & Alert Harga",
    category: "Utama • Semua Role",
    badgeClass: "bg-rose-100 text-rose-800 border-rose-200",
    href: "/alerts",
    description: "Sistem peringatan dini saat ada kompetitor membanting harga di bawah target jual atau menekan margin minimum produk kita.",
    bullets: [
      "Filter alert berdasarkan Semua, Belum Dibaca, atau Tingkat Kritis.",
      "Klik 'Evaluasi Alert Sekarang' untuk mengecek undercut terbaru dari hasil scrape.",
      "Tandai alert sebagai selesai (Acknowledge) setelah tim mengambil keputusan harga."
    ]
  },
  {
    selector: "#btn-tab-comparator",
    title: "Pencarian Keyword (Riset Pasar Live)",
    category: "Riset & Kompetitor • Semua Role",
    badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    href: "/comparator",
    description: "Mesin pencarian live multi-marketplace (Tokopedia & Shopee) dengan filter cerdas dan normalisasi harga per satuan.",
    bullets: [
      "Atur Kata Kunci, Kata Wajib (+), dan Pengecualian (-) agar produk eceran/sachet tidak mengacaukan rata-rata harga.",
      "Bandingkan langsung hasil pencarian terhadap salah satu SKU Kita dan centang 'Simpan Otomatis'.",
      "Klik baris produk untuk membuka Detail Intelijen 7 Pilar (Varian, Spesifikasi, Rating Bintang 5-1, & Ulasan Pembeli)."
    ]
  },
  {
    selector: "#btn-tab-research-runs",
    title: "Riset Pasar Tersimpan",
    category: "Riset & Kompetitor • Semua Role",
    badgeClass: "bg-indigo-100 text-indigo-800 border-indigo-200",
    href: "/research-runs",
    description: "Arsip permanen setiap sesi Pencarian Keyword yang disimpan, lengkap dengan ringkasan statistik dan seluruh item kompetitornya.",
    bullets: [
      "Tinjau kembali harga Minimum, Median, Maksimum, dan total data tersimpan tanpa perlu scrape ulang.",
      "Buka detail item hasil riset dan unduh laporan CSV khusus per sesi riset."
    ]
  },
  {
    selector: "#btn-tab-competitors",
    title: "Profil Kompetitor",
    category: "Riset & Kompetitor • Semua Role",
    badgeClass: "bg-amber-100 text-amber-800 border-amber-200",
    href: "/competitors",
    description: "Direktori seluruh toko/merchant e-commerce yang terdeteksi selama riset pasar maupun pantauan rutin.",
    bullets: [
      "Lihat sebaran kota utama, jumlah toko Official/Mall, dan rata-rata harga toko.",
      "Klik ikon Bintang (Star) untuk menandai toko kompetitor kunci yang ingin diprioritaskan."
    ]
  },
  {
    selector: "#btn-tab-analytics",
    title: "Tren Harga & Analitik",
    category: "Riset & Kompetitor • Semua Role",
    badgeClass: "bg-sky-100 text-sky-800 border-sky-200",
    href: "/analytics",
    description: "Visualisasi grafik interaktif untuk membaca pergerakan harga historis dan persebaran harga antar kompetitor.",
    bullets: [
      "Grafik Tren Harga Harian memantau kenaikan/penurunan harga rata-rata dan median pasar.",
      "Membantu tim sales & procurement menentukan momen beli atau revisi harga jual."
    ]
  },
  {
    selector: "#btn-tab-watch-items",
    title: "Produk Pantauan (Watch Items)",
    category: "Pantauan & Otomasi • Semua Role",
    badgeClass: "bg-teal-100 text-teal-800 border-teal-200",
    href: "/watch-items",
    description: "Daftar URL produk atau keyword acuan Jalanin Web yang didaftarkan untuk dipantau harganya secara rutin.",
    bullets: [
      "Klik '+ Tambah Pantauan' untuk mendaftarkan link spesifik Tokopedia/Shopee.",
      "Gunakan tombol 'Scrape' pada tiap baris untuk menarik harga terbaru saat itu juga."
    ]
  },
  {
    selector: "#btn-tab-scheduler",
    title: "Auto-Scrape Jam 06:00 WIB",
    category: "Khusus Admin",
    badgeClass: "bg-indigo-100 text-indigo-800 border-indigo-200",
    href: "/scheduler",
    description: "Panel kontrol khusus Administrator untuk mengaktifkan penarikan harga otomatis setiap pagi jam 06:00 WIB.",
    bullets: [
      "Aktifkan atau nonaktifkan jadwal auto-scrape harian seluruh Watch Items.",
      "Jalankan 'Trigger Scrape Manual' kapan saja untuk memperbarui semua item dan mengevaluasi alert."
    ]
  },
  {
    selector: "#btn-tab-audit-trail",
    title: "Riwayat Data (Audit Trail)",
    category: "Pantauan & Otomasi • Semua Role",
    badgeClass: "bg-slate-100 text-slate-700 border-slate-200",
    href: "/audit-trail",
    description: "Catatan kronologis append-only setiap hasil ekstraksi scraping lengkap dengan indikator kesegaran data.",
    bullets: [
      "Pantau jam pengambilan terakhir, harga satuan ternormalisasi, serta status Segar/Kadaluwarsa.",
      "Gunakan sebagai log bukti histori data sebelum melakukan ekspor."
    ]
  },
  {
    selector: "#sidebar-export-csv",
    title: "Unduh Laporan CSV",
    category: "Integrasi & Export • Semua Role",
    badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    href: null,
    description: "Tombol cepat untuk mengunduh data dalam format CSV (siap dibuka di Microsoft Excel atau Google Sheets).",
    bullets: [
      "Kontekstual mengikuti halaman yang sedang dibuka (atau Audit Trail global).",
      "Tersedia juga tombol 'Export CSV' berwarna gelap di pojok kanan atas setiap halaman."
    ]
  },
  {
    selector: "#btn-tab-api-docs",
    title: "REST API & ERP Docs",
    category: "Khusus Admin",
    badgeClass: "bg-blue-100 text-blue-800 border-blue-200",
    href: "/api-docs",
    description: "Dokumentasi teknis endpoint JSON API v1 dan autentikasi header X-API-Key khusus tim Admin / IT.",
    bullets: [
      "Digunakan untuk menghubungkan data harga APS secara langsung ke ERP atau dashboard BI internal.",
      "Menampilkan contoh payload request/response seluruh resource v1."
    ]
  },
  {
    selector: "#btn-sidebar-shopee-cookie",
    title: "Pengaturan Cookie Shopee",
    category: "Integrasi • Semua Role",
    badgeClass: "bg-amber-100 text-amber-800 border-amber-200",
    href: null,
    description: "Menghubungkan sesi akun Shopee Anda agar pencarian & scraping Shopee berjalan lancar melewati Shopee Traffic Shield.",
    bullets: [
      "Cara termudah: klik 'Tampilkan QR Code Shopee' dan scan langsung pakai aplikasi Shopee di HP.",
      "Tersedia juga opsi tempel manual cookie string bila diperlukan."
    ]
  },
  {
    selector: "#btn-tab-tutorial",
    title: "Halaman Panduan & Tutorial Lengkap",
    category: "Panduan • Semua Role",
    badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    href: "/tutorial",
    description: "Buku panduan interaktif dari awal sampai akhir lengkap dengan screenshot nyata tiap halaman dan fitur.",
    bullets: [
      "Berisi alur penggunaan langkah 1-10 dari Login sampai Export CSV.",
      "Anda bisa klik gambar untuk memperbesar dan memutar ulang tur spotlight kapan saja."
    ]
  }
];

let apsTourActiveSteps = [];
let apsTourIndex = 0;
let apsTourIsOpen = false;
let apsTourHighlightedEl = null;

function _getOnboardingStorageKey() {
  const ctx = window.APS_CONTEXT || {};
  const uid = ctx.userId || ctx.userEmail || ctx.userRole || "guest";
  return "aps_onboarding_done_" + uid;
}

function initOnboardingAndTour() {
  const ctx = window.APS_CONTEXT || {};
  const params = new URLSearchParams(window.location.search);

  if (params.get("tour") === "1") {
    try {
      const cleanUrl = window.location.pathname;
      window.history.replaceState({}, "", cleanUrl);
    } catch (e) {}
    setTimeout(() => startApsTour(), 300);
    return;
  }

  // Tampilkan Welcome Modal otomatis saat masuk dashboard pertama kali setelah login
  if (ctx.pageName === "dashboard" && ctx.userId) {
    let seen = false;
    try {
      seen = localStorage.getItem(_getOnboardingStorageKey()) === "1";
    } catch (e) {}
    if (!seen) {
      setTimeout(() => openWelcomeOnboardingModal(), 350);
    }
  }
}

function openWelcomeOnboardingModal() {
  const modal = document.getElementById("aps-welcome-modal");
  if (!modal) return;
  modal.classList.remove("hidden");
}

function dismissWelcomeOnboardingModal(markSeen = true) {
  const modal = document.getElementById("aps-welcome-modal");
  if (modal) modal.classList.add("hidden");
  const cb = document.getElementById("welcome-dont-show-again");
  const shouldSave = markSeen && (!cb || cb.checked);
  if (shouldSave) {
    try {
      localStorage.setItem(_getOnboardingStorageKey(), "1");
    } catch (e) {}
  }
}

function startTourFromWelcomeModal() {
  dismissWelcomeOnboardingModal(true);
  startApsTour();
}

function startApsTour() {
  apsTourActiveSteps = APS_TOUR_STEPS.filter(step => {
    const el = document.querySelector(step.selector);
    return Boolean(el && el.offsetParent !== null);
  });
  if (!apsTourActiveSteps.length) return;

  apsTourIndex = 0;
  apsTourIsOpen = true;
  renderApsTourStep();
}

function _clearTourHighlight() {
  if (apsTourHighlightedEl) {
    apsTourHighlightedEl.classList.remove("relative", "z-[75]", "ring-2", "ring-emerald-400", "bg-emerald-50/90");
    apsTourHighlightedEl = null;
  }
}

function renderApsTourStep() {
  if (!apsTourIsOpen || !apsTourActiveSteps.length) return;
  const step = apsTourActiveSteps[apsTourIndex];
  const target = document.querySelector(step.selector);
  const backdrop = document.getElementById("aps-tour-backdrop");
  const spotlight = document.getElementById("aps-tour-spotlight");
  const callout = document.getElementById("aps-tour-callout");
  const arrow = document.getElementById("aps-tour-arrow");
  if (!target || !backdrop || !spotlight || !callout) return;

  _clearTourHighlight();
  apsTourHighlightedEl = target;

  // Scroll target nav item smoothly into center of sidebar
  target.scrollIntoView({ block: "center", behavior: "instant" });

  // Populate callout content synchronously before revealing overlay (prevents stale text flash)
  document.getElementById("tour-step-counter").innerText = `Langkah ${apsTourIndex + 1} dari ${apsTourActiveSteps.length}`;
  const catBadge = document.getElementById("tour-step-category");
  catBadge.innerText = step.category;
  catBadge.className = `px-2 py-0.5 rounded-full text-[10px] font-bold border ${step.badgeClass}`;
  document.getElementById("tour-step-title").innerText = step.title;
  document.getElementById("tour-step-desc").innerText = step.description;

  const bulletsEl = document.getElementById("tour-step-bullets");
  bulletsEl.innerHTML = step.bullets.map(b =>
    `<li class="flex items-start space-x-2 text-[11px] text-slate-600 leading-relaxed">
      <i class="fa-solid fa-circle-check text-emerald-500 mt-0.5 shrink-0 text-[10px]"></i>
      <span>${escapeHtml(b)}</span>
    </li>`
  ).join("");

  const openLink = document.getElementById("tour-step-open-link");
  if (openLink) {
    if (step.href) {
      openLink.href = step.href;
      openLink.classList.remove("hidden");
    } else {
      openLink.classList.add("hidden");
    }
  }

  const prevBtn = document.getElementById("btn-tour-prev");
  if (prevBtn) {
    prevBtn.disabled = apsTourIndex === 0;
    prevBtn.classList.toggle("opacity-40", apsTourIndex === 0);
    prevBtn.classList.toggle("cursor-not-allowed", apsTourIndex === 0);
  }

  const nextText = document.getElementById("btn-tour-next-text");
  if (nextText) {
    nextText.innerText = (apsTourIndex === apsTourActiveSteps.length - 1) ? "Selesai Tur" : "Lanjut";
  }

  const dotsEl = document.getElementById("tour-step-dots");
  if (dotsEl) {
    dotsEl.innerHTML = apsTourActiveSteps.map((_, idx) =>
      `<button type="button" onclick="jumpToApsTourStep(${idx})" title="Langkah ${idx + 1}"
               class="h-1.5 rounded-full transition-all ${idx === apsTourIndex ? 'w-4 bg-emerald-500' : 'w-1.5 bg-slate-200 hover:bg-slate-300'}"></button>`
    ).join("");
  }

  backdrop.classList.remove("hidden");
  spotlight.classList.remove("hidden");
  callout.classList.remove("hidden");

  // Re-measure after scroll & DOM layout settle
  requestAnimationFrame(() => {
    const rect = target.getBoundingClientRect();
    const pad = 4;
    spotlight.style.top = (rect.top - pad) + "px";
    spotlight.style.left = (rect.left - pad) + "px";
    spotlight.style.width = (rect.width + pad * 2) + "px";
    spotlight.style.height = (rect.height + pad * 2) + "px";

    // Position Callout Card neatly to the right of sidebar menu item
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const cRect = callout.getBoundingClientRect();
    const calloutW = cRect.width || 360;
    const calloutH = cRect.height || 260;

    if (vw >= 768) {
      const targetLeft = Math.min(rect.right + 18, vw - calloutW - 16);
      const desiredTop = rect.top + (rect.height / 2) - 64;
      const clampedTop = Math.max(16, Math.min(desiredTop, vh - calloutH - 16));
      callout.style.left = targetLeft + "px";
      callout.style.top = clampedTop + "px";

      if (arrow) {
        arrow.classList.remove("hidden");
        const arrowTop = Math.max(20, Math.min((rect.top + rect.height / 2) - clampedTop - 8, calloutH - 28));
        arrow.style.top = arrowTop + "px";
      }
    } else {
      callout.style.left = "12px";
      callout.style.top = Math.max(16, vh - calloutH - 16) + "px";
      if (arrow) arrow.classList.add("hidden");
    }
  });
}

function nextApsTourStep() {
  if (apsTourIndex < apsTourActiveSteps.length - 1) {
    apsTourIndex++;
    renderApsTourStep();
  } else {
    closeApsTour();
  }
}

function prevApsTourStep() {
  if (apsTourIndex > 0) {
    apsTourIndex--;
    renderApsTourStep();
  }
}

function jumpToApsTourStep(idx) {
  if (idx >= 0 && idx < apsTourActiveSteps.length) {
    apsTourIndex = idx;
    renderApsTourStep();
  }
}

function closeApsTour() {
  apsTourIsOpen = false;
  _clearTourHighlight();
  ["aps-tour-backdrop", "aps-tour-spotlight", "aps-tour-callout"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.add("hidden");
  });
  try {
    localStorage.setItem(_getOnboardingStorageKey(), "1");
  } catch (e) {}
}

window.addEventListener("resize", () => {
  if (apsTourIsOpen) renderApsTourStep();
});

window.addEventListener("keydown", (e) => {
  if (!apsTourIsOpen) return;
  if (e.key === "Escape") closeApsTour();
  else if (e.key === "ArrowRight") nextApsTourStep();
  else if (e.key === "ArrowLeft") prevApsTourStep();
});
