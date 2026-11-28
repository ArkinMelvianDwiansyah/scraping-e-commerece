/**
 * APS Platform - Own Products (SKU Sales) & Mapping Management Logic
 */

let currentMappingOwnId = null;
let mappingDirty = false;

async function loadOwnProducts() {
  const tbody = document.getElementById("own-products-tbody");
  if (!tbody) return;
  try {
    const res = await fetch("/api/v1/own-products");
    const json = await res.json();
    const items = json.data || [];

    const badge = document.getElementById("badge-own-count");
    if (badge) badge.innerText = items.length;

    if (items.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-8 text-center text-slate-400">Belum ada produk internal terdaftar. Klik 'Tambah SKU' atau 'Upload CSV SKU' di atas.</td></tr>`;
      return;
    }

    tbody.innerHTML = items.map(p => `
      <tr class="hover:bg-slate-50/80 transition">
        <td class="px-5 py-3.5 font-medium text-slate-900">
          <div class="font-bold text-slate-900 flex items-center space-x-2">
            <span class="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-mono border border-slate-200">${p.sku}</span>
            <span>${p.name}</span>
          </div>
          <div class="text-[10px] text-slate-400 mt-0.5">${p.brand}</div>
        </td>
        <td class="px-4 py-3.5 text-slate-600">${p.category}</td>
        <td class="px-4 py-3.5 font-mono text-slate-700 font-semibold">${p.unit_quantity} ${p.unit_category}</td>
        <td class="px-4 py-3.5 font-bold text-slate-900">${formatIDR(p.target_price)}</td>
        <td class="px-4 py-3.5 text-slate-500">${p.cost_price ? formatIDR(p.cost_price) : '<span class="text-slate-300">-</span>'}</td>
        <td class="px-4 py-3.5 text-emerald-600 font-semibold">${formatIDR(p.target_price_per_unit)}/${p.unit_category}</td>
        <td class="px-4 py-3.5 text-center">
          <span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold ${p.mapping_count > 0 ? 'bg-blue-50 text-blue-700 border border-blue-200' : 'bg-slate-100 text-slate-500'}">
            ${p.mapping_count} Kompetitor
          </span>
        </td>
        <td class="px-5 py-3.5 text-right space-x-1.5 whitespace-nowrap">
          <button onclick="openMappingModal('${p.id}', '${p.sku}', '${encodeURIComponent(p.name)}')" 
                  class="px-2.5 py-1 rounded-lg bg-blue-50 hover:bg-blue-100 text-blue-800 border border-blue-200/80 text-[11px] font-semibold transition inline-flex items-center shadow-xs">
            <i class="fa-solid fa-link mr-1 text-[10px]"></i> Petakan
          </button>
          <button onclick="deleteOwnProduct('${p.id}')" class="px-2 py-1 rounded-lg text-rose-600 hover:bg-rose-50 text-xs transition" title="Hapus">
            <i class="fa-solid fa-trash"></i>
          </button>
        </td>
      </tr>
    `).join("");
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="8" class="px-5 py-8 text-center text-rose-500">Gagal memuat: ${e.message}</td></tr>`;
  }
}

function openAddOwnProductModal() {
  document.getElementById("add-own-modal").classList.remove("hidden");
}

function closeAddOwnProductModal() {
  document.getElementById("add-own-modal").classList.add("hidden");
}

async function submitAddOwnProduct(e) {
  if (e) e.preventDefault();
  const btn = document.getElementById("btn-save-own");
  btn.disabled = true;
  btn.innerText = "Menyimpan...";

  const payload = {
    sku: document.getElementById("own-sku").value.trim().toUpperCase(),
    name: document.getElementById("own-name").value.trim(),
    category: document.getElementById("own-category").value.trim(),
    unit_category: document.getElementById("own-unit-cat").value,
    unit_quantity: parseFloat(document.getElementById("own-unit-qty").value),
    target_price: parseFloat(document.getElementById("own-target-price").value),
    cost_price: document.getElementById("own-cost-price").value ? parseFloat(document.getElementById("own-cost-price").value) : null
  };

  try {
    const res = await fetch("/api/v1/own-products", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const json = await res.json();
    if (json.status === "success") {
      closeAddOwnProductModal();
      const formEl = document.querySelector("#add-own-modal form");
      if (formEl) formEl.reset();
      if (typeof invalidateApsUiCache === "function") invalidateApsUiCache();
      await loadOwnProducts();
      if (typeof showApsToast === "function") showApsToast("Produk SKU internal berhasil ditambahkan!");
    } else {
      const errMsg = json.errors ? json.errors.join(", ") : (json.detail ? json.detail.message : "Error");
      if (typeof showApsToast === "function") showApsToast("Gagal: " + errMsg, "error");
      else alert("Gagal: " + errMsg);
    }
  } catch (err) {
    if (typeof showApsToast === "function") showApsToast("Error server: " + err.message, "error");
    else alert("Error server: " + err.message);
  } finally {
    btn.disabled = false;
    btn.innerText = "Simpan Produk";
  }
}

async function deleteOwnProduct(id) {
  if (!confirm("Yakin ingin menghapus SKU internal ini beserta padanan kompetitornya?")) return;
  try {
    const res = await fetch(`/api/v1/own-products/${id}`, { method: "DELETE" });
    if (res.ok) {
      if (typeof invalidateApsUiCache === "function") invalidateApsUiCache();
      await loadOwnProducts();
      if (typeof showApsToast === "function") showApsToast("SKU berhasil dihapus.");
    }
  } catch (e) {
    if (typeof showApsToast === "function") showApsToast("Gagal menghapus: " + e.message, "error");
    else alert("Gagal menghapus: " + e.message);
  }
}

// Modal Mappings
async function openMappingModal(id, sku, encodedName) {
  currentMappingOwnId = id;
  mappingDirty = false;
  const modal = document.getElementById("mapping-modal");
  document.getElementById("mapping-own-id").value = id;
  document.getElementById("mapping-target-sku").innerText = `Untuk SKU: [${sku}] ${decodeURIComponent(encodedName)}`;
  modal.classList.remove("hidden");
  loadExistingMappings(id);
}

function closeMappingModal() {
  document.getElementById("mapping-modal").classList.add("hidden");
  if (mappingDirty) {
    mappingDirty = false;
    loadOwnProducts();
  }
}

async function loadExistingMappings(ownId) {
  const container = document.getElementById("mapping-existing-list");
  container.innerHTML = `<p class="text-slate-400 italic">Memuat padanan...</p>`;
  try {
    const res = await fetch(`/api/v1/product-mappings?own_product_id=${ownId}`);
    const json = await res.json();
    const list = json.data || [];
    if (list.length === 0) {
      container.innerHTML = `<p class="text-slate-400 italic">Belum ada kompetitor yang dipetakan untuk SKU ini.</p>`;
      return;
    }
    container.innerHTML = list.map(m => `
      <div class="p-2 rounded-lg bg-white border border-slate-200 flex items-center justify-between">
        <div class="truncate max-w-[280px]">
          <p class="font-bold text-slate-800 truncate">${m.competitor_product_name}</p>
          <p class="text-[10px] text-slate-400 truncate">${m.competitor_store_name || '-'} &bull; <a href="${m.marketplace_url}" target="_blank" class="text-blue-500 hover:underline">Link Listing</a></p>
        </div>
        <button onclick="deleteMapping('${m.id}')" class="text-rose-500 hover:text-rose-700 text-xs px-2 py-1" title="Hapus Padanan">
          <i class="fa-solid fa-xmark"></i>
        </button>
      </div>
    `).join("");
  } catch (e) {
    container.innerHTML = `<p class="text-rose-500">Gagal memuat padanan: ${e.message}</p>`;
  }
}

async function submitProductMapping(e) {
  if (e) e.preventDefault();
  const btn = document.getElementById("btn-save-mapping");
  btn.disabled = true;
  btn.innerText = "Menyimpan...";

  const payload = {
    own_product_id: currentMappingOwnId,
    marketplace_slug: "tokopedia",
    marketplace_url: document.getElementById("mapping-comp-url").value.trim(),
    competitor_product_name: document.getElementById("mapping-comp-name").value.trim(),
    competitor_store_name: document.getElementById("mapping-comp-store").value.trim()
  };

  try {
    const res = await fetch("/api/v1/product-mappings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const json = await res.json();
    if (json.status === "success") {
      mappingDirty = true;
      document.getElementById("mapping-comp-url").value = "";
      document.getElementById("mapping-comp-name").value = "";
      document.getElementById("mapping-comp-store").value = "";
      loadExistingMappings(currentMappingOwnId);
      if (typeof showApsToast === "function") showApsToast("Padanan kompetitor berhasil ditambahkan!");
    } else {
      if (typeof showApsToast === "function") showApsToast("Gagal: " + (json.errors ? json.errors.join(", ") : "Error"), "error");
    }
  } catch (err) {
    if (typeof showApsToast === "function") showApsToast("Error: " + err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerText = "Tambahkan Padanan";
  }
}

async function deleteMapping(id) {
  if (!confirm("Hapus padanan kompetitor ini?")) return;
  try {
    await fetch(`/api/v1/product-mappings/${id}`, { method: "DELETE" });
    mappingDirty = true;
    loadExistingMappings(currentMappingOwnId);
    if (typeof showApsToast === "function") showApsToast("Padanan dihapus.");
  } catch (e) {
    if (typeof showApsToast === "function") showApsToast("Gagal menghapus: " + e.message, "error");
  }
}

// Upload CSV SKU
async function handleCSVFileSelected(e) {
  const file = e.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/v1/own-products/upload-csv", {
      method: "POST",
      body: formData
    });
    const json = await res.json();
    if (json.status === "success") {
      if (typeof invalidateApsUiCache === "function") invalidateApsUiCache();
      await loadOwnProducts();
      if (typeof showApsToast === "function") showApsToast(json.data.message || "Upload CSV berhasil diproses!");
    } else {
      if (typeof showApsToast === "function") showApsToast("Gagal upload CSV: " + (json.errors ? json.errors.join(", ") : "Error format"), "error");
    }
  } catch (err) {
    alert("Error upload: " + err.message);
  } finally {
    e.target.value = "";
  }
}

function downloadCSVTemplate() {
  const content = "\ufeffsku,name,brand,category,unit_category,unit_quantity,cost_price,target_price\n" +
                  "SKU-KOPI-100G,Biji Kopi Arabika 100g,Jalanin Web,Kopi,KG,0.1,35000,49000\n" +
                  "SKU-BIMOLI-2L,Minyak Goreng 2 Liter Pouch,Jalanin Web,Minyak,LITER,2.0,32000,36500\n" +
                  "SKU-BERAS-5KG,Beras Setra Ramos 5kg,Jalanin Web,Beras,KG,5.0,60000,69000\n";
  const blob = new Blob([content], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "template_sku_jalanin_web.csv";
  a.click();
  URL.revokeObjectURL(url);
}

window.addEventListener("DOMContentLoaded", () => {
  loadOwnProducts();
});
