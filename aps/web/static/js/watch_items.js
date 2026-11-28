/**
 * APS Platform - Watch Items (Produk Pantauan) Logic
 */

async function loadWatchItems() {
  const tbody = document.getElementById("watch-items-tbody");
  if (!tbody) return;
  try {
    const res = await fetch("/api/v1/watch-items");
    const json = await res.json();
    const items = json.data || [];

    const badge = document.getElementById("badge-watch-count");
    if (badge) badge.innerText = items.length;

    if (items.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-8 text-center text-slate-400">Belum ada produk pantauan. Klik tombol 'Tambah Pantauan Baru' untuk mendaftarkan.</td></tr>`;
      return;
    }

    tbody.innerHTML = items.map(it => `
      <tr class="hover:bg-slate-50/80 transition">
        <td class="px-5 py-3.5 font-medium text-slate-900">
          <div class="font-semibold">${it.label}</div>
          <a href="${it.keyword_or_url}" target="_blank" class="text-[10px] text-blue-500 hover:underline truncate max-w-[220px] block">
            ${it.keyword_or_url}
          </a>
        </td>
        <td class="px-4 py-3.5">
          <span class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${it.marketplace_slug === 'tokopedia' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/60' : 'bg-orange-50 text-orange-700 border border-orange-200/60'}">
            ${it.marketplace_name}
          </span>
        </td>
        <td class="px-4 py-3.5 font-medium text-slate-700">${it.unit_quantity} ${it.unit_category}</td>
        <td class="px-4 py-3.5 font-bold text-slate-900">${formatIDR(it.latest_price)}</td>
        <td class="px-4 py-3.5 text-emerald-600 font-semibold">${it.latest_price_per_unit ? formatIDR(it.latest_price_per_unit) + '/' + it.unit_category : '-'}</td>
        <td class="px-4 py-3.5">${renderFreshnessBadge(it.last_scraped_at)}</td>
        <td class="px-4 py-3.5">
          <span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold ${it.is_active ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-slate-100 text-slate-600'}">
            ${it.is_active ? 'AKTIF' : 'NONAKTIF'}
          </span>
        </td>
        <td class="px-5 py-3.5 text-right space-x-1.5 whitespace-nowrap">
          <button onclick="triggerScrape('${it.id}')" class="px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-[10px] font-semibold transition shadow-sm">
            <i class="fa-solid fa-play mr-1 text-[9px] text-emerald-400"></i> Scrape
          </button>
          <button onclick="deleteWatchItem('${it.id}')" class="px-2 py-1 rounded-lg text-rose-600 hover:bg-rose-50 text-xs transition" title="Hapus">
            <i class="fa-solid fa-trash"></i>
          </button>
        </td>
      </tr>
    `).join("");
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-8 text-center text-rose-500">Gagal memuat: ${e.message}</td></tr>`;
  }
}

async function triggerScrape(id) {
  if (!confirm("Jalankan scraper untuk produk ini sekarang?")) return;
  try {
    if (typeof showApsToast === "function") showApsToast("Menjalankan scraper...", "warning");
    const res = await fetch(`/api/v1/watch-items/${id}/scrape`, { method: "POST" });
    const json = await res.json();
    if (json.status === "success") {
      if (typeof invalidateApsUiCache === "function") invalidateApsUiCache();
      await loadWatchItems();
      if (typeof showApsToast === "function") showApsToast("Scraping berhasil diselesaikan!");
    } else {
      const errMsg = json.errors ? json.errors.join(", ") : "Error";
      if (typeof showApsToast === "function") showApsToast("Gagal: " + errMsg, "error");
    }
  } catch (e) {
    if (typeof showApsToast === "function") showApsToast("Error server: " + e.message, "error");
  }
}

async function deleteWatchItem(id) {
  if (!confirm("Yakin ingin menghapus produk pantauan ini?")) return;
  try {
    const res = await fetch(`/api/v1/watch-items/${id}`, { method: "DELETE" });
    if (res.ok) {
      if (typeof invalidateApsUiCache === "function") invalidateApsUiCache();
      await loadWatchItems();
      if (typeof updateSidebarBadges === "function") updateSidebarBadges(true);
      if (typeof showApsToast === "function") showApsToast("Produk pantauan dihapus.");
    }
  } catch (e) {
    if (typeof showApsToast === "function") showApsToast("Gagal menghapus: " + e.message, "error");
  }
}

window.addEventListener("DOMContentLoaded", () => {
  loadWatchItems();
});
