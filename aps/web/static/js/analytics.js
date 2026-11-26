/**
 * APS Platform - Real Data Analytics & Competitor Research Charts
 * Charts: Competitor Research Bar, C4 Real Trend + P25-P75, C6 Dynamic Quadrant, C8 City Distribution.
 */

let compChartInstance = null;
let c4ChartInstance = null;
let c6ChartInstance = null;
let c8ChartInstance = null;
let analyticsFilterInitialized = false;

function _fmtIDR(val) {
  if (val === null || val === undefined || isNaN(val) || Number(val) <= 0) return "-";
  return "Rp " + Math.round(Number(val)).toLocaleString("id-ID");
}

function onAnalyticsSourceChange() {
  const src = document.getElementById("analytics-filter-source")?.value || "all";
  const runSel = document.getElementById("analytics-filter-run");
  if (runSel && src === "watch") {
    runSel.value = "all";
  }
  renderDedicatedAnalytics();
}

async function renderDedicatedAnalytics() {
  const source = document.getElementById("analytics-filter-source")?.value || "all";
  const runId = document.getElementById("analytics-filter-run")?.value || "all";
  const ownId = document.getElementById("analytics-filter-own")?.value || "auto";
  const period = document.getElementById("analytics-filter-period")?.value || "30d";
  const unit = document.getElementById("analytics-filter-unit")?.value || "auto";
  const compSort = document.getElementById("analytics-comp-sort")?.value || "cheapest";

  const params = new URLSearchParams({
    source,
    research_run_id: runId,
    own_product_id: ownId,
    period,
    unit,
    sort_competitor: compSort,
  });

  try {
    const res = await fetch(`/api/v1/analytics/overview?${params.toString()}`);
    const json = await res.json();
    const data = json.data || {};

    _populateFilterDropdowns(data.filters || {});
    _renderSummaryCards(data.summary || {}, data.competitors_chart || []);
    renderCompetitorResearchChart(data.competitors_chart || [], data.summary || {});
    renderC4MedianBandChart(data.c4_series || [], data.summary || {});
    renderC6QuadrantChart(data.c6_scatter || {}, data.summary || {});
    renderC8CityBarChart(data.c8_cities || []);
  } catch (e) {
    console.error("Error rendering analytics overview:", e);
  }
}

function _populateFilterDropdowns(filters) {
  const runSel = document.getElementById("analytics-filter-run");
  const ownSel = document.getElementById("analytics-filter-own");

  if (runSel && !analyticsFilterInitialized) {
    const prevRun = runSel.value || "all";
    const runs = filters.research_runs || [];
    const baseOpts = [
      '<option value="all">Semua Sesi Riset Tersimpan</option>',
      '<option value="latest">Sesi Riset Terbaru Saja</option>',
    ];
    runs.forEach(r => {
      const lbl = `${escapeHtml(r.name)} (${r.item_count} item • Med ${_fmtIDR(r.median_price)})`;
      baseOpts.push(`<option value="${escapeHtml(r.id)}">${lbl}</option>`);
    });
    runSel.innerHTML = baseOpts.join("");
    if (Array.from(runSel.options).some(o => o.value === prevRun)) {
      runSel.value = prevRun;
    }
  }

  if (ownSel && !analyticsFilterInitialized) {
    const prevOwn = ownSel.value || "auto";
    const owns = filters.own_products || [];
    const ownOpts = [
      '<option value="auto">Pembanding: SKU Kita Otomatis</option>',
      '<option value="none">Tanpa Garis Harga Kita</option>',
    ];
    owns.forEach(o => {
      ownOpts.push(`<option value="${escapeHtml(o.id)}">${escapeHtml(o.sku)} - ${escapeHtml(o.name)} (${_fmtIDR(o.target_price)})</option>`);
    });
    ownSel.innerHTML = ownOpts.join("");
    if (Array.from(ownSel.options).some(o => o.value === prevOwn)) {
      ownSel.value = prevOwn;
    }
  }

  analyticsFilterInitialized = true;
}

