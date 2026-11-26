/**
 * APS Platform - Daily Scheduler View Logic (Tahap 2)
 */

async function loadSchedulerStatus() {
  try {
    const res = await fetch("/api/v1/scheduler/config");
    const json = await res.json();
    const data = json.data;
    if (!data) return;

    // Toggle and cron time input
    const toggleEl = document.getElementById("sched-is-active");
    if (toggleEl) toggleEl.checked = data.is_active;

    const labelToggle = document.getElementById("label-toggle-active");
    if (labelToggle) {
      labelToggle.innerText = data.is_active ? "Aktif (Enabled)" : "Nonaktif (Disabled)";
      labelToggle.className = `text-xs font-semibold ${data.is_active ? 'text-emerald-700' : 'text-slate-500'}`;
    }

    const timeInput = document.getElementById("sched-cron-time");
    if (timeInput) timeInput.value = data.cron_time || "06:00";

    const heroStatus = document.getElementById("sched-hero-status");
    if (heroStatus) {
      heroStatus.innerText = data.is_active ? `Scheduler Aktif: Jam ${data.cron_time || '06:00'} WIB` : "Scheduler Nonaktif";
    }

    // Status Badge
    const statusBadge = document.getElementById("sched-status-badge");
    if (statusBadge) {
      const isOk = data.last_status === "SUCCESS";
      statusBadge.innerText = isOk ? "SUCCESS (200 OK)" : (data.last_status || "IDLE");
      statusBadge.className = `px-2.5 py-1 rounded-lg text-xs font-bold border ${isOk ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-slate-100 text-slate-700 border-slate-200'}`;
    }

    // Metrics
    const lastRunEl = document.getElementById("metric-last-run");
    if (lastRunEl) {
      lastRunEl.innerText = data.last_run_at 
        ? new Date(data.last_run_at).toLocaleString('id-ID', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
        : "-";
    }

    const countEl = document.getElementById("metric-items-count");
    if (countEl) countEl.innerText = `${data.last_items_scraped || 0} SKU`;

    const durEl = document.getElementById("metric-duration");
    if (durEl) durEl.innerText = `${data.last_duration_sec || '0.00'} dtk`;

    // Log Box
    const logBox = document.getElementById("sched-log-box");
    if (logBox) {
      logBox.innerText = data.log_summary || `[${data.cron_time || '06:00'}:00 WIB] Auto-scrape siap dieksekusi setiap pagi.`;
    }

  } catch (e) {
    console.warn("Error loading scheduler config:", e);
  }
}

async function saveSchedulerConfig() {
  const isActive = document.getElementById("sched-is-active")?.checked ?? true;
  const cronTime = document.getElementById("sched-cron-time")?.value?.trim() || "06:00";

  try {
    const res = await fetch("/api/v1/scheduler/config", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_active: isActive, cron_time: cronTime })
    });
    if (res.ok) {
      loadSchedulerStatus();
    }
  } catch (e) {
    alert("Gagal menyimpan konfigurasi scheduler: " + e.message);
  }
}

async function triggerManualRun() {
  const btn = document.getElementById("btn-trigger-sched");
  if (btn) {
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin mr-2"></i> Mengeksekusi Scrape...`;
    btn.disabled = true;
  }

  try {
    const res = await fetch("/api/v1/scheduler/trigger", { method: "POST" });
    const json = await res.json();
    alert(json.data?.message || "Auto-scrape berhasil dijalankan!");
    loadSchedulerStatus();
  } catch (e) {
    alert("Gagal mengeksekusi run scheduler: " + e.message);
  } finally {
    if (btn) {
      btn.innerHTML = `<i class="fa-solid fa-play mr-2"></i> Jalankan Sekarang`;
      btn.disabled = false;
    }
  }
}

window.addEventListener("DOMContentLoaded", () => {
  loadSchedulerStatus();
});
