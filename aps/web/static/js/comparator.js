/**
 * APS Platform - Advanced Comparator & Market Research Filter Suite (PRD Section 11)
 */

let lastSearchResults = [];
let searchDistChartInstance = null;
let currentSortColumn = 'price';
let currentSortAsc = true;

// Chip state
let mustChips = [];
let excludeChips = [];

document.addEventListener("DOMContentLoaded", function () {
  updateConfigSummary();
});

function setSearchChip(kw) {
  const el = document.getElementById('full-search-query');
  if (el) {
    el.value = kw;
    updateConfigSummary();
    handleFullSearch(new Event('submit'));
  }
}

// -----------------------------------------------------------------------------
// CHIP MANAGEMENT (KATA WAJIB & KECUALIKAN KATA)
// -----------------------------------------------------------------------------
function addMustChip() {
  const input = document.getElementById("must-include-input");
  if (!input) return;
  const val = input.value.trim();
  if (val && !mustChips.includes(val.toLowerCase())) {
    mustChips.push(val.toLowerCase());
    input.value = "";
    renderChips();
    updateConfigSummary();
  }
}

function addDirectMust(word) {
  if (word && !mustChips.includes(word.toLowerCase())) {
    mustChips.push(word.toLowerCase());
    renderChips();
    updateConfigSummary();
  }
}

function removeMustChip(idx) {
  mustChips.splice(idx, 1);
  renderChips();
  updateConfigSummary();
}

function addExcludeChip() {
  const input = document.getElementById("exclude-words-input");
  if (!input) return;
  const val = input.value.trim();
  if (val && !excludeChips.includes(val.toLowerCase())) {
    excludeChips.push(val.toLowerCase());
    input.value = "";
    renderChips();
    updateConfigSummary();
  }
}

function addDirectExclude(word) {
  if (word && !excludeChips.includes(word.toLowerCase())) {
    excludeChips.push(word.toLowerCase());
    renderChips();
    updateConfigSummary();
  }
}

function removeExcludeChip(idx) {
  excludeChips.splice(idx, 1);
  renderChips();
  updateConfigSummary();
}

function renderChips() {
  const mustContainer = document.getElementById("must-chips-container");
  if (mustContainer) {
    mustContainer.innerHTML = mustChips.map((c, i) => `
      <span class="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">
        ${c}
        <button type="button" onclick="removeMustChip(${i})" class="ml-1 text-emerald-600 hover:text-emerald-900 focus:outline-none">
          <i class="fa-solid fa-xmark text-[10px]"></i>
        </button>
      </span>
    `).join("");
  }

  const excludeContainer = document.getElementById("exclude-chips-container");
  if (excludeContainer) {
    excludeContainer.innerHTML = excludeChips.map((c, i) => `
      <span class="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold bg-rose-100 text-rose-800 border border-rose-200">
        ${c}
        <button type="button" onclick="removeExcludeChip(${i})" class="ml-1 text-rose-600 hover:text-rose-900 focus:outline-none">
          <i class="fa-solid fa-xmark text-[10px]"></i>
        </button>
      </span>
    `).join("");
  }
}