function _renderSummaryCards(summary, competitors) {
  const total = summary.total_items || 0;
  const stores = summary.distinct_stores || 0;
  const median = summary.median_price || 0;
  const p25 = summary.p25_price || 0;
  const p75 = summary.p75_price || 0;
  const ourProd = summary.our_product || {};
  const ourPrice = ourProd.target_price || 0;

  const scopeEl = document.getElementById("analytics-active-scope");
  if (scopeEl) {
    scopeEl.innerText = `Menampilkan ${total} produk (${summary.research_items_count || 0} Riset Kompetitor + ${summary.watch_items_count || 0} Pantauan Watch)`;
  }

  const samplesEl = document.getElementById("an-kpi-samples");
  const samplesSub = document.getElementById("an-kpi-samples-sub");
  if (samplesEl) samplesEl.innerText = `${total.toLocaleString("id-ID")} Listing`;
  if (samplesSub) samplesSub.innerText = `Dari ${stores} toko kompetitor unik`;

  const medEl = document.getElementById("an-kpi-median");
  const rangeEl = document.getElementById("an-kpi-range");
  if (medEl) medEl.innerText = _fmtIDR(median);
  if (rangeEl) rangeEl.innerText = p25 > 0 ? `Rentang wajar: ${_fmtIDR(p25)} – ${_fmtIDR(p75)}` : "Belum cukup sampel";

  const ourEl = document.getElementById("an-kpi-our");
  const ourSub = document.getElementById("an-kpi-our-sub");
  if (ourPrice > 0 && median > 0) {
    const diffPct = Math.round(((ourPrice - median) / median) * 1000) / 10;
    const statusTxt = diffPct <= 0 ? `${Math.abs(diffPct)}% lebih murah` : `${diffPct}% di atas median`;
    if (ourEl) {
      ourEl.innerText = _fmtIDR(ourPrice);
      ourEl.className = `text-xl font-bold ${diffPct <= 5 ? "text-emerald-600" : "text-rose-600"}`;
    }
    if (ourSub) ourSub.innerText = `${ourProd.sku || "SKU Kita"} • ${statusTxt}`;
  } else if (ourPrice > 0) {
    if (ourEl) ourEl.innerText = _fmtIDR(ourPrice);
    if (ourSub) ourSub.innerText = ourProd.label || "SKU Acuan";
  } else {
    if (ourEl) {
      ourEl.innerText = "-";
      ourEl.className = "text-xl font-bold text-slate-400";
    }
    if (ourSub) ourSub.innerText = "Tanpa pembanding SKU";
  }

  const topEl = document.getElementById("an-kpi-topcomp");
  const topSub = document.getElementById("an-kpi-topcomp-sub");
  if (competitors.length > 0) {
    const cheapest = [...competitors].sort((a, b) => a.avg_price - b.avg_price)[0];
    if (topEl) topEl.innerText = cheapest.store_name;
    if (topSub) topSub.innerText = `Rata-rata ${_fmtIDR(cheapest.avg_price)} (${cheapest.total_sold.toLocaleString("id-ID")} terjual)`;
  } else {
    if (topEl) topEl.innerText = "-";
    if (topSub) topSub.innerText = "Belum ada data kompetitor";
  }
}

