# Panduan Lengkap Migrasi ke Laravel (APS Intelligence Platform)

Dokumen ini adalah acuan arsitektur dan teknis bagi Tim IT dan Pengembang untuk merombak antarmuka web APS Intelligence dari Python Jinja2 menjadi **Laravel (PHP 8.2+ / 8.3+)**.

---

## 1. Arsitektur Hybrid: Laravel + Python Core

Untuk performa scraping optimal tanpa kendala library browser/headless di PHP:
- **Laravel (Frontend & Web API)**: Menangani otentikasi pengguna, antarmuka Blade + Tailwind CSS, routing web, Eloquent ORM, dan export laporan (Excel/PDF).
- **Python Scraping Core**: Tetap bertindak sebagai engine penarik data marketplace, pembersih data (`unit_parser.py`), dan penghitung normalisasi kemasan, yang dapat dipanggil oleh Laravel lewat:
  1. **Artisan Command / Process**: `Process::run(['python', 'run_scrape.py', '--keyword', $keyword])`
  2. **Laravel Queue Worker**: Menjalankan scraping secara asynchronous di background sehingga web tidak *timeout*.
  3. **Shared Database (MySQL)**: Keduanya membaca dan menulis ke database MySQL yang sama (`scraping_aps`).

```
+--------------------------------------------------------------+
|                    LARAVEL 11 / 12 APPLICATION               |
|                                                              |
|   [Blade Views + Tailwind] <--> [Controllers & API Routes]   |
|                                         |                    |
|                                   [Eloquent ORM]             |
+-----------------------------------------+--------------------+
                                          |
                                    v (MySQL 8.4)
                     +----------------------------+
                     |   DATABASE: scraping_aps   |
                     +----------------------------+
                                    ^ (pymysql)
                                    |
+-----------------------------------------+--------------------+
|                PYTHON SCRAPING ENGINE & DAEMON               |
|                                                              |
|   [Scheduler Jam 06:00] <--> [Tokopedia / Shopee Adapters]   |
|   [Unit Parser (KG/L)]  <--> [Anti-Bot & Dedup Pipeline]     |
+--------------------------------------------------------------+
```

---

## 2. Konfigurasi Database (`.env` Laravel)

Database MySQL telah disiapkan dan aktif di Laragon. Konfigurasikan file `.env` di project Laravel Anda:

```dotenv
DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=scraping_aps
DB_USERNAME=root
DB_PASSWORD=
```

File schema lengkap dan data awal telah diekspor di:
`aps/database/migrations/mysql_schema_and_seed.sql`

---

## 3. Pemetaan Database ke Laravel Eloquent Models

| Tabel MySQL | Laravel Eloquent Model | File Path |
|---|---|---|
| `users` | `User` | `app/Models/User.php` |
| `roles` | `Role` | `app/Models/Role.php` |
| `marketplaces` | `Marketplace` | `app/Models/Marketplace.php` |
| `watch_items` | `WatchItem` | `app/Models/WatchItem.php` |
| `scrape_jobs` | `ScrapeJob` | `app/Models/ScrapeJob.php` |
| `scrape_results` | `ScrapeResult` | `app/Models/ScrapeResult.php` |
| `own_products` | `OwnProduct` | `app/Models/OwnProduct.php` |
| `product_mappings` | `ProductMapping` | `app/Models/ProductMapping.php` |
| `research_runs` | `ResearchRun` | `app/Models/ResearchRun.php` |
| `research_run_items` | `ResearchRunItem` | `app/Models/ResearchRunItem.php` |
| `tracked_competitors` | `TrackedCompetitor` | `app/Models/TrackedCompetitor.php` |
| `alert_rules` | `AlertRule` | `app/Models/AlertRule.php` |
| `alert_events` | `AlertEvent` | `app/Models/AlertEvent.php` |
| `daily_schedule_configs`| `DailyScheduleConfig` | `app/Models/DailyScheduleConfig.php` |

---

## 4. Pemetaan Tampilan (Jinja2 -> Blade Templates)

Seluruh template Jinja2 saat ini sengaja dirancang 100% modular dengan tag semantic dan Tailwind CSS agar proses konversi ke Blade berjalan mudah (cukup mengganti syntax `{% ... %}` ke `@...`):

