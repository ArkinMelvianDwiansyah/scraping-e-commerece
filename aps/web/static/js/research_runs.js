/**
 * APS Platform - Saved Research Runs Analytics & Chart Suite (PRD Tahap 1)
 */

// Local escapeHtml utility
function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

let currentRunData = null;
let currentRdmSortCol = "price";
let currentRdmSortAsc = true;
let rdmChartInstance = null;

async function loadResearchRuns() {
  const tbody = document.getElementById("research-runs-tbody");
  if (!tbody) return;
  try {
    const res = await fetch("/api/v1/research-runs");
    const json = await res.json();
    const runs = json.data || [];

    if (runs.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="px-5 py-8 text-center text-slate-400">Belum ada riset pasar yang tersimpan. Saat Anda melakukan pencarian di menu 'Pencarian Keyword', Anda dapat menyimpannya sebagai riset permanen.</td></tr>`;
      return;
    }

    tbody.innerHTML = runs.map(r => `
      <tr class="hover:bg-slate-50/80 transition">
        <td class="px-5 py-3.5 font-medium text-slate-900">
          <div class="font-bold text-slate-900 cursor-pointer hover:text-emerald-600" onclick="openResearchDetail('${r.id}')">${r.name}</div>
          <div class="text-[10px] text-slate-400">Keyword: "${r.keyword}"</div>
        </td>
        <td class="px-4 py-3.5 text-slate-500 font-mono text-[11px]">${new Date(r.created_at).toLocaleDateString('id-ID', { day: 'numeric', month: 'short', year: 'numeric' })}</td>
        <td class="px-4 py-3.5">
          <span class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase bg-emerald-50 text-emerald-700 border border-emerald-200">
            ${(r.platforms || ['tokopedia']).join(', ')}
          </span>
        </td>
        <td class="px-4 py-3.5 text-center font-bold text-slate-800">${r.item_count} listing</td>
        <td class="px-4 py-3.5 text-emerald-600 font-semibold">${formatIDR(r.min_price)}</td>
        <td class="px-4 py-3.5 font-bold text-slate-900">${formatIDR(r.median_price || r.avg_price)}</td>
        <td class="px-4 py-3.5 text-right space-x-1.5 whitespace-nowrap">
          <button onclick="openResearchDetail('${r.id}')" class="px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-[11px] font-semibold transition inline-flex items-center shadow-xs">
            <i class="fa-solid fa-chart-simple mr-1 text-[10px] text-emerald-400"></i> Buka Hasil & Analisis
          </button>
          <button onclick="deleteResearchRun('${r.id}')" class="px-2 py-1 rounded-lg text-rose-600 hover:bg-rose-50 text-xs transition" title="Hapus Riset">
            <i class="fa-solid fa-trash"></i>
          </button>
        </td>
      </tr>
    `).join("");
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="7" class="px-5 py-8 text-center text-rose-500">Gagal memuat: ${e.message}</td></tr>`;
  }
}

async function openResearchDetail(id) {
  const modal = document.getElementById("research-detail-modal");
  const tbody = document.getElementById("rdm-items-tbody");
  if (!modal || !tbody) return;

  modal.classList.remove("hidden");
  tbody.innerHTML = `<tr><td colspan="9" class="px-5 py-12 text-center text-slate-400"><i class="fa-solid fa-circle-notch fa-spin text-xl text-emerald-500 mr-2"></i> Memuat data analisis & listing riset...</td></tr>`;

  try {
    const res = await fetch(`/api/v1/research-runs/${id}`);
    const json = await res.json();
    const r = json.data;
    currentRunData = r;

    const items = r.items || [];
    window.lastSearchResults = items; // Menyediakan cache untuk modal 7 pilar PDP

    // 1. Header & Badges
    document.getElementById("rdm-title").innerText = r.name;
    const dateFormatted = new Date(r.created_at).toLocaleDateString('id-ID', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
    document.getElementById("rdm-subtitle").innerText = `Kata Kunci: "${r.keyword}" • ${r.item_count} Listing Tersimpan • Platform: ${(r.platforms || ['tokopedia']).join(', ')} • Tanggal: ${dateFormatted}`;
    document.getElementById("rdm-platform-badge").innerText = (r.platforms || ['tokopedia']).join(' & ').toUpperCase();

    // 2. Stat Cards (4 Cards)
    document.getElementById("rdm-stat-count").innerText = `${r.item_count} Listing`;
    document.getElementById("rdm-stat-min").innerText = formatIDR(r.min_price);
    
    // Toko termurah
    if (items.length > 0) {
      const sortedByPrice = [...items].sort((a, b) => a.price_current - b.price_current);
      const minItem = sortedByPrice[0];
      document.getElementById("rdm-stat-min-store").innerText = `${minItem.store_name} (${minItem.store_city || '-'})`;
    } else {
      document.getElementById("rdm-stat-min-store").innerText = "-";
    }

    document.getElementById("rdm-stat-median").innerText = formatIDR(r.median_price || r.avg_price);
    document.getElementById("rdm-stat-avg").innerText = `Rata-rata: ${formatIDR(r.avg_price)}`;
    document.getElementById("rdm-stat-max").innerText = formatIDR(r.max_price);

    // 3. Dropdown Kota Toko
    const citySelect = document.getElementById("rdm-city-filter");
    if (citySelect) {
      const cities = Array.from(new Set(items.map(it => it.store_city).filter(Boolean))).sort();
      citySelect.innerHTML = `<option value="ALL">Semua Kota (${cities.length})</option>` + cities.map(c => `<option value="${c}">${c}</option>`).join("");
    }

    // 4. Render Chart.js Distribusi Harga
    renderRdmDistributionChart(items);

    // 5. Render Table Items
    filterRdmTable();

  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="9" class="px-5 py-8 text-center text-rose-500 font-semibold">Gagal memuat: ${e.message}</td></tr>`;
  }
}

function renderRdmDistributionChart(items) {
  const canvas = document.getElementById("rdm-distribution-chart");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  if (rdmChartInstance) {
    rdmChartInstance.destroy();
    rdmChartInstance = null;
  }

  if (!items || items.length === 0) return;

  // Urutkan 15 item harga termurah
  const top15 = [...items].sort((a, b) => a.price_current - b.price_current).slice(0, 15);
  const labels = top15.map((it, idx) => `#${idx + 1} ${(it.store_name || it.name).substring(0, 16)}`);
  const dataUnitPrices = top15.map(it => it.unit_price || it.price_current);
  const dataPrices = top15.map(it => it.price_current);
  const bgColors = top15.map(it => it.marketplace === 'tokopedia' ? 'rgba(16, 185, 129, 0.85)' : 'rgba(245, 158, 11, 0.85)');

  rdmChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Harga / Satuan (Standar)',
          data: dataUnitPrices,
          backgroundColor: bgColors,
          borderRadius: 6,
          barPercentage: 0.6,
        },
        {
          label: 'Harga Bersih Kemasan',
          data: dataPrices,
          type: 'line',
          borderColor: '#6366f1',
          borderWidth: 2,
          pointBackgroundColor: '#6366f1',
          pointRadius: 3,
          fill: false,
          tension: 0.2
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0f172a',
          titleFont: { size: 11, weight: 'bold' },
          bodyFont: { size: 11 },
          padding: 10,
          cornerRadius: 8,
          callbacks: {
            title: function (items) {
              const idx = items[0].dataIndex;
              return top15[idx].name;
            },
            afterTitle: function (items) {
              const idx = items[0].dataIndex;
              return `Toko: ${top15[idx].store_name} (${top15[idx].store_city || '-'})`;
            },
            label: function (context) {
              return `${context.dataset.label}: ${formatIDR(context.parsed.y)}`;
            }
          }
        }
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { font: { size: 10 }, maxRotation: 30 }
        },
        y: {
          grid: { color: 'rgba(226, 232, 240, 0.6)' },
          ticks: {
            font: { size: 10 },
            callback: function (val) {
              return 'Rp ' + (val >= 1000 ? (val / 1000) + 'k' : val);
            }
          }
        }
      }
    }
  });
}