// -----------------------------------------------------------------------------
// LIVE DYNAMIC CONFIGURATION SUMMARY
// -----------------------------------------------------------------------------
function updateConfigSummary() {
  const kw = (document.getElementById("full-search-query")?.value || "").trim();
  const kwEl = document.getElementById("sum-cfg-keyword");
  if (kwEl) kwEl.innerText = kw || "-";

  // Platforms
  const tokped = document.getElementById("chk-tokopedia")?.checked;
  const shopee = document.getElementById("chk-shopee")?.checked;
  const plats = [];
  if (tokped) plats.push("Tokopedia");
  if (shopee) plats.push("Shopee");
  const platEl = document.getElementById("sum-cfg-platform");
  if (platEl) platEl.innerText = plats.length > 0 ? plats.join(" + ") : "Belum Dipilih";

  // Chips
  const mustEl = document.getElementById("sum-cfg-must");
  if (mustEl) {
    mustEl.innerText = mustChips.length > 0 ? mustChips.join(", ") : "Tidak ada";
    mustEl.className = mustChips.length > 0 ? "font-semibold text-emerald-700 truncate max-w-[150px]" : "font-medium text-slate-400";
  }

  const excludeEl = document.getElementById("sum-cfg-exclude");
  if (excludeEl) {
    excludeEl.innerText = excludeChips.length > 0 ? excludeChips.join(", ") : "Tidak ada";
    excludeEl.className = excludeChips.length > 0 ? "font-semibold text-rose-700 truncate max-w-[150px]" : "font-medium text-slate-400";
  }

  // Price range
  const minP = document.getElementById("filter-min-price")?.value;
  const maxP = document.getElementById("filter-max-price")?.value;
  const priceEl = document.getElementById("sum-cfg-price");
  if (priceEl) {
    if (minP && maxP) priceEl.innerText = `Rp ${formatNumber(minP)} - Rp ${formatNumber(maxP)}`;
    else if (minP) priceEl.innerText = `≥ Rp ${formatNumber(minP)}`;
    else if (maxP) priceEl.innerText = `≤ Rp ${formatNumber(maxP)}`;
    else priceEl.innerText = "Semua Harga";
  }

  // Unit & Loc
  const unit = document.getElementById("filter-target-unit")?.value || "ALL";
  const city = document.getElementById("filter-store-city")?.value || "ALL";
  const unitLocEl = document.getElementById("sum-cfg-unit-loc");
  if (unitLocEl) {
    const uText = unit === "ALL" ? "Semua Satuan" : unit;
    const cText = city === "ALL" ? "Semua Kota" : city;
    unitLocEl.innerText = `${uText} / ${cText}`;
  }

  // Sort & Limit
  const sort = document.getElementById("filter-sort-by")?.value;
  const limit = document.getElementById("full-search-limit")?.value || "30";
  const sortLabels = {
    relevance: "Relevansi",
    best_seller: "Terlaris",
    price_low: "Termurah",
    price_high: "Tertinggi",
    rating: "Rating"
  };
  const sortLimitEl = document.getElementById("sum-cfg-sort-limit");
  if (sortLimitEl) sortLimitEl.innerText = `${sortLabels[sort] || "Relevansi"} (${limit} Data)`;

  // Own Product SKU
  const ownSelect = document.getElementById("compare-own-product");
  const skuEl = document.getElementById("sum-cfg-sku");
  if (skuEl && ownSelect) {
    if (ownSelect.value) {
      const selectedText = ownSelect.options[ownSelect.selectedIndex]?.text || "Ya";
      skuEl.innerText = selectedText.split(" ")[0] || "Ya";
      skuEl.className = "font-semibold text-blue-700 truncate max-w-[150px]";
    } else {
      skuEl.innerText = "Tidak";
      skuEl.className = "font-medium text-slate-400";
    }
  }

  // Auto-fill research session name if empty
  const resNameInput = document.getElementById("research-session-name");
  if (resNameInput && !resNameInput.dataset.manualEdited) {
    const today = new Date().toLocaleDateString('id-ID', { day: 'numeric', month: 'short' });
    resNameInput.placeholder = kw ? `Riset: ${kw} (${today})` : `Riset Pasar (${today})`;
  }
}

function resetAllFilters() {
  document.getElementById("comparator-form")?.reset();
  mustChips = [];
  excludeChips = [];
  renderChips();
  updateConfigSummary();
}

