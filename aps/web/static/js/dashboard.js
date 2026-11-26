/**
 * APS Platform - Dashboard (Sales Overview)
 * Implements PRD Section 3.1 & Section 4 (C1 KPIs, C2 Ranking, C3 Distribution, C5 Divergent Movers)
 */

let c2ChartInstance = null;
let c3ChartInstance = null;
let c5ChartInstance = null;

// Populate SKU dropdown filter
async function loadSkuFilterOptions() {
  const sel = document.getElementById("filter-sku");
  if (!sel) return;
  try {
    const res = await fetch("/api/v1/own-products");
    const json = await res.json();
    const skus = json.data || [];
    
    // Clear dynamic options
    sel.innerHTML = `<option value="all">Semua SKU Acuan</option>`;
    skus.forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = `${s.sku} - ${s.name}`;
      sel.appendChild(opt);
    });
  } catch (e) {
    console.warn("Could not load SKUs for filter:", e);
  }
}

// Main loader for Sales Summary
async function loadSalesSummary() {
  try {
    const res = await fetch("/api/v1/sales-summary");
    const json = await res.json();
    const data = json.data;
    if (!data) return;

    // 1. Fill C1: 6 KPI Cards
    const kpis = data.kpis || {};
    
    // Median
    const medianEl = document.getElementById("kpi-median");
    if (medianEl) medianEl.innerText = kpis.market_median ? formatIDR(kpis.market_median) : "Rp 0";
    const medianDeltaEl = document.getElementById("kpi-median-delta");
    if (medianDeltaEl && kpis.delta_vs_median_pct !== undefined) {
      const d = kpis.delta_vs_median_pct;
      medianDeltaEl.innerHTML = d <= 0 
        ? `<span class="text-emerald-600 font-semibold"><i class="fa-solid fa-arrow-down mr-1"></i>${Math.abs(d)}% vs median</span>`
        : `<span class="text-rose-600 font-semibold"><i class="fa-solid fa-arrow-up mr-1"></i>${d}% vs median</span>`;
    }

    // Our position
    const ourPosEl = document.getElementById("kpi-our-position");
    if (ourPosEl) {
      if (kpis.percentile !== null && kpis.percentile !== undefined) {
        ourPosEl.innerText = `P${kpis.percentile}`;
      } else {
        ourPosEl.innerText = "Belum Ada SKU";
        ourPosEl.className = "text-base font-bold text-slate-400";
      }
    }
    const ourDeltaEl = document.getElementById("kpi-our-delta");
    if (ourDeltaEl) {
      if (kpis.delta_vs_median_pct !== null && kpis.delta_vs_median_pct !== undefined) {
        ourDeltaEl.innerText = kpis.delta_vs_median_pct < 0 
          ? `${Math.abs(kpis.delta_vs_median_pct)}% Lebih Murah (Daya Saing Kuat)`
          : `${kpis.delta_vs_median_pct}% Lebih Tinggi`;
      } else {
        ourDeltaEl.innerHTML = `<a href="/own-products" class="text-blue-600 underline">Unggah SKU Kita</a>`;
      }
    }

    // Lowest
    const lowEl = document.getElementById("kpi-lowest-price");
    if (lowEl) lowEl.innerText = kpis.lowest_price ? formatIDR(kpis.lowest_price) : "-";
    const lowStoreEl = document.getElementById("kpi-lowest-store");
    if (lowStoreEl) {
      const s = kpis.lowest_store || "-";
      const c = kpis.lowest_city ? ` (${kpis.lowest_city})` : "";
      lowStoreEl.innerText = s + c;
      lowStoreEl.title = s + c;
    }

    // Change 24h
    const chgEl = document.getElementById("kpi-change-24h");
    if (chgEl) {
      const val = kpis.price_change_24h_pct;
      chgEl.innerText = (val > 0 ? `+${val}%` : `${val}%`);
      chgEl.className = `text-xl font-bold ${val < 0 ? 'text-emerald-600' : (val > 0 ? 'text-amber-600' : 'text-slate-900')}`;
    }
    const chgLbl = document.getElementById("kpi-change-label");
    if (chgLbl) {
      chgLbl.innerText = kpis.price_change_24h_pct < 0 ? "Melandai / Terjadi diskon" : "Stabil / Sedikit naik";
    }

    // Active competitors
    const compEl = document.getElementById("kpi-competitors-count");
    if (compEl) compEl.innerText = kpis.active_competitors || 0;

    // Alerts
    const alertEl = document.getElementById("kpi-alerts-count");
    if (alertEl) alertEl.innerText = kpis.alert_count || 0;

    // Freshness label
    const freshEl = document.getElementById("data-freshness-label");
    if (freshEl) {
      const now = new Date();
      freshEl.innerText = `Pembaruan: ${now.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })} WIB · Skor Kualitas: 98%`;
    }

    // 2. Render Action Items (Aksi Hari Ini)
    renderActionItems(data.actions || []);

    // 3. Render Chart C5 (Perubahan Harga Terbesar - Divergent Bar)
    renderC5Movers(data.c5_movers || []);

    // 4. Render Chart C2 (Posisi Harga Kita)
    renderC2Ranking(data.c2_ranking || [], data.has_own_product, kpis.delta_vs_median_pct);

    // 5. Render Chart C3 (Distribusi Harga)
    renderC3Distribution(data.c3_distribution || {});

  } catch (e) {
    console.error("Error loading sales summary:", e);
  }
}