// =============================================================================
// 1. CHART BARU: PERBANDINGAN HARGA KOMPETITOR HASIL RISET & PANTAUAN
// =============================================================================
function renderCompetitorResearchChart(competitors, summary) {
  const ctx = document.getElementById("competitorResearchChart");
  const tableEl = document.getElementById("competitor-mini-table");
  const guideEl = document.getElementById("comp-chart-guide");
  if (!ctx) return;
  if (compChartInstance) compChartInstance.destroy();

  const ourPrice = (summary.our_product && summary.our_product.target_price) || 0;

  if (!competitors.length) {
    if (tableEl) {
      tableEl.innerHTML = `<div class="p-5 text-center text-slate-400">Belum ada data kompetitor untuk filter ini. Coba pilih "Semua Sesi Riset" atau lakukan Pencarian Keyword.</div>`;
    }
    compChartInstance = new Chart(ctx, {
      type: "bar",
      data: { labels: ["Belum Ada Data"], datasets: [{ label: "Harga", data: [0], backgroundColor: ["#cbd5e1"] }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });
    return;
  }

  const labels = competitors.map(c => (c.is_starred ? "★ " : "") + (c.store_name.length > 22 ? c.store_name.slice(0, 22) + "…" : c.store_name));
  const avgPrices = competitors.map(c => c.avg_price);
  const colors = competitors.map(c => {
    if (ourPrice > 0 && c.avg_price < ourPrice) return "#f43f5e"; // Lebih murah dari SKU kita (undercut risk)
    if (c.is_starred) return "#f59e0b"; // Kompetitor prioritas (starred)
    return "#10b981"; // Kita lebih murah/kompetitif
  });

  // Update guide summary dynamically
  if (guideEl) {
    const undercutters = ourPrice > 0 ? competitors.filter(c => c.avg_price < ourPrice).length : 0;
    guideEl.innerHTML = ourPrice > 0
      ? `<strong>Kesimpulan Cepat:</strong> Dari <strong>${competitors.length} toko</strong> ditampilkan, ada <strong>${undercutters} toko</strong> berbatang <span class="text-rose-600 font-semibold">merah</span> (harga di bawah target SKU kita <strong>${_fmtIDR(ourPrice)}</strong>) dan <strong>${competitors.length - undercutters} toko</strong> berbatang <span class="text-emerald-700 font-semibold">hijau/kuning</span> (lebih mahal dari SKU kita).`
      : `<strong>Cara baca:</strong> Grafik menampilkan rata-rata harga tiap toko hasil riset &amp; pantauan (★ menandakan kompetitor prioritas). Arahkan mouse ke batang untuk rincian produk, kota, &amp; jumlah terjual.`;
  }

  // Inline plugin to draw vertical dashed reference line for our_price
  const refLinePlugin = {
    id: "ourPriceRefLine",
    afterDatasetsDraw(chart) {
      if (!ourPrice || ourPrice <= 0) return;
      const xScale = chart.scales.x;
      const yScale = chart.scales.y;
      if (!xScale || !yScale) return;
      const xPos = xScale.getPixelForValue(ourPrice);
      if (xPos < xScale.left || xPos > xScale.right) return;
      const c = chart.ctx;
      c.save();
      c.beginPath();
      c.setLineDash([5, 4]);
      c.lineWidth = 2;
      c.strokeStyle = "#1d4ed8";
      c.moveTo(xPos, yScale.top);
      c.lineTo(xPos, yScale.bottom);
      c.stroke();
      c.fillStyle = "#1e40af";
      c.font = "bold 10px Inter, sans-serif";
      c.fillText(`SKU Kita: ${_fmtIDR(ourPrice)}`, Math.min(xPos + 4, xScale.right - 105), yScale.top + 12);
      c.restore();
    },
  };

  compChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Rata-rata Harga Toko",
        data: avgPrices,
        backgroundColor: colors,
        borderRadius: 6,
      }],
    },
    plugins: [refLinePlugin],
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => {
              const c = competitors[item.dataIndex];
              const diff = (c.delta_vs_our_pct !== null && c.delta_vs_our_pct !== undefined)
                ? ` (${c.delta_vs_our_pct > 0 ? "+" : ""}${c.delta_vs_our_pct}% vs Kita)`
                : "";
              return [
                ` Rata-rata: ${_fmtIDR(c.avg_price)}${diff}`,
                ` Rentang: ${_fmtIDR(c.min_price)} – ${_fmtIDR(c.max_price)}`,
                ` Terjual: ${c.total_sold.toLocaleString("id-ID")} unit | Kota: ${c.store_city}`,
                ` Sumber: ${c.source_badge} (${c.listing_count} produk)`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: {
            callback: (v) => v >= 1000 ? "Rp " + Math.round(v / 1000) + "k" : "Rp " + v,
            font: { size: 10 },
          },
          grid: { color: "#f1f5f9" },
        },
        y: {
          grid: { display: false },
          ticks: { font: { size: 10, weight: "600" } },
        },
      },
    },
  });

  if (tableEl) {
    tableEl.innerHTML = competitors.map((c, idx) => {
      const isCheaper = ourPrice > 0 && c.avg_price < ourPrice;
      const badgeCls = isCheaper ? "bg-rose-50 text-rose-700 border-rose-200" : "bg-emerald-50 text-emerald-700 border-emerald-200";
      const deltaTxt = (c.delta_vs_our_pct !== null && c.delta_vs_our_pct !== undefined)
        ? `${c.delta_vs_our_pct > 0 ? "+" : ""}${c.delta_vs_our_pct}%`
        : `${c.listing_count} item`;
      return `
        <div class="px-3.5 py-2.5 flex items-center justify-between gap-2 hover:bg-slate-50 transition">
          <div class="min-w-0">
            <div class="flex items-center space-x-1.5">
              <span class="text-[10px] font-bold text-slate-400">#${idx + 1}</span>
              <span class="font-bold text-slate-800 truncate">${c.is_starred ? "★ " : ""}${escapeHtml(c.store_name)}</span>
              <span class="px-1.5 py-0.2 rounded text-[9px] font-semibold bg-slate-100 text-slate-600 shrink-0">${escapeHtml(c.source_badge)}</span>
            </div>
            <p class="text-[10px] text-slate-500 truncate mt-0.5">${escapeHtml(c.store_city)} • ${c.total_sold.toLocaleString("id-ID")} terjual • ${escapeHtml(c.sample_product)}</p>
          </div>
          <div class="text-right shrink-0">
            <p class="font-bold text-slate-900">${_fmtIDR(c.avg_price)}</p>
            <span class="inline-block px-1.5 py-0.2 rounded text-[9px] font-bold border ${badgeCls}">${deltaTxt}</span>
          </div>
        </div>
      `;
    }).join("");
  }
}