// -----------------------------------------------------------------------------
// EXECUTE FULL SEARCH / RISSET PASAR
// -----------------------------------------------------------------------------
async function handleFullSearch(e) {
  if (e) e.preventDefault();
  const kwInput = document.getElementById("full-search-query");
  if (!kwInput) return;
  const kw = kwInput.value.trim();
  if (!kw) {
    alert("Silakan masukkan kata kunci atau nama produk terlebih dahulu.");
    kwInput.focus();
    return;
  }

  const platforms = [];
  if (document.getElementById("chk-tokopedia")?.checked) platforms.push("tokopedia");
  if (document.getElementById("chk-shopee")?.checked) platforms.push("shopee");

  if (platforms.length === 0) {
    alert("Pilih minimal satu platform (Tokopedia atau Shopee).");
    return;
  }

  const limit = parseInt(document.getElementById("full-search-limit")?.value || "30");
  const sortBy = document.getElementById("filter-sort-by")?.value || "relevance";
  const minPrice = document.getElementById("filter-min-price")?.value ? parseFloat(document.getElementById("filter-min-price").value) : null;
  const maxPrice = document.getElementById("filter-max-price")?.value ? parseFloat(document.getElementById("filter-max-price").value) : null;
  const targetUnit = document.getElementById("filter-target-unit")?.value || "ALL";
  const storeCity = document.getElementById("filter-store-city")?.value;
  const storeCities = storeCity && storeCity !== "ALL" ? [storeCity] : [];
  const hideSachet = document.getElementById("chk-hide-sachet")?.checked || false;
  const onlyDiscount = document.getElementById("chk-only-discount")?.checked || false;
  const onlyInStock = document.getElementById("chk-only-instock")?.checked || false;
  const ownProdId = document.getElementById("compare-own-product")?.value || null;
  const resName = document.getElementById("research-session-name")?.value.trim() || null;

  const btn = document.getElementById("full-search-btn");
  const box = document.getElementById("full-search-results-box");
  const skeleton = document.getElementById("full-search-skeleton");
  const content = document.getElementById("full-search-content");

  btn.disabled = true;
  btn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin mr-1.5 text-amber-400"></i> Menarik ${limit} Data dari ${platforms.join(' & ')}...`;

  box.classList.remove("hidden");
  skeleton.classList.remove("hidden");
  content.classList.add("hidden");
  document.getElementById("skeleton-progress-text").innerText = `Menghubungi ${platforms.join(' & ')}, menyaring kata kunci & membuang duplikat...`;

  // Scroll to results box smoothly
  box.scrollIntoView({ behavior: 'smooth', block: 'start' });

  const payload = {
    keyword: kw,
    limit: limit,
    marketplaces: platforms,
    must_include: mustChips,
    exclude_words: excludeChips,
    min_price: minPrice,
    max_price: maxPrice,
    target_unit: targetUnit !== "ALL" ? targetUnit : null,
    sort_by: sortBy,
    store_cities: storeCities,
    hide_sachet: hideSachet,
    only_discount: onlyDiscount,
    only_in_stock: onlyInStock,
    compare_own_product_id: ownProdId,
    research_name: resName
  };

  try {
    const res = await fetch("/api/v1/scrape/bulk", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const json = await res.json();
    const items = json.data || [];
    const meta = json.meta || {};
    lastSearchResults = items;
    window.lastSearchResults = items;

    // Auto-save to Persistent Research Runs if active
    const autoSave = document.getElementById("chk-auto-save-research")?.checked ?? true;
    if (autoSave && items.length > 0) {
      saveResearchRunSilently(kw, resName, platforms, items);
    }

    skeleton.classList.add("hidden");
    content.classList.remove("hidden");
    btn.disabled = false;
    btn.innerHTML = `<i class="fa-solid fa-bolt text-amber-400 mr-1.5"></i> Mulai Riset Komparasi Pasar`;

    // 1. Stat Cards
    document.getElementById("sum-count").innerText = items.length;
    document.getElementById("sum-filtered-out").innerText = meta.filtered_out_count > 0 ? `${meta.filtered_out_count} produk dibuang filter` : "0 dibuang filter";
    document.getElementById("sum-min").innerText = formatIDR(meta.min_price);
    document.getElementById("sum-median").innerText = formatIDR(meta.median_price || meta.avg_price);
    document.getElementById("sum-avg").innerText = `Rata-rata: ${formatIDR(meta.avg_price)}`;
    document.getElementById("sum-max").innerText = formatIDR(meta.max_price);

    // Lowest store name
    if (items.length > 0) {
      const minItem = items[0];
      document.getElementById("sum-min-store").innerText = `${minItem.store_name} (${minItem.store_city || '-'})`;
    }

    // 2. Own Product Comparison Banner
    const ownBanner = document.getElementById("own-product-insight-banner");
    if (meta.own_product_comparison && ownBanner) {
      const cmp = meta.own_product_comparison;
      ownBanner.classList.remove("hidden");
      document.getElementById("insight-own-name").innerText = `[${cmp.sku}] ${cmp.name}`;
      document.getElementById("insight-our-price").innerText = `${formatIDR(cmp.our_unit_price)} / ${cmp.unit_category}`;
      document.getElementById("insight-market-median").innerText = `${formatIDR(cmp.market_median)} / ${cmp.unit_category}`;
      
      const deltaEl = document.getElementById("insight-delta");
      const deltaSign = cmp.delta_vs_median_pct >= 0 ? "+" : "";
      deltaEl.innerText = `${deltaSign}${cmp.delta_vs_median_pct}% vs Median`;
      deltaEl.className = cmp.delta_vs_median_pct > 10 ? "text-base font-bold text-amber-300 mt-0.5" : (cmp.delta_vs_median_pct < -10 ? "text-base font-bold text-emerald-400 mt-0.5" : "text-base font-bold text-blue-200 mt-0.5");

      document.getElementById("insight-undercut").innerText = `${cmp.undercut_count} Toko Lebih Murah`;

      const badgeEl = document.getElementById("insight-position-badge");
      if (cmp.percentile <= 25) {
        badgeEl.innerText = `Persentil ${cmp.percentile}% (Harga Kompetitif/Murah)`;
        badgeEl.className = "px-3 py-1 rounded-full text-xs font-bold bg-emerald-700 border border-emerald-500 text-white";
      } else if (cmp.percentile <= 65) {
        badgeEl.innerText = `Persentil ${cmp.percentile}% (Segmen Menengah Pasar)`;
        badgeEl.className = "px-3 py-1 rounded-full text-xs font-bold bg-blue-700 border border-blue-500 text-white";
      } else {
        badgeEl.innerText = `Persentil ${cmp.percentile}% (Segmen Premium)`;
        badgeEl.className = "px-3 py-1 rounded-full text-xs font-bold bg-amber-700 border border-amber-500 text-white";
      }
    } else if (ownBanner) {
      ownBanner.classList.add("hidden");
    }

    // 3. Populate Post-filter City Dropdown
    populateCityDropdown(items);

    // 4. Render Visual Chart
    renderSearchDistributionChart(items);

    // 5. Render Table
    document.getElementById("full-result-title").innerText = `Tabel Komparasi: "${kw}"`;
    document.getElementById("full-result-count").innerText = `${items.length} Listing Terkumpul (Target: ${limit} data)`;
    applyPostFilters();

    const noticeBanner = document.getElementById("marketplace-notice-banner");
    if (meta.shopee_notice && platforms.includes("shopee") && !items.some(x => x.marketplace === 'shopee')) {
      if (noticeBanner) {
        noticeBanner.classList.remove("hidden");
        const titleEl = document.getElementById("notice-banner-title");
        const msgEl = document.getElementById("notice-banner-msg");
        if (titleEl) titleEl.innerText = "Pemberitahuan Akses Shopee";
        if (msgEl) msgEl.innerText = `${meta.shopee_notice} Sistem otomatis mengambil data alternatif agar tabel riset Anda tetap terisi.`;
      }
    } else if (noticeBanner) {
      noticeBanner.classList.add("hidden");
    }

  } catch (err) {
    skeleton.classList.add("hidden");
    btn.disabled = false;
    btn.innerHTML = `<i class="fa-solid fa-bolt text-amber-400 mr-1.5"></i> Mulai Riset Komparasi Pasar`;
    alert("Gagal melakukan pencarian pasar: " + err.message);
  }
}

// -----------------------------------------------------------------------------
// POST-SCRAPING IN-TABLE FILTERS (PRD 11.5)
// -----------------------------------------------------------------------------
function populateCityDropdown(items) {
  const citySelect = document.getElementById("post-filter-city");
  if (!citySelect) return;
  const cities = Array.from(new Set(items.map(x => x.store_city).filter(Boolean))).sort();
  citySelect.innerHTML = `<option value="ALL">Semua Kota (${cities.length})</option>` +
    cities.map(c => `<option value="${c}">${c}</option>`).join("");
}

function applyPostFilters() {
  const searchText = (document.getElementById("post-filter-search")?.value || "").toLowerCase().trim();
  const cityFilter = document.getElementById("post-filter-city")?.value || "ALL";
  const hideSachet = document.getElementById("post-toggle-sachet")?.checked || false;
  const tbody = document.getElementById("full-search-tbody");
  if (!tbody) return;

  const filtered = lastSearchResults.filter(it => {
    if (searchText) {
      const matchName = (it.name || "").toLowerCase().includes(searchText);
      const matchStore = (it.store_name || "").toLowerCase().includes(searchText);
      if (!matchName && !matchStore) return false;
    }
    if (cityFilter !== "ALL" && it.store_city !== cityFilter) {
      return false;
    }
    if (hideSachet && it.is_sachet) {
      return false;
    }
    return true;
  });

  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" class="px-5 py-8 text-center text-slate-400 font-medium">Tidak ada produk yang cocok dengan filter aktif.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map((it, idx) => `
    <tr class="hover:bg-slate-50 transition">
      <td class="px-3.5 py-3 text-center text-slate-400 font-mono text-[11px]">${idx + 1}</td>
      <td class="px-3.5 py-3">
        <span class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${it.marketplace === 'tokopedia' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/60' : 'bg-orange-50 text-orange-700 border border-orange-200/60'}">
          ${it.marketplace}
        </span>
      </td>
      <td class="px-4 py-3 font-medium text-slate-900 max-w-[280px]">
        <div class="truncate font-semibold cursor-pointer hover:text-emerald-600" onclick="openProductDetail('${encodeURIComponent(it.product_url)}', '${it.marketplace}', ${idx})" title="${it.name}">
          ${it.name}
        </div>
        ${it.is_sachet ? '<span class="inline-flex items-center px-1.5 py-0.2 rounded text-[9px] font-medium bg-amber-50 text-amber-700 border border-amber-200 mr-1">Sachet</span>' : ''}
        ${it.is_bundle ? '<span class="inline-flex items-center px-1.5 py-0.2 rounded text-[9px] font-medium bg-blue-50 text-blue-700 border border-blue-200 mr-1">Multi-pack</span>' : ''}
        ${it.size_label ? `<span class="text-[10px] text-slate-400 font-mono">(${it.size_label})</span>` : ''}
      </td>
      <td class="px-4 py-3 font-bold text-slate-900">${formatIDR(it.price_current)}</td>
      <td class="px-4 py-3 text-emerald-700 font-semibold">${formatIDR(it.unit_price)}/${it.unit_category || 'PCS'}</td>
      <td class="px-3.5 py-3 text-slate-600 font-mono">${it.sold_text || '0'}</td>
      <td class="px-3.5 py-3 text-amber-500 font-medium">${it.rating > 0 ? it.rating + ' ★' : '-'}</td>
      <td class="px-4 py-3 text-slate-500 text-[11px]">
        <div class="font-medium text-slate-700 truncate max-w-[140px]">${it.store_name}</div>
        <div class="text-[10px] text-slate-400">${it.store_city || '-'}</div>
      </td>
      <td class="px-3.5 py-3 text-right space-x-1.5 whitespace-nowrap">
        <button onclick="openProductDetail('${encodeURIComponent(it.product_url)}', '${it.marketplace}', ${idx})" 
                class="px-2.5 py-1 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200/80 text-[11px] font-semibold transition inline-flex items-center shadow-2xs">
          <i class="fa-solid fa-layer-group mr-1 text-[10px]"></i> Detail
        </button>
        <button onclick="addResultToWatchItems('${encodeURIComponent(it.product_url)}', '${it.marketplace}', '${encodeURIComponent(it.name)}')" 
                title="Tambahkan ke Produk Pantauan Harian"
                class="px-2 py-1 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-medium transition inline-flex items-center">
          <i class="fa-solid fa-plus text-[10px]"></i>
        </button>
      </td>
    </tr>
  `).join("");
}

function sortTableBy(col) {
  if (currentSortColumn === col) {
    currentSortAsc = !currentSortAsc;
  } else {
    currentSortColumn = col;
    currentSortAsc = true;
  }

  lastSearchResults.sort((a, b) => {
    let valA = 0, valB = 0;
    if (col === 'price') {
      valA = a.price_current || 0;
      valB = b.price_current || 0;
    } else if (col === 'unit_price') {
      valA = a.unit_price || a.price_current || 0;
      valB = b.unit_price || b.price_current || 0;
    } else if (col === 'sold') {
      valA = a.units_sold || 0;
      valB = b.units_sold || 0;
    }
    return currentSortAsc ? valA - valB : valB - valA;
  });

  applyPostFilters();
}

// -----------------------------------------------------------------------------
// ADD SEARCH RESULT TO WATCH ITEMS
// -----------------------------------------------------------------------------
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
      alert("Produk berhasil ditambahkan ke Produk Pantauan Rutin!");
      if (typeof updateSidebarBadges === "function") {
        updateSidebarBadges();
      }
    } else {
      const errMsg = json.errors ? json.errors.join(", ") : (json.detail ? json.detail.message : "Item sudah ada di pantauan");
      alert("Gagal menambahkan: " + errMsg);
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

// -----------------------------------------------------------------------------
// INTERACTIVE VISUAL CHART
// -----------------------------------------------------------------------------
function renderSearchDistributionChart(items) {
  const ctx = document.getElementById('searchDistributionChart')?.getContext('2d');
  if (!ctx) return;

  if (searchDistChartInstance) {
    searchDistChartInstance.destroy();
  }

  const top15 = items.slice(0, 15);
  const labels = top15.map((it, idx) => `#${idx + 1} ` + (it.store_name ? it.store_name.slice(0, 12) : 'Toko'));
  const dataPrices = top15.map(it => it.price_current || 0);
  const dataUnitPrices = top15.map(it => Math.round(it.unit_price || it.price_current || 0));
  const bgColors = top15.map(it => it.marketplace === 'tokopedia' ? 'rgba(16, 185, 129, 0.85)' : 'rgba(245, 158, 11, 0.85)');

  searchDistChartInstance = new Chart(ctx, {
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
        legend: {
          display: true,
          position: 'top',
          labels: { boxWidth: 12, font: { size: 10 } }
        },
        tooltip: {
          callbacks: {
            title: function(items) {
              const idx = items[0].dataIndex;
              return top15[idx]?.name || '';
            },
            label: function (ctx) {
              return ` ${ctx.dataset.label}: ${formatIDR(ctx.parsed.y)}`;
            }
          }
        }
      },
      scales: {
        y: {
          beginAtZero: false,
          ticks: {
            font: { size: 9 },
            callback: function (val) {
              return 'Rp ' + (val / 1000).toLocaleString('id-ID') + 'k';
            }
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

// -----------------------------------------------------------------------------
// SAVE SEARCH AS RESEARCH RUN (AUTO & MANUAL)
// -----------------------------------------------------------------------------
async function saveResearchRunSilently(kw, resName, platforms, items) {
  const defName = resName || `Riset: ${kw} (${new Date().toLocaleDateString('id-ID', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })})`;
  try {
    const res = await fetch("/api/v1/research-runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: defName,
        keyword: kw,
        platforms: platforms || ["tokopedia"],
        items: items
      })
    });
    const json = await res.json();
    if (json.status === "success") {
      const banner = document.getElementById("saved-research-banner");
      if (banner) {
        document.getElementById("saved-run-name").innerText = defName;
        document.getElementById("saved-run-count").innerText = items.length;
        banner.classList.remove("hidden");
      }
      const saveBtn = document.getElementById("btn-save-research");
      if (saveBtn) {
        saveBtn.innerHTML = `<i class="fa-solid fa-circle-check text-emerald-600 mr-1.5"></i> Riset Tersimpan (${items.length})`;
        saveBtn.className = "px-3 py-1.5 rounded-lg border border-emerald-200 bg-emerald-50 text-xs font-bold text-emerald-800 transition shadow-xs flex items-center";
      }
    }
  } catch (e) {
    console.warn("Auto-save research notice:", e);
  }
}

async function saveCurrentSearchAsResearch() {
  if (!lastSearchResults || lastSearchResults.length === 0) {
    alert("Belum ada data pencarian untuk disimpan sebagai riset pasar.");
    return;
  }
  const kw = document.getElementById("full-search-query")?.value.trim() || "Komoditas";
  const sessionInput = document.getElementById("research-session-name")?.value.trim();
  const defName = sessionInput || `Riset: ${kw} (${new Date().toLocaleDateString('id-ID', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })})`;
  
  // Jika nama sesi belum diisi di atas, konfirmasi dengan prompt
  let name = sessionInput || defName;
  if (!sessionInput) {
    const inputName = prompt("Beri nama untuk riset pasar ini:", defName);
    if (!inputName) return;
    name = inputName.trim();
  }

  const btn = document.getElementById("btn-save-research");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin text-amber-500 mr-1.5"></i> Menyimpan...`;
  }

  const platforms = [];
  if (document.getElementById("chk-tokopedia")?.checked) platforms.push("tokopedia");
  if (document.getElementById("chk-shopee")?.checked) platforms.push("shopee");
  if (platforms.length === 0) platforms.push("tokopedia");

  try {
    const res = await fetch("/api/v1/research-runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: name,
        keyword: kw,
        platforms: platforms,
        items: lastSearchResults
      })
    });
    const json = await res.json();
    if (json.status === "success") {
      const banner = document.getElementById("saved-research-banner");
      if (banner) {
        document.getElementById("saved-run-name").innerText = name;
        document.getElementById("saved-run-count").innerText = lastSearchResults.length;
        banner.classList.remove("hidden");
        banner.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
      if (btn) {
        btn.innerHTML = `<i class="fa-solid fa-circle-check text-emerald-600 mr-1.5"></i> Riset Tersimpan (${lastSearchResults.length})`;
        btn.className = "px-3 py-1.5 rounded-lg border border-emerald-200 bg-emerald-50 text-xs font-bold text-emerald-800 transition shadow-xs flex items-center";
      }
      alert(`✅ Riset pasar '${name}' berhasil disimpan (${lastSearchResults.length} listing)!\n\nData tersimpan permanen dan dapat dibuka kapan saja di menu 'Riset Pasar Tersimpan'.`);
    } else {
      alert("Gagal menyimpan riset: " + (json.errors ? json.errors.join(", ") : "Error"));
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-folder-plus text-amber-500 mr-1.5"></i> Simpan ke Riset Pasar`;
      }
    }
  } catch (err) {
    alert("Error server: " + err.message);
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<i class="fa-solid fa-folder-plus text-amber-500 mr-1.5"></i> Simpan ke Riset Pasar`;
    }
  }
}

// -----------------------------------------------------------------------------
// EXPORT CSV
// -----------------------------------------------------------------------------
function downloadCurrentTableCSV() {
  if (!lastSearchResults || lastSearchResults.length === 0) {
    alert("Tidak ada data hasil pencarian untuk diunduh.");
    return;
  }

  const kw = document.getElementById("full-search-query")?.value.trim() || "Pencarian";
  const slugKw = kw.toLowerCase().replace(/[^a-z0-9]/g, "_");

  let csvContent = "\uFEFF"; // UTF-8 BOM
  csvContent += `Konfigurasi Riset Pasar: "${kw}"\n`;
  csvContent += `Tanggal Ekspor: ${new Date().toLocaleString('id-ID')}\n`;
  csvContent += `Total Listing: ${lastSearchResults.length}\n\n`;

  const headers = [
    "No", "Platform", "ID Produk", "Nama Produk", "Varian / Ukuran", "Tipe",
    "Harga Bersih (Rp)", "Harga per Satuan (Rp)", "Satuan", "Terjual", "Rating", "Nama Toko", "Kota", "URL"
  ];
  csvContent += headers.join(",") + "\n";

  lastSearchResults.forEach((it, idx) => {
    const isSpecial = it.is_sachet ? "Sachet" : (it.is_bundle ? "Bundle" : "Reguler");
    const row = [
      idx + 1,
      it.marketplace || "",
      it.id || "",
      `"${(it.name || '').replace(/"/g, '""')}"`,
      `"${it.size_label || ''}"`,
      isSpecial,
      it.price_current || 0,
      Math.round(it.unit_price || 0),
      it.unit_category || "PCS",
      `"${it.sold_text || ''}"`,
      it.rating || 0,
      `"${(it.store_name || '').replace(/"/g, '""')}"`,
      `"${(it.store_city || '').replace(/"/g, '""')}"`,
      `"${it.product_url || ''}"`
    ];
    csvContent += row.join(",") + "\n";
  });

  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `komparasi_${slugKw}_${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// -----------------------------------------------------------------------------
// HELPER UTILITIES
// -----------------------------------------------------------------------------
function formatIDR(val) {
  if (val === null || val === undefined || isNaN(val)) return "-";
  return "Rp " + Math.round(val).toLocaleString("id-ID");
}

function formatNumber(val) {
  if (!val) return "0";
  return parseInt(val).toLocaleString("id-ID");
}

function escapeHtml(text) {
  if (!text) return "";
  return text.replace(/'/g, "\\'").replace(/"/g, "&quot;");
}