function filterRdmTable() {
  if (!currentRunData || !currentRunData.items) return;
  const tbody = document.getElementById("rdm-items-tbody");
  if (!tbody) return;

  const q = document.getElementById("rdm-search-input")?.value.toLowerCase().trim() || "";
  const city = document.getElementById("rdm-city-filter")?.value || "ALL";
  const hideSachet = document.getElementById("rdm-hide-sachet")?.checked || false;
  const sortBy = document.getElementById("rdm-sort-by")?.value || "price_asc";

  let filtered = currentRunData.items.filter(it => {
    // 1. Text search
    if (q) {
      const matchName = (it.name || "").toLowerCase().includes(q);
      const matchStore = (it.store_name || "").toLowerCase().includes(q);
      if (!matchName && !matchStore) return false;
    }
    // 2. City filter
    if (city !== "ALL" && it.store_city !== city) return false;
    // 3. Hide sachet
    if (hideSachet && it.is_sachet) return false;
    return true;
  });

  // Sorting
  filtered.sort((a, b) => {
    const priceA = Number(a.price_current) || 0;
    const priceB = Number(b.price_current) || 0;
    const unitPriceA = Number(a.unit_price) || priceA;
    const unitPriceB = Number(b.unit_price) || priceB;

    if (sortBy === "price_asc") return priceA - priceB;
    if (sortBy === "price_desc") return priceB - priceA;
    if (sortBy === "unit_price_asc") return unitPriceA - unitPriceB;
    if (sortBy === "sold_desc") return (b.units_sold || 0) - (a.units_sold || 0);
    if (sortBy === "rating_desc") return (b.rating || 0) - (a.rating || 0);
    return 0;
  });

  // Sync cache with currently filtered & sorted items for instant PDP modal
  window.lastSearchResults = filtered;

  document.getElementById("rdm-footer-count").innerText = `Menampilkan ${filtered.length} dari total ${currentRunData.items.length} produk tersimpan`;

  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" class="px-5 py-8 text-center text-slate-400 font-medium">Tidak ada produk yang cocok dengan kriteria filter aktif.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map((it, idx) => `
    <tr class="hover:bg-slate-50 transition">
      <td class="px-3.5 py-3 text-center text-slate-400 font-mono text-[11px]">${idx + 1}</td>
      <td class="px-3.5 py-3">
        <span class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${it.marketplace === 'tokopedia' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/60' : 'bg-orange-50 text-orange-700 border border-orange-200/60'}">
          ${it.marketplace || 'tokopedia'}
        </span>
      </td>
      <td class="px-4 py-3 font-medium text-slate-900 max-w-[280px]">
        <div class="truncate font-semibold cursor-pointer hover:text-emerald-600" onclick="openProductDetail('${encodeURIComponent(it.product_url || '')}', '${it.marketplace || 'tokopedia'}', ${idx})" title="${escapeHtml(it.name || '')}">
          ${escapeHtml(it.name || 'Produk')}
        </div>
        ${it.is_sachet ? '<span class="inline-flex items-center px-1.5 py-0.2 rounded text-[9px] font-medium bg-amber-50 text-amber-700 border border-amber-200 mr-1">Sachet</span>' : ''}
        ${it.is_bundle ? '<span class="inline-flex items-center px-1.5 py-0.2 rounded text-[9px] font-medium bg-blue-50 text-blue-700 border border-blue-200 mr-1">Multi-pack</span>' : ''}
        ${it.size_label ? `<span class="text-[10px] text-slate-400 font-mono">(${it.size_label})</span>` : ''}
      </td>
      <td class="px-4 py-3 font-bold text-slate-900">${formatIDR(it.price_current)}</td>
      <td class="px-4 py-3 text-emerald-700 font-semibold">${formatIDR(it.unit_price || it.price_current)}/${it.unit_category || 'PCS'}</td>
      <td class="px-3.5 py-3 text-slate-600 font-mono">${it.units_sold ? it.units_sold + ' terjual' : '-'}</td>
      <td class="px-3.5 py-3 text-amber-500 font-medium">${it.rating > 0 ? it.rating + ' ★' : '-'}</td>
      <td class="px-4 py-3 text-slate-500 text-[11px]">
        <div class="font-medium text-slate-700 truncate max-w-[140px]">${escapeHtml(it.store_name || '-')}</div>
        <div class="text-[10px] text-slate-400">${escapeHtml(it.store_city || '-')}</div>
      </td>
      <td class="px-3.5 py-3 text-right space-x-1.5 whitespace-nowrap">
        <button onclick="openProductDetail('${encodeURIComponent(it.product_url || '')}', '${it.marketplace || 'tokopedia'}', ${idx})" 
                class="px-2.5 py-1 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200/80 text-[11px] font-semibold transition inline-flex items-center shadow-2xs">
          <i class="fa-solid fa-layer-group mr-1 text-[10px]"></i> Detail
        </button>
        <button onclick="addResultToWatchItems('${encodeURIComponent(it.product_url || '')}', '${it.marketplace || 'tokopedia'}', '${encodeURIComponent(it.name || '')}')" 
                title="Tambahkan ke Produk Pantauan Harian"
                class="px-2 py-1 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-medium transition inline-flex items-center">
          <i class="fa-solid fa-plus text-[10px]"></i>
        </button>
      </td>
    </tr>
  `).join("");
}

function toggleRdmSort(col) {
  const sel = document.getElementById("rdm-sort-by");
  if (!sel) return;
  if (col === "price") {
    sel.value = sel.value === "price_asc" ? "price_desc" : "price_asc";
  } else if (col === "unit_price") {
    sel.value = sel.value === "unit_price_asc" ? "price_desc" : "unit_price_asc";
  }
  filterRdmTable();
}

function downloadResearchRunCSV() {
  if (!currentRunData || !currentRunData.items || currentRunData.items.length === 0) {
    alert("Tidak ada data riset untuk diekspor.");
    return;
  }
  const r = currentRunData;
  const slug = (r.name || "riset_pasar").toLowerCase().replace(/[^a-z0-9]/g, "_");

  let csvContent = "\uFEFF"; // UTF-8 BOM
  csvContent += `Nama Riset: "${r.name}"\n`;
  csvContent += `Kata Kunci: "${r.keyword}"\n`;
  csvContent += `Tanggal Dibuat: ${new Date(r.created_at).toLocaleString('id-ID')}\n`;
  csvContent += `Total Listing: ${r.item_count}\n`;
  csvContent += `Median Pasar: ${r.median_price}\n`;
  csvContent += `Rata-rata: ${r.avg_price}\n\n`;

  // Headers
  csvContent += "No,Platform,Nama Produk,Harga Bersih,Harga per Satuan,Satuan,Terjual,Rating,Nama Toko,Kota Toko,URL Produk\n";

  r.items.forEach((it, idx) => {
    const cleanName = `"${(it.name || '').replace(/"/g, '""')}"`;
    const cleanStore = `"${(it.store_name || '').replace(/"/g, '""')}"`;
    const cleanCity = `"${(it.store_city || '').replace(/"/g, '""')}"`;
    const cleanUrl = `"${(it.product_url || '').replace(/"/g, '""')}"`;

    csvContent += [
      idx + 1,
      it.marketplace || "tokopedia",
      cleanName,
      it.price_current,
      it.unit_price,
      it.unit_category,
      it.units_sold || 0,
      it.rating || 0.0,
      cleanStore,
      cleanCity,
      cleanUrl
    ].join(",") + "\n";
  });

  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${slug}_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function closeResearchDetailModal() {
  const modal = document.getElementById("research-detail-modal");
  if (modal) modal.classList.add("hidden");
  if (rdmChartInstance) {
    rdmChartInstance.destroy();
    rdmChartInstance = null;
  }
}

async function deleteResearchRun(id) {
  if (!confirm("Hapus riset pasar tersimpan ini? Data akan dihapus permanen.")) return;
  try {
    const res = await fetch(`/api/v1/research-runs/${id}`, { method: "DELETE" });
    const json = await res.json();
    if (json.status === "success") {
      loadResearchRuns();
    } else {
      alert("Gagal menghapus: " + (json.errors ? json.errors.join(", ") : "Error"));
    }
  } catch (e) {
    alert("Gagal menghapus: " + e.message);
  }
}

window.addEventListener("DOMContentLoaded", () => {
  loadResearchRuns();
});
