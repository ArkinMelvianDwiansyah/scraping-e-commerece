/**
 * APS Platform - Competitors Store Profile View Logic (Tahap 2)
 */

let allCompetitors = [];
let activeStoreModalName = "";

async function loadCompetitors() {
  const tbody = document.getElementById("competitors-tbody");
  if (!tbody) return;

  try {
    const res = await fetch("/api/v1/competitors");
    const json = await res.json();
    allCompetitors = json.data || [];

    // Summary stats
    const totalEl = document.getElementById("stat-total-stores");
    if (totalEl) totalEl.innerText = allCompetitors.length;

    const starredCount = allCompetitors.filter(s => s.is_starred).length;
    const starredEl = document.getElementById("stat-starred-stores");
    if (starredEl) starredEl.innerText = starredCount;

    const officialCount = allCompetitors.filter(s => s.store_tier === "Official Store").length;
    const officialEl = document.getElementById("stat-official-stores");
    if (officialEl) officialEl.innerText = officialCount;

    // Top city
    const cities = allCompetitors.map(s => s.store_city).filter(c => c && c !== "Indonesia");
    if (cities.length > 0) {
      const freq = {};
      cities.forEach(c => freq[c] = (freq[c] || 0) + 1);
      const topC = Object.keys(freq).sort((a, b) => freq[b] - freq[a])[0];
      const cityEl = document.getElementById("stat-top-city");
      if (cityEl) cityEl.innerText = topC;
    }

    renderCompetitorTable(allCompetitors);
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-6 text-center text-rose-500">Gagal memuat profil kompetitor: ${e.message}</td></tr>`;
  }
}

function renderCompetitorTable(stores) {
  const tbody = document.getElementById("competitors-tbody");
  const countBadge = document.getElementById("stores-count-badge");
  if (!tbody) return;

  if (countBadge) countBadge.innerText = `${stores.length} Toko`;

  if (stores.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-8 text-center text-slate-400">Belum ada seller yang cocok dengan filter.</td></tr>`;
    return;
  }

  tbody.innerHTML = stores.map(s => `
    <tr class="hover:bg-slate-50/80 transition">
      <td class="px-4 py-3 text-center">
        <button onclick="toggleStar('${escapeHtml(s.store_name)}', '${escapeHtml(s.store_city || '')}', '${escapeHtml(s.marketplace_slug || 'tokopedia')}')" 
                class="text-sm transition ${s.is_starred ? 'text-amber-500 hover:text-amber-600' : 'text-slate-300 hover:text-slate-500'}">
          <i class="${s.is_starred ? 'fa-solid fa-star' : 'fa-regular fa-star'}"></i>
        </button>
      </td>
      <td class="px-4 py-3">
        <div class="flex items-center space-x-2">
          <span class="font-bold text-slate-900">${s.store_name}</span>
          ${s.store_tier === 'Official Store' ? '<span class="px-1.5 py-0.2 rounded text-[9px] font-bold bg-blue-50 text-blue-700 border border-blue-200">Official</span>' : ''}
        </div>
      </td>
      <td class="px-4 py-3 text-slate-500 font-medium">
        <i class="fa-solid fa-location-dot text-[10px] text-slate-400 mr-1"></i>${s.store_city || 'Indonesia'}
      </td>
      <td class="px-4 py-3">
        <span class="inline-flex items-center px-1.5 py-0.5 rounded text-[9px] font-semibold uppercase ${s.marketplace_slug === 'tokopedia' ? 'bg-emerald-50 text-emerald-700' : 'bg-orange-50 text-orange-700'}">
          ${s.marketplace_slug}
        </span>
      </td>
      <td class="px-4 py-3 text-center font-bold text-slate-800">
        ${s.product_count} SKU
      </td>
      <td class="px-4 py-3 text-slate-700 font-medium">
        ${formatIDR(s.min_price)} - ${formatIDR(s.max_price)}
      </td>
      <td class="px-4 py-3 text-center font-semibold text-amber-500">
        <i class="fa-solid fa-star text-[10px] mr-1"></i>${s.rating || 4.8}
      </td>
      <td class="px-4 py-3 text-right">
        <button onclick="openStoreModal('${escapeHtml(s.store_name)}')" class="px-2.5 py-1 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 font-semibold text-[11px] transition">
          Buka Profil
        </button>
      </td>
    </tr>
  `).join("");
}

function filterCompetitorTable() {
  const query = (document.getElementById("competitor-search")?.value || "").toLowerCase().trim();
  const tier = document.getElementById("filter-store-tier")?.value || "all";

  const filtered = allCompetitors.filter(s => {
    const matchQ = s.store_name.toLowerCase().includes(query) || (s.store_city || "").toLowerCase().includes(query);
    const matchTier = tier === "all" || (tier === "official" && s.store_tier === "Official Store") || (tier === "power" && s.store_tier !== "Official Store");
    return matchQ && matchTier;
  });

  renderCompetitorTable(filtered);
}

