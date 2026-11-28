/**
 * APS Platform - Pricing Alerts & Undercut Monitor Logic (Tahap 2)
 */

let allAlerts = [];
let currentFilter = "all";

async function loadAlerts() {
  const container = document.getElementById("alerts-container");
  if (!container) return;

  try {
    const res = await fetch("/api/v1/alerts");
    const json = await res.json();
    allAlerts = json.data || [];

    // Summary stats
    const critCount = allAlerts.filter(a => a.severity === "CRITICAL" && !a.is_acknowledged).length;
    const warnCount = allAlerts.filter(a => a.severity === "WARNING" && !a.is_acknowledged).length;
    const ackCount = allAlerts.filter(a => a.is_acknowledged).length;

    const critEl = document.getElementById("stat-critical-count");
    if (critEl) critEl.innerText = critCount;

    const warnEl = document.getElementById("stat-warning-count");
    if (warnEl) warnEl.innerText = warnCount;

    const ackEl = document.getElementById("stat-ack-count");
    if (ackEl) ackEl.innerText = ackCount;

    // Update header indicator
    const headerDot = document.getElementById("header-alert-indicator");
    if (headerDot) {
      if (critCount + warnCount > 0) {
        headerDot.classList.remove("hidden");
      } else {
        headerDot.classList.add("hidden");
      }
    }

    renderAlertList();
  } catch (e) {
    container.innerHTML = `
      <div class="p-6 bg-white rounded-2xl border border-slate-200 text-center text-rose-500 text-xs">
        Gagal memuat alert: ${e.message}
      </div>
    `;
  }
}

function setAlertTab(tab) {
  currentFilter = tab;
  ["all", "unread", "critical"].forEach(t => {
    const btn = document.getElementById(`tab-${t}`);
    if (btn) {
      if (t === tab) {
        btn.className = "px-3 py-1.5 rounded-lg bg-white text-slate-900 shadow-sm transition";
      } else {
        btn.className = "px-3 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 transition";
      }
    }
  });
  renderAlertList();
}