// =============================================================================
// 2. CHART C4: TREN MEDIAN HARGA & PITA P25-P75 REAL BERDASARKAN DATA DB
// =============================================================================
function renderC4MedianBandChart(series, summary) {
  const ctx = document.getElementById("c4MedianBandChart");
  const guideEl = document.getElementById("c4-chart-guide");
  if (!ctx) return;
  if (c4ChartInstance) c4ChartInstance.destroy();

  if (!series.length) {
    c4ChartInstance = new Chart(ctx, {
      type: "line",
      data: { labels: ["Belum Ada Riwayat"], datasets: [{ label: "Median", data: [0] }] },
      options: { responsive: true, maintainAspectRatio: false },
    });
    return;
  }

  const labels = series.map(s => s.label);
  const medianTrend = series.map(s => s.median);
  const p25Trend = series.map(s => s.p25);
  const p75Trend = series.map(s => s.p75);
  const ourPrice = (summary.our_product && summary.our_product.target_price) || 0;

  if (guideEl && series.length > 0) {
    const latest = series[series.length - 1];
    guideEl.innerHTML = `<strong>Kesimpulan Cepat:</strong> Titik terbaru (<strong>${escapeHtml(latest.label)}</strong>, ${latest.count} data) memiliki Median Pasar <strong>${_fmtIDR(latest.median)}</strong> dengan rentang harga normal mayoritas toko (P25–P75) di <strong>${_fmtIDR(latest.p25)} – ${ _fmtIDR(latest.p75)}</strong>.` +
      (ourPrice > 0 ? ` Garis hijau putus-putus menandai target SKU kita di <strong>${_fmtIDR(ourPrice)}</strong>.` : "");
  }

  const datasets = [
    {
      label: "P75 (Batas Atas Wajar)",
      data: p75Trend,
      borderColor: "rgba(59, 130, 246, 0.25)",
      backgroundColor: "rgba(59, 130, 246, 0.10)",
      fill: "+1",
      pointRadius: 2,
      tension: 0.25,
    },
    {
      label: "P25 (Batas Bawah Wajar)",
      data: p25Trend,
      borderColor: "rgba(59, 130, 246, 0.25)",
      backgroundColor: "transparent",
      pointRadius: 2,
      tension: 0.25,
    },
    {
      label: "Median Pasar",
      data: medianTrend,
      borderColor: "#2563eb",
      backgroundColor: "#2563eb",
      borderWidth: 2.5,
      pointRadius: 4,
      pointHoverRadius: 6,
      tension: 0.25,
    },
  ];

  if (ourPrice > 0) {
    datasets.push({
      label: `Target SKU Kita (${_fmtIDR(ourPrice)})`,
      data: labels.map(() => ourPrice),
      borderColor: "#10b981",
      borderWidth: 2,
      borderDash: [6, 5],
      pointRadius: 3,
      pointBackgroundColor: "#10b981",
      tension: 0,
    });
  }

  c4ChartInstance = new Chart(ctx, {
    type: "line",
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: "top",
          labels: { font: { size: 10 }, usePointStyle: true, boxWidth: 8 },
        },
        tooltip: {
          callbacks: {
            afterTitle: (items) => {
              const idx = items[0]?.dataIndex ?? 0;
              const row = series[idx];
              return row ? `Sampel pada waktu ini: ${row.count} produk (Min ${_fmtIDR(row.min)} - Max ${_fmtIDR(row.max)})` : "";
            },
            label: (item) => ` ${item.dataset.label}: ${_fmtIDR(item.parsed.y)}`,
          },
        },
      },
      scales: {
        y: {
          ticks: {
            callback: (v) => v >= 1000 ? "Rp " + Math.round(v / 1000) + "k" : "Rp " + v,
            font: { size: 10 },
          },
          grid: { color: "#f1f5f9" },
        },
        x: {
          grid: { display: false },
          ticks: { font: { size: 10 } },
        },
      },
    },
  });
}