async function toggleStar(name, city, mpSlug = "tokopedia") {
  const idx = allCompetitors.findIndex(s => s.store_name === name);
  const prevVal = idx >= 0 ? allCompetitors[idx].is_starred : null;

  // Optimistic instant UI update (avoids re-fetching & rebuilding full list synchronously)
  if (idx >= 0) {
    allCompetitors[idx].is_starred = !prevVal;
    const starredEl = document.getElementById("stat-starred-stores");
    if (starredEl) starredEl.innerText = allCompetitors.filter(s => s.is_starred).length;
    filterCompetitorTable();
  }

  try {
    const res = await fetch("/api/v1/competitors/toggle-star", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ store_name: name, store_city: city, marketplace_slug: mpSlug || "tokopedia" })
    });
    const json = await res.json();
    if (!res.ok) {
      throw new Error((json.errors && json.errors.join(", ")) || "Gagal memperbarui");
    }
    if (typeof showApsToast === "function" && json.data && json.data.message) {
      showApsToast(json.data.message);
    }
    if (idx < 0) loadCompetitors();
  } catch (e) {
    if (idx >= 0 && prevVal !== null) {
      allCompetitors[idx].is_starred = prevVal;
      const starredEl = document.getElementById("stat-starred-stores");
      if (starredEl) starredEl.innerText = allCompetitors.filter(s => s.is_starred).length;
      filterCompetitorTable();
    }
    if (typeof showApsToast === "function") showApsToast("Gagal memperbarui bintang: " + e.message, "error");
    else alert("Gagal memperbarui status bintang: " + e.message);
  }
}

async function openStoreModal(name) {
  activeStoreModalName = name;
  const modal = document.getElementById("modal-store-detail");
  if (!modal) return;

  modal.classList.remove("hidden");
  document.getElementById("modal-store-name").innerText = name;
  document.getElementById("modal-store-initials").innerText = name.substring(0, 2).toUpperCase();
  document.getElementById("modal-products-tbody").innerHTML = `<tr><td colspan="4" class="px-4 py-4 text-center text-slate-400">Memuat katalog toko...</td></tr>`;

  try {
    const res = await fetch(`/api/v1/competitors/${encodeURIComponent(name)}`);
    const json = await res.json();
    const data = json.data;

    document.getElementById("modal-store-sub").innerText = `${data.store_tier} · ${data.store_city}`;
    document.getElementById("modal-store-count").innerText = `${data.product_count} SKU`;
    document.getElementById("modal-store-avg").innerText = formatIDR(data.avg_price);
    document.getElementById("modal-store-min").innerText = formatIDR(data.min_price);

    const btnStar = document.getElementById("modal-btn-star");
    if (btnStar) {
      btnStar.innerHTML = data.is_starred 
        ? `<i class="fa-solid fa-star text-amber-500 mr-1.5"></i> Kompetitor Kunci (Starred)`
        : `<i class="fa-regular fa-star mr-1.5"></i> Tandai Toko Kunci`;
    }

    const tb = document.getElementById("modal-products-tbody");
    if (data.products.length === 0) {
      tb.innerHTML = `<tr><td colspan="4" class="px-4 py-4 text-center text-slate-400">Tidak ada produk terhubung.</td></tr>`;
      return;
    }

    tb.innerHTML = data.products.map(p => `
      <tr class="hover:bg-slate-50 transition">
        <td class="px-4 py-2 font-medium text-slate-800 max-w-[240px] truncate" title="${p.product_name}">
          ${p.product_name}
        </td>
        <td class="px-4 py-2 font-bold text-slate-900">${formatIDR(p.price_current)}</td>
        <td class="px-4 py-2 text-emerald-600 font-semibold">${formatIDR(p.price_per_unit)}/${p.unit_category}</td>
        <td class="px-4 py-2 text-right">
          ${p.product_url ? `<a href="${p.product_url}" target="_blank" class="text-blue-600 hover:underline text-[11px] font-semibold">Buka Link &rarr;</a>` : '-'}
        </td>
      </tr>
    `).join("");

  } catch (e) {
    document.getElementById("modal-products-tbody").innerHTML = `<tr><td colspan="4" class="px-4 py-4 text-center text-rose-500">Gagal: ${e.message}</td></tr>`;
  }
}

function closeStoreModal() {
  document.getElementById("modal-store-detail")?.classList.add("hidden");
}

function toggleStarFromModal() {
  if (activeStoreModalName) {
    toggleStar(activeStoreModalName, "");
    setTimeout(() => openStoreModal(activeStoreModalName), 300);
  }
}

function escapeHtml(str) {
  return (str || '').replace(/'/g, "\\'");
}

window.addEventListener("DOMContentLoaded", () => {
  loadCompetitors();
});