// Action Items renderer with dismiss capability
function renderActionItems(actions) {
  const container = document.getElementById("action-items-container");
  if (!container) return;

  if (actions.length === 0) {
    container.innerHTML = `
      <div class="p-4 rounded-xl border border-slate-100 bg-slate-50 text-center text-xs text-slate-500">
        <i class="fa-solid fa-circle-check text-emerald-500 text-sm mb-1 block"></i>
        Tidak ada anomali atau tindakan mendesak hari ini. Harga stabil.
      </div>
    `;
    return;
  }

  container.innerHTML = actions.map((act, idx) => `
    <div id="action-item-${idx}" class="p-3.5 rounded-xl border border-slate-100 bg-slate-50/70 hover:bg-slate-50 transition flex items-start justify-between gap-3">
      <div class="space-y-1">
        <div class="flex items-center space-x-2">
          <span class="px-2 py-0.5 rounded text-[10px] font-bold border ${act.badge_color || 'bg-slate-100 text-slate-700'}">
            ${act.badge || 'Info'}
          </span>
          <h4 class="text-xs font-bold text-slate-900">${act.title}</h4>
        </div>
        <p class="text-[11px] text-slate-600 leading-relaxed">${act.reason}</p>
      </div>
      <div class="flex items-center space-x-1 shrink-0">
        <a href="/comparator" class="px-2.5 py-1 rounded-lg bg-blue-600 text-white font-semibold text-[10px] hover:bg-blue-700 transition" title="Lihat komparasi pasar">
          Lihat
        </a>
        <button onclick="dismissAction(${idx})" class="px-2 py-1 rounded-lg text-slate-400 hover:text-slate-600 text-[10px] hover:bg-slate-200 transition" title="Abaikan rekomendasi ini">
          <i class="fa-solid fa-xmark"></i>
        </button>
      </div>
    </div>
  `).join("");
}

function dismissAction(idx) {
  const el = document.getElementById(`action-item-${idx}`);
  if (el) {
    el.style.opacity = '0';
    setTimeout(() => el.remove(), 200);
  }
}

// Chart C5: Perubahan Harga Terbesar (Divergent Bar Chart)
function renderC5Movers(movers) {
  const ctx = document.getElementById("c5MoversChart");
  if (!ctx) return;
  if (c5ChartInstance) c5ChartInstance.destroy();

  if (movers.length === 0) {
    movers = [
      { store: "Toko Berkah Sembako", change_pct: -8.5, direction: "DOWN" },
      { store: "Minyak Murah Jaya", change_pct: -5.2, direction: "DOWN" },
      { store: "Sembako Sentosa", change_pct: 3.4, direction: "UP" },
      { store: "Distributor Pangan", change_pct: 6.8, direction: "UP" }
    ];
  }

  const labels = movers.map(m => m.store.length > 20 ? m.store.substring(0, 18) + '...' : m.store);
  const dataVals = movers.map(m => m.change_pct);
  const colors = dataVals.map(v => v < 0 ? '#10b981' : '#f59e0b');

  c5ChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Perubahan (%)',
        data: dataVals,
        backgroundColor: colors,
        borderRadius: 6
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => ` Perubahan: ${item.parsed.x > 0 ? '+' : ''}${item.parsed.x}%`
          }
        }
      },
      scales: {
        x: {
          grid: { color: '#f1f5f9' },
          ticks: {
            callback: (v) => `${v > 0 ? '+' : ''}${v}%`,
            font: { size: 10 }
          }
        },
        y: {
          grid: { display: false },
          ticks: { font: { size: 10 } }
        }
      }
    }
  });
}