// =============================================================================
// 3. CHART C6: KUADRAN HARGA VS PENJUALAN (REAL UNITS_SOLD & DYNAMIC MEDIAN)
// =============================================================================
function renderC6QuadrantChart(c6Data, summary) {
  const ctx = document.getElementById("c6QuadrantChart");
  if (!ctx) return;
  if (c6ChartInstance) c6ChartInstance.destroy();

  const points = c6Data.points || [];
  const midX = c6Data.mid_x || 0;
  const midY = c6Data.mid_y || 0;
  const qCounts = c6Data.quadrant_counts || { Q1: 0, Q2: 0, Q3: 0, Q4: 0 };

  ["1", "2", "3", "4"].forEach(num => {
    const el = document.getElementById(`c6-cnt-q${num}`);
    if (el) el.innerText = qCounts[`Q${num}`] ?? 0;
  });

  const subEl = document.getElementById("c6-threshold-subtitle");
  if (subEl) {
    subEl.innerText = midX > 0
      ? `Garis pembatas: Median Harga ${_fmtIDR(midX)} & Median Terjual ${midY.toLocaleString("id-ID")} unit`
      : "Belum cukup data kuadran";
  }

  // Draw dashed crosshair quadrant lines right on canvas
  const quadrantCrosshairPlugin = {
    id: "quadrantCrosshair",
    beforeDatasetsDraw(chart) {
      if (!midX || points.length === 0) return;
      const xScale = chart.scales.x;
      const yScale = chart.scales.y;
      if (!xScale || !yScale) return;
      const px = xScale.getPixelForValue(midX);
      const py = yScale.getPixelForValue(midY);
      const c = chart.ctx;
      c.save();
      c.setLineDash([4, 4]);
      c.lineWidth = 1.5;
      c.strokeStyle = "#64748b";

      if (px >= xScale.left && px <= xScale.right) {
        c.beginPath();
        c.moveTo(px, yScale.top);
        c.lineTo(px, yScale.bottom);
        c.stroke();
      }
      if (py >= yScale.top && py <= yScale.bottom) {
        c.beginPath();
        c.moveTo(xScale.left, py);
        c.lineTo(xScale.right, py);
        c.stroke();
      }
      c.restore();
    },
  };

  c6ChartInstance = new Chart(ctx, {
    type: "scatter",
    data: {
      datasets: [{
        label: "Produk Kompetitor",
        data: points,
        backgroundColor: (item) => {
          const pt = item.raw;
          if (!pt) return "#94a3b8";
          if (pt.quadrant === "Q1") return "#10b981"; // Murah - Laku
          if (pt.quadrant === "Q2") return "#3b82f6"; // Mahal - Laku
          if (pt.quadrant === "Q3") return "#94a3b8"; // Murah - Sepi
          return "#f43f5e";                           // Mahal - Sepi
        },
        pointRadius: 5.5,
        pointHoverRadius: 8,
      }],
    },
    plugins: [quadrantCrosshairPlugin],
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => {
              const p = item.raw;
              return [
                ` [${p.quadrant}] ${p.quadrant_label}`,
                ` Toko: ${p.store} (${p.city})`,
                ` Produk: ${(p.name || "").slice(0, 40)}`,
                ` Harga: ${_fmtIDR(p.x)} | Terjual: ${(p.y || 0).toLocaleString("id-ID")} unit`,
                ` Sumber: ${p.source_label}`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          title: { display: true, text: "Harga Jual (Rp) — Kiri Lebih Murah", font: { size: 10, weight: "600" } },
          ticks: {
            callback: (v) => v >= 1000 ? "Rp " + Math.round(v / 1000) + "k" : "Rp " + v,
            font: { size: 9 },
          },
          grid: { color: "#f1f5f9" },
        },
        y: {
          beginAtZero: true,
          title: { display: true, text: "Total Terjual Asli (Unit) — Atas Lebih Laku", font: { size: 10, weight: "600" } },
          ticks: { font: { size: 9 } },
          grid: { color: "#f1f5f9" },
        },
      },
    },
  });
}