| Template Jinja2 Saat Ini | Template Laravel Blade | Keterangan |
|---|---|---|
| `templates/base.html` | `resources/views/layouts/app.blade.php` | Master layout (Sidebar + Header + Modal) |
| `templates/dashboard.html` | `resources/views/dashboard.blade.php` | Ringkasan Sales (C1-C5) |
| `templates/own_products.html` | `resources/views/own-products/index.blade.php`| Master SKU produk internal sales |
| `templates/comparator.html` | `resources/views/comparator/index.blade.php` | Live keyword scraping & filters |
| `templates/research_runs.html`| `resources/views/research-runs/index.blade.php`| Riwayat riset pasar tersimpan |
| `templates/competitors.html` | `resources/views/competitors/index.blade.php` | Profil seller & bintang prioritas |
| `templates/alerts.html` | `resources/views/alerts/index.blade.php` | Feed alert undercut margin |
| `templates/analytics.html` | `resources/views/analytics/index.blade.php` | Chart C4 (Median), C6 (Kuadran), C8 (Kota) |
| `templates/watch_items.html` | `resources/views/watch-items/index.blade.php` | Manajemen produk pantauan |
| `templates/scheduler.html` | `resources/views/scheduler/index.blade.php` | Pengaturan auto-scrape 06:00 WIB |
| `templates/audit_trail.html` | `resources/views/audit/index.blade.php` | Audit trail riwayat harga append-only |
| `templates/api_docs.html` | `resources/views/docs/api.blade.php` | Dokumentasi REST API v1 |

### Contoh Konversi Jinja2 ke Blade:
```html
<!-- Jinja2 -->
{% extends "base.html" %}
{% block content %}
  <h1 class="text-xl font-bold">{{ product.name }}</h1>
  {% for item in items %}
    <p>{{ item.price }}</p>
  {% endfor %}
{% endblock %}

<!-- Laravel Blade -->
@extends('layouts.app')
@section('content')
  <h1 class="text-xl font-bold">{{ $product->name }}</h1>
  @foreach ($items as $item)
    <p>{{ $item->price }}</p>
  @endforeach
@endsection
```

---

## 5. Pemetaan Rute & Controller Laravel

### Rute Web (`routes/web.php`):
```php
use App\Http\Controllers\DashboardController;
use App\Http\Controllers\OwnProductController;
use App\Http\Controllers\CompetitorController;
use App\Http\Controllers\AlertController;
use App\Http\Controllers\SchedulerController;

Route::get('/', [DashboardController::class, 'index'])->name('dashboard');
Route::get('/dashboard', [DashboardController::class, 'index']);
Route::get('/own-products', [OwnProductController::class, 'index'])->name('own-products.index');
Route::get('/competitors', [CompetitorController::class, 'index'])->name('competitors.index');
Route::get('/alerts', [AlertController::class, 'index'])->name('alerts.index');
Route::get('/scheduler', [SchedulerController::class, 'index'])->name('scheduler.index');
Route::get('/analytics', [DashboardController::class, 'analytics'])->name('analytics.index');
Route::get('/comparator', [DashboardController::class, 'comparator'])->name('comparator.index');
Route::get('/research-runs', [DashboardController::class, 'researchRuns'])->name('research-runs.index');
Route::get('/watch-items', [DashboardController::class, 'watchItems'])->name('watch-items.index');
Route::get('/audit-trail', [DashboardController::class, 'auditTrail'])->name('audit.index');
```

---

## 6. Integrasi Pemanggilan Scraper dari Laravel

Saat pengguna menekan tombol "Scrape Sekarang" atau "Cari Keyword" di Laravel:
```php
namespace App\Services;

use Illuminate\Support\Facades\Process;

class ScraperService
{
    public function searchKeyword(string $keyword, int $limit = 50, string $platform = 'tokopedia'): array
    {
        $pythonPath = base_path('scraper_core/.venv/Scripts/python.exe');
        $scriptPath = base_path('scraper_core/run_scrape.py');

        $result = Process::path(base_path('scraper_core'))
            ->run([$pythonPath, $scriptPath, '--keyword', $keyword, '--limit', (string)$limit]);

        if ($result->successful()) {
            return json_decode($result->output(), true);
        }

        throw new \Exception("Scraping gagal: " . $result->errorOutput());
    }
}
```
