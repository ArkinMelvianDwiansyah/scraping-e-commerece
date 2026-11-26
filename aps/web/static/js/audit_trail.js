/**
 * APS Platform - Audit Trail (Riwayat Data) Logic
 */

async function loadFullAuditTrail() {
  const tbody = document.getElementById("full-audit-tbody");
  if (!tbody) return;
  try {
    const res = await fetch("/api/v1/results?limit=50");
    const json = await res.json();
    const records = json.data || [];

    if (records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-8 text-center text-slate-400">Belum ada data audit tersimpan.</td></tr>`;
      return;
    }

    tbody.innerHTML = records.map(r => `
      <tr class="hover:bg-slate-50/80 transition">
        <td class="px-5 py-3 text-slate-400 font-mono text-[10px]">
          ${new Date(r.scraped_at).toISOString().replace("T", " ").substring(0, 19)}
        </td>
        <td class="px-4 py-3">
          <span class="inline-flex items-center px-1.5 py-0.5 rounded text-[9px] font-semibold uppercase ${r.marketplace_slug === 'tokopedia' ? 'bg-emerald-50 text-emerald-700' : 'bg-orange-50 text-orange-700'}">
            ${r.marketplace_slug}
          </span>
        </td>
        <td class="px-4 py-3 font-medium text-slate-900 max-w-[280px]">
          <div class="truncate font-semibold" title="${r.product_name}">${r.product_name}</div>
          <a href="${r.product_url}" target="_blank" class="text-[10px] text-blue-500 hover:underline">Link Produk <i class="fa-solid fa-arrow-up-right-from-square text-[9px]"></i></a>
        </td>
        <td class="px-4 py-3 font-bold text-slate-900">${formatIDR(r.price_current)}</td>
        <td class="px-4 py-3 text-emerald-600 font-semibold">${r.price_per_unit ? formatIDR(r.price_per_unit) + '/' + (r.unit_category || 'PCS') : '-'}</td>
        <td class="px-4 py-3 text-slate-600"><div>${(r.units_sold || 0).toLocaleString()} terjual</div><div class="text-[10px] text-amber-500">${r.rating > 0 ? r.rating + ' ★' : '-'}</div></td>
        <td class="px-4 py-3 text-slate-500 text-[11px]">${r.store_name || '-'} (${r.store_city || '-'})</td>
        <td class="px-5 py-3 text-center">${r.is_anomalous ? '<span class="text-rose-600 font-bold text-[10px] bg-rose-50 px-2 py-0.5 rounded border border-rose-200">ANOMALI</span>' : '<span class="text-emerald-500 font-bold"><i class="fa-solid fa-circle-check"></i></span>'}</td>
      </tr>
    `).join("");
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-8 text-center text-rose-500">Gagal: ${e.message}</td></tr>`;
  }
}

window.addEventListener("DOMContentLoaded", () => {
  loadFullAuditTrail();
});