// =============================================================================
// 4. CHART C8: SEBARAN WILAYAH / KOTA SELLER & RATA-RATA HARGA
// =============================================================================
function renderC8CityBarChart(cities) {
  const ctx = document.getElementById("c8CityBarChart");
  const subEl = document.getElementById("c8-city-summary");
  if (!ctx) return;
  if (c8ChartInstance) c8ChartInstance.destroy();

  if (!cities.length) {
    c8ChartInstance = new Chart(ctx, {
      type: "bar",
      data: { labels: ["Belum Ada Data Kota"], datasets: [{ data: [0], backgroundColor: ["#cbd5e1"] }] },
      options: { indexAxis: "y", responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });
    return;
  }

  if (subEl) {
    const top = cities[0];
    subEl.innerHTML = `<span>Kota terpadat: <strong class="text-slate-800">${escapeHtml(top.city)}</strong> (${top.listing_count} listing / ${top.store_count} toko)</span><span class="text-slate-600 font-semibold">Rata-rata: ${_fmtIDR(top.avg_price)}</span>`;
  }

  c8ChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: cities.map(c => c.city),
      datasets: [{
        label: "Jumlah Listing",
        data: cities.map(c => c.listing_count),
        backgroundColor: ["#f59e0b", "#3b82f6", "#10b981", "#8b5cf6", "#ec4899", "#64748b", "#06b6d4", "#84cc16"],
        borderRadius: 6,
      }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => {
              const c = cities[item.dataIndex];
              return [
                ` Jumlah Produk: ${c.listing_count} listing (${c.store_count} toko unik)`,
                ` Rata-rata Harga Kota Ini: ${_fmtIDR(c.avg_price)}`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: { precision: 0, font: { size: 10 } },
          grid: { color: "#f1f5f9" },
        },
        y: {
          grid: { display: false },
          ticks: { font: { size: 10, weight: "600" } },
        },
      },
    },
  });
}

window.addEventListener("DOMContentLoaded", () => {
  renderDedicatedAnalytics();
});