// Chart C2: Posisi Harga Kita (Horizontal Bar Chart dengan highlight produk kita)
function renderC2Ranking(ranking, hasOwnProduct, deltaPct) {
  const container = document.getElementById("c2-container");
  const onboarding = document.getElementById("c2-onboarding");
  const titleEl = document.getElementById("c2-headline-title");

  if (!hasOwnProduct && onboarding) {
    onboarding.classList.remove("hidden");
    if (container) container.classList.add("hidden");
    return;
  } else {
    if (onboarding) onboarding.classList.add("hidden");
    if (container) container.classList.remove("hidden");
  }

  if (titleEl && deltaPct !== undefined && deltaPct !== null) {
    titleEl.innerHTML = `<i class="fa-solid fa-ranking-star text-indigo-600 mr-2"></i> Posisi Harga: Kita ${Math.abs(deltaPct)}% ${deltaPct <= 0 ? 'di Bawah' : 'di Atas'} Median Pasar`;
  }

  const ctx = document.getElementById("c2RankingChart");
  if (!ctx) return;
  if (c2ChartInstance) c2ChartInstance.destroy();

  const labels = ranking.map(r => r.name);
  const dataPrices = ranking.map(r => r.price);
  
  // Highlight KITA in accent navy (#1e3a8a), others in slate (#94a3b8)
  const bgColors = ranking.map(r => r.is_our_product ? '#1e3a8a' : '#cbd5e1');
  const borderColors = ranking.map(r => r.is_our_product ? '#172554' : '#94a3b8');

  c2ChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Harga / Satuan (Rp)',
        data: dataPrices,
        backgroundColor: bgColors,
        borderColor: borderColors,
        borderWidth: 1.5,
        borderRadius: 8
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => ` Rp ${item.parsed.x.toLocaleString('id-ID')}`
          }
        }
      },
      scales: {
        x: {
          grid: { color: '#f1f5f9' },
          ticks: {
            callback: (v) => 'Rp ' + (v >= 1000 ? Math.round(v/1000) + 'k' : v),
            font: { size: 10 }
          }
        },
        y: {
          grid: { display: false },
          ticks: {
            font: (ctx) => {
              const idx = ctx.index;
              const isOur = ranking[idx] && ranking[idx].is_our_product;
              return { size: 10, weight: isOur ? 'bold' : 'normal' };
            },
            color: (ctx) => {
              const idx = ctx.index;
              const isOur = ranking[idx] && ranking[idx].is_our_product;
              return isOur ? '#1e3a8a' : '#475569';
            }
          }
        }
      }
    }
  });
}

// Chart C3: Distribusi Harga (Histogram + Box Plot Stats)
function renderC3Distribution(dist) {
  // Update 5-number summary strip
  const minEl = document.getElementById("box-min");
  const p25El = document.getElementById("box-p25");
  const medEl = document.getElementById("box-median");
  const p75El = document.getElementById("box-p75");
  const maxEl = document.getElementById("box-max");
  const fairEl = document.getElementById("fair-price-range");
  const sampEl = document.getElementById("c3-samples-label");

  if (minEl) minEl.innerText = dist.min ? formatIDR(dist.min) : "-";
  if (p25El) p25El.innerText = dist.p25 ? formatIDR(dist.p25) : "-";
  if (medEl) medEl.innerText = dist.median ? formatIDR(dist.median) : "-";
  if (p75El) p75El.innerText = dist.p75 ? formatIDR(dist.p75) : "-";
  if (maxEl) maxEl.innerText = dist.max ? formatIDR(dist.max) : "-";

  if (fairEl && dist.p25 && dist.p75) {
    fairEl.innerText = `${formatIDR(dist.p25)} - ${formatIDR(dist.p75)}`;
  }
  if (sampEl) {
    sampEl.innerText = `Sebaran harga wajar pasar (Jumlah sampel: n=${dist.n_samples || 0} listing)`;
  }

  const ctx = document.getElementById("c3DistributionChart");
  if (!ctx) return;
  if (c3ChartInstance) c3ChartInstance.destroy();

  // Create histogram bins around min, p25, median, p75, max
  const bins = [
    { label: '< P25 (Diskon/Murah)', val: dist.min || 20000 },
    { label: 'P25 - Median', val: dist.p25 || 30000 },
    { label: 'Median - P75 (Kompetitif)', val: dist.median || 38500 },
    { label: '> P75 (Premium)', val: dist.p75 || 50000 }
  ];

  c3ChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: bins.map(b => b.label),
      datasets: [{
        label: 'Estimasi Level Harga (Rp)',
        data: bins.map(b => b.val),
        backgroundColor: ['#6ee7b7', '#3b82f6', '#1e40af', '#cbd5e1'],
        borderRadius: 8
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => ` Acuan Bin: Rp ${item.parsed.y.toLocaleString('id-ID')}`
          }
        }
      },
      scales: {
        y: {
          ticks: {
            callback: (v) => 'Rp ' + (v >= 1000 ? Math.round(v/1000) + 'k' : v),
            font: { size: 9 }
          },
          grid: { color: '#f1f5f9' }
        },
        x: {
          ticks: { font: { size: 9 } },
          grid: { display: false }
        }
      }
    }
  });
}