function renderAlertList() {
  const container = document.getElementById("alerts-container");
  if (!container) return;

  let filtered = allAlerts;
  if (currentFilter === "unread") {
    filtered = allAlerts.filter(a => !a.is_acknowledged);
  } else if (currentFilter === "critical") {
    filtered = allAlerts.filter(a => a.severity === "CRITICAL");
  }

  if (filtered.length === 0) {
    container.innerHTML = `
      <div class="p-10 bg-white rounded-2xl border border-slate-200/80 text-center space-y-2">
        <div class="w-12 h-12 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto text-lg">
          <i class="fa-solid fa-check"></i>
        </div>
        <h4 class="text-sm font-bold text-slate-800">Semua Terkendali</h4>
        <p class="text-xs text-slate-500 max-w-sm mx-auto">
          Tidak ada peringatan harga atau pelanggaran margin yang terdeteksi untuk kategori ini.
        </p>
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map(a => {
    const isCrit = a.severity === "CRITICAL";
    const badgeColor = isCrit ? "bg-rose-50 text-rose-700 border-rose-200" : "bg-amber-50 text-amber-700 border-amber-200";
    const borderLeft = isCrit ? "border-l-4 border-l-rose-500" : "border-l-4 border-l-amber-500";
    const icon = isCrit ? "fa-solid fa-triangle-exclamation text-rose-600" : "fa-solid fa-bell text-amber-600";

    return `
      <div id="alert-card-${a.id}" class="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-[0_1px_3px_rgba(0,0,0,0.04)] ${borderLeft} flex flex-col md:flex-row md:items-center justify-between gap-4 transition ${a.is_acknowledged ? 'opacity-60 bg-slate-50/50' : ''}">
        <div class="flex items-start space-x-3.5">
          <div class="w-9 h-9 rounded-xl ${isCrit ? 'bg-rose-50' : 'bg-amber-50'} flex items-center justify-center shrink-0 text-sm mt-0.5">
            <i class="${icon}"></i>
          </div>
          <div class="space-y-1">
            <div class="flex items-center space-x-2">
              <span class="px-2 py-0.5 rounded text-[10px] font-bold border ${badgeColor}">
                ${a.severity}
              </span>
              <h4 class="text-xs font-bold text-slate-900">${a.title}</h4>
              ${a.is_acknowledged ? '<span class="text-[10px] text-emerald-600 font-semibold bg-emerald-50 px-2 py-0.5 rounded"><i class="fa-solid fa-check mr-1"></i>Selesai</span>' : ''}
            </div>
            <p class="text-xs text-slate-600 leading-relaxed">${a.message}</p>
            <div class="flex flex-wrap items-center gap-3 text-[11px] text-slate-400 pt-1">
              ${a.store_name ? `<span><i class="fa-solid fa-store mr-1 text-slate-400"></i>${a.store_name}</span>` : ''}
              ${a.new_price ? `<span class="font-bold text-slate-700">Harga: ${formatIDR(a.new_price)}</span>` : ''}
              <span><i class="fa-regular fa-clock mr-1"></i>${new Date(a.created_at).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })} WIB</span>
            </div>
          </div>
        </div>

        <div class="flex items-center space-x-2 self-end md:self-center shrink-0">
          ${!a.is_acknowledged ? `
            <button onclick="acknowledgeAlert('${a.id}')" class="px-3 py-1.5 rounded-xl bg-emerald-600 text-white hover:bg-emerald-700 text-xs font-semibold transition flex items-center">
              <i class="fa-solid fa-check mr-1 text-[10px]"></i> Tandai Ditinjau
            </button>
          ` : ''}
          <button onclick="deleteAlert('${a.id}')" class="px-3 py-1.5 rounded-xl border border-slate-200 text-slate-600 hover:text-rose-600 hover:bg-rose-50 text-xs font-semibold transition" title="Abaikan alert">
            Abaikan
          </button>
        </div>
      </div>
    `;
  }).join("");
}

function _syncAlertCountersUI() {
  const critCount = allAlerts.filter(a => a.severity === "CRITICAL" && !a.is_acknowledged).length;
  const warnCount = allAlerts.filter(a => a.severity === "WARNING" && !a.is_acknowledged).length;
  const ackCount = allAlerts.filter(a => a.is_acknowledged).length;
  const unreadTotal = critCount + warnCount;

  const critEl = document.getElementById("stat-critical-count");
  if (critEl) critEl.innerText = critCount;
  const warnEl = document.getElementById("stat-warning-count");
  if (warnEl) warnEl.innerText = warnCount;
  const ackEl = document.getElementById("stat-ack-count");
  if (ackEl) ackEl.innerText = ackCount;

  const headerDot = document.getElementById("header-alert-indicator");
  if (headerDot) {
    if (unreadTotal > 0) headerDot.classList.remove("hidden");
    else headerDot.classList.add("hidden");
  }
  const bAlerts = document.getElementById("badge-alerts-count");
  if (bAlerts) bAlerts.innerText = unreadTotal;
  if (typeof invalidateApsUiCache === "function") invalidateApsUiCache();
}

async function acknowledgeAlert(id) {
  const target = allAlerts.find(a => a.id === id);
  const prevAck = target ? target.is_acknowledged : false;
  if (target) {
    target.is_acknowledged = true;
    _syncAlertCountersUI();
    renderAlertList();
  }
  try {
    const res = await fetch(`/api/v1/alerts/${id}/ack`, { method: "PATCH" });
    if (!res.ok) throw new Error("Server error");
    if (typeof showApsToast === "function") showApsToast("Alert ditandai selesai.");
  } catch (e) {
    if (target) {
      target.is_acknowledged = prevAck;
      _syncAlertCountersUI();
      renderAlertList();
    }
    if (typeof showApsToast === "function") showApsToast("Gagal menandai alert: " + e.message, "error");
    else alert("Gagal menandai alert: " + e.message);
  }
}

async function deleteAlert(id) {
  const prevList = [...allAlerts];
  allAlerts = allAlerts.filter(a => a.id !== id);
  _syncAlertCountersUI();
  renderAlertList();
  try {
    const res = await fetch(`/api/v1/alerts/${id}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Server error");
    if (typeof showApsToast === "function") showApsToast("Alert dihapus.");
  } catch (e) {
    allAlerts = prevList;
    _syncAlertCountersUI();
    renderAlertList();
    if (typeof showApsToast === "function") showApsToast("Gagal menghapus alert: " + e.message, "error");
    else alert("Gagal menghapus alert: " + e.message);
  }
}

async function triggerAlertEvaluation() {
  const btn = document.getElementById("btn-eval-alerts");
  if (btn) {
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin mr-1.5"></i> Mengevaluasi...`;
    btn.disabled = true;
  }

  try {
    const res = await fetch("/api/v1/alerts/evaluate", { method: "POST" });
    const json = await res.json();
    if (typeof invalidateApsUiCache === "function") invalidateApsUiCache();
    if (typeof showApsToast === "function") showApsToast(json.data?.message || "Evaluasi alert selesai.");
    await loadAlerts();
    if (typeof updateSidebarBadges === "function") updateSidebarBadges(true);
  } catch (e) {
    if (typeof showApsToast === "function") showApsToast("Gagal mengevaluasi alert: " + e.message, "error");
    else alert("Gagal mengevaluasi alert: " + e.message);
  } finally {
    if (btn) {
      btn.innerHTML = `<i class="fa-solid fa-bolt mr-1.5"></i> Evaluasi Alert Sekarang`;
      btn.disabled = false;
    }
  }
}

window.addEventListener("DOMContentLoaded", () => {
  loadAlerts();
});