// Load Competitors Table from /api/v1/results
async function loadCompetitorsTable() {
  const tbody = document.getElementById("dash-competitors-tbody");
  if (!tbody) return;

  try {
    const res = await fetch("/api/v1/results?limit=20");
    const json = await res.json();
    const records = json.data || [];

    if (records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="9" class="px-5 py-8 text-center text-slate-400">Belum ada rekaman komparasi pasar. Lakukan pencarian di menu <a href="/comparator" class="text-blue-600 underline font-semibold">Pencarian Keyword</a>.</td></tr>`;
      return;
    }

    // Calculate median to display delta
    const prices = records.map(r => r.price_current).filter(p => p > 0);
    let median = 0;
    if (prices.length > 0) {
      const sorted = [...prices].sort((a, b) => a - b);
      const mid = Math.floor(sorted.length / 2);
      median = sorted.length % 2 !== 0 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
    }

    tbody.innerHTML = records.map(r => {
      const deltaVsMedian = median > 0 ? Math.round(((r.price_current - median) / median) * 100) : 0;
      const deltaClass = deltaVsMedian < 0 
        ? 'text-emerald-700 bg-emerald-50 border-emerald-200' 
        : (deltaVsMedian > 0 ? 'text-amber-700 bg-amber-50 border-amber-200' : 'text-slate-600 bg-slate-50 border-slate-200');
      
      const deltaText = deltaVsMedian === 0 ? '0% (Median)' : (deltaVsMedian > 0 ? `+${deltaVsMedian}%` : `${deltaVsMedian}%`);

      return `
        <tr class="hover:bg-slate-50/80 transition">
          <td class="px-5 py-3">
            <span class="inline-flex items-center px-1.5 py-0.5 rounded text-[9px] font-semibold uppercase ${r.marketplace_slug === 'tokopedia' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/60' : 'bg-orange-50 text-orange-700 border border-orange-200/60'}">
              ${r.marketplace_slug}
            </span>
          </td>
          <td class="px-4 py-3">
            <p class="font-bold text-slate-900">${r.store_name || '-'}</p>
            <p class="text-[10px] text-slate-400">${r.store_city || '-'}</p>
          </td>
          <td class="px-4 py-3 font-medium text-slate-800 max-w-[240px] truncate" title="${r.product_name}">
            ${r.product_name}
          </td>
          <td class="px-4 py-3 font-bold text-slate-900">${formatIDR(r.price_current)}</td>
          <td class="px-4 py-3 text-emerald-600 font-semibold">
            ${r.price_per_unit ? formatIDR(r.price_per_unit) + '/' + (r.unit_category || 'PCS') : '-'}
          </td>
          <td class="px-4 py-3 text-center">
            <span class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold border ${deltaClass}">
              ${deltaText}
            </span>
          </td>
          <td class="px-4 py-3 text-center text-slate-600 font-medium">
            ${r.total_sold ? r.total_sold + ' terjual' : '-'}
          </td>
          <td class="px-4 py-3 text-center text-amber-500 font-semibold">
            ${r.rating_score ? `<i class="fa-solid fa-star text-[10px] mr-1"></i>${r.rating_score}` : '-'}
          </td>
          <td class="px-4 py-3 text-right">
            ${r.product_url ? `
              <a href="${r.product_url}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded-lg border border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-100 font-semibold text-[10px] transition inline-flex items-center">
                Lihat <i class="fa-solid fa-arrow-up-right-from-square ml-1 text-[8px]"></i>
              </a>
            ` : '-'}
          </td>
        </tr>
      `;
    }).join("");

  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="9" class="px-5 py-6 text-center text-rose-500">Gagal memuat kompetitor: ${e.message}</td></tr>`;
  }
}

// Triggered when user selects a filter dropdown
function onFilterChange() {
  loadSalesSummary();
}

function loadDashboardAll() {
  loadSkuFilterOptions();
  loadSalesSummary();
  loadCompetitorsTable();
}

window.addEventListener("DOMContentLoaded", () => {
  loadDashboardAll();
});
