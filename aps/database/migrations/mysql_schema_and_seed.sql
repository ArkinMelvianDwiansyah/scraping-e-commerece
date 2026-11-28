-- =============================================================================
-- DATABASE SCHEMA & SEED FOR APS PLATFORM (MYSQL 8.0+ / LARAGON)
-- Database: scraping_aps
-- Generated: 2026-11-22
-- =============================================================================

CREATE DATABASE IF NOT EXISTS `scraping_aps` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `scraping_aps`;

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `daily_schedule_configs`;
DROP TABLE IF EXISTS `alert_events`;
DROP TABLE IF EXISTS `alert_rules`;
DROP TABLE IF EXISTS `tracked_competitors`;
DROP TABLE IF EXISTS `research_run_items`;
DROP TABLE IF EXISTS `research_runs`;
DROP TABLE IF EXISTS `product_mappings`;
DROP TABLE IF EXISTS `own_products`;
DROP TABLE IF EXISTS `price_history`;
DROP TABLE IF EXISTS `scrape_results`;
DROP TABLE IF EXISTS `scrape_jobs`;
DROP TABLE IF EXISTS `watch_items`;
DROP TABLE IF EXISTS `marketplaces`;
DROP TABLE IF EXISTS `api_keys`;
DROP TABLE IF EXISTS `user_sessions`;
DROP TABLE IF EXISTS `users`;
DROP TABLE IF EXISTS `roles`;

SET FOREIGN_KEY_CHECKS = 1;

-- -----------------------------------------------------------------------------
-- 1. ROLES
-- -----------------------------------------------------------------------------
CREATE TABLE `roles` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `name` VARCHAR(50) NOT NULL UNIQUE,
    `description` TEXT NULL,
    `permissions` JSON NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `roles` (`id`, `name`, `description`, `permissions`) VALUES
('r-admin-001', 'ADMIN', 'Super administrator sistem dengan akses penuh', '{"all": true}'),
('r-sales-002', 'SALES', 'Akun tim sales & riset pasar Jalanin Web', '{"sales": true, "comparator": true, "research": true, "export": true}');

-- -----------------------------------------------------------------------------
-- 2. USERS (Admin & Sales)
-- -----------------------------------------------------------------------------
CREATE TABLE `users` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `role_id` VARCHAR(36) NOT NULL,
    `email` VARCHAR(255) NOT NULL UNIQUE,
    `name` VARCHAR(150) NOT NULL,
    `password_hash` VARCHAR(255) NOT NULL,
    `organization_name` VARCHAR(150) DEFAULT 'Jalanin Web',
    `max_watch_items` INT NOT NULL DEFAULT 20,
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_users_role` FOREIGN KEY (`role_id`) REFERENCES `roles` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Catatan: jalankan `python setup_database.py` untuk membuat hash PBKDF2-SHA256 otomatis
INSERT INTO `users` (`id`, `role_id`, `email`, `name`, `password_hash`, `organization_name`, `max_watch_items`, `is_active`) VALUES
('u-admin-001', 'r-admin-001', 'admin@jalaninweb.com', 'Admin Procurement', 'pbkdf2_sha256$mock$upgrade_via_setup', 'Jalanin Web Procurement', 100, 1),
('u-sales-002', 'r-sales-002', 'sales@jalaninweb.com', 'Tim Sales Jalanin Web', 'pbkdf2_sha256$mock$upgrade_via_setup', 'Jalanin Web Sales Intelligence', 50, 1);

-- -----------------------------------------------------------------------------
-- 2b. USER SESSIONS (Web Login Sessions)
-- -----------------------------------------------------------------------------
CREATE TABLE `user_sessions` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `token_hash` VARCHAR(64) NOT NULL UNIQUE,
    `role_name` VARCHAR(50) NOT NULL,
    `ip_address` VARCHAR(64) NULL,
    `user_agent` VARCHAR(255) NULL,
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `expires_at` DATETIME NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_usess_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 3. API KEYS
-- -----------------------------------------------------------------------------
CREATE TABLE `api_keys` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `name` VARCHAR(100) NOT NULL,
    `key_hash` VARCHAR(64) NOT NULL UNIQUE,
    `prefix` VARCHAR(10) NOT NULL DEFAULT 'aps_live_',
    `last_used_at` DATETIME NULL,
    `expires_at` DATETIME NULL,
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_apikeys_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `api_keys` (`id`, `user_id`, `name`, `key_hash`, `prefix`, `is_active`) VALUES
('k-dev-001', 'u-admin-001', 'Development API Key', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'aps_live_', 1);

-- -----------------------------------------------------------------------------
-- 4. MARKETPLACES
-- -----------------------------------------------------------------------------
CREATE TABLE `marketplaces` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL UNIQUE,
    `slug` VARCHAR(50) NOT NULL UNIQUE,
    `base_url` VARCHAR(255) NOT NULL,
    `adapter_status` VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    `rate_limit_delay_ms` INT NOT NULL DEFAULT 4000,
    `config` JSON NULL,
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `marketplaces` (`id`, `name`, `slug`, `base_url`, `adapter_status`, `rate_limit_delay_ms`) VALUES
('mp-tokopedia-001', 'Tokopedia', 'tokopedia', 'https://www.tokopedia.com', 'ACTIVE', 4000),
('mp-shopee-002', 'Shopee Indonesia', 'shopee', 'https://shopee.co.id', 'ACTIVE', 5000),
('mp-pihps-003', 'PIHPS Nasional (Pangan)', 'pihps', 'https://www.bi.go.id/hargapangan', 'ACTIVE', 3000);

-- -----------------------------------------------------------------------------
-- 5. WATCH ITEMS
-- -----------------------------------------------------------------------------
CREATE TABLE `watch_items` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `marketplace_id` VARCHAR(36) NOT NULL,
    `label` VARCHAR(200) NOT NULL,
    `input_type` VARCHAR(20) NOT NULL DEFAULT 'URL',
    `keyword_or_url` TEXT NOT NULL,
    `frequency` VARCHAR(30) NOT NULL DEFAULT 'DAILY',
    `schedule_time` VARCHAR(10) DEFAULT '06:00:00',
    `unit_category` VARCHAR(20) NOT NULL DEFAULT 'LITER',
    `unit_quantity` DECIMAL(10,2) DEFAULT 2.00,
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_watch_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_watch_marketplace` FOREIGN KEY (`marketplace_id`) REFERENCES `marketplaces` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `watch_items` (`id`, `user_id`, `marketplace_id`, `label`, `input_type`, `keyword_or_url`, `frequency`, `unit_category`, `unit_quantity`) VALUES
('w-bimoli-01', 'u-admin-001', 'mp-tokopedia-001', 'Minyak Goreng Bimoli 2 Liter', 'URL', 'https://www.tokopedia.com/find/minyak-goreng-bimoli-2l', 'DAILY', 'LITER', 2.00),
('w-sunco-02', 'u-admin-001', 'mp-tokopedia-001', 'Minyak Goreng SunCo 2 Liter', 'URL', 'https://www.tokopedia.com/find/sunco-2-liter', 'DAILY', 'LITER', 2.00),
('w-beras-03', 'u-admin-001', 'mp-tokopedia-001', 'Beras Setra Ramos 5kg', 'URL', 'https://www.tokopedia.com/find/beras-setra-ramos-5kg', 'DAILY', 'KG', 5.00);

-- -----------------------------------------------------------------------------
-- 6. SCRAPE JOBS & RESULTS
-- -----------------------------------------------------------------------------
CREATE TABLE `scrape_jobs` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `watch_item_id` VARCHAR(36) NOT NULL,
    `idempotency_key` VARCHAR(120) NOT NULL UNIQUE,
    `trigger_type` VARCHAR(20) NOT NULL DEFAULT 'SCHEDULED',
    `status` VARCHAR(30) NOT NULL DEFAULT 'SUCCESS',
    `started_at` DATETIME NULL,
    `finished_at` DATETIME NULL,
    `duration_ms` INT DEFAULT 0,
    `error_message` TEXT NULL,
    `retry_count` INT NOT NULL DEFAULT 0,
    `worker_node` VARCHAR(100) DEFAULT 'worker-primary',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_jobs_watch` FOREIGN KEY (`watch_item_id`) REFERENCES `watch_items` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `scrape_results` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `job_id` VARCHAR(36) NOT NULL,
    `watch_item_id` VARCHAR(36) NOT NULL,
    `marketplace_id` VARCHAR(36) NOT NULL,
    
    `platform_product_id` VARCHAR(100) NULL,
    `platform_shop_id` VARCHAR(100) NULL,
    `product_name` TEXT NOT NULL,
    `brand` VARCHAR(150) NULL,
    `category_breadcrumb` JSON NULL,
    `specifications` JSON NULL,
    `description_text` TEXT NULL,
    `image_urls` JSON NULL,

    `price_current` DECIMAL(15,2) NOT NULL,
    `price_original` DECIMAL(15,2) NULL,
    `discount_pct` DECIMAL(5,2) DEFAULT 0.00,
    `price_per_unit` DECIMAL(15,2) NULL,
    `unit_category` VARCHAR(20) DEFAULT 'PCS',
    `unit_quantity` DECIMAL(10,2) DEFAULT 1.00,
    `size_label` VARCHAR(100) NULL,

    `units_sold` INT DEFAULT 0,
    `rating` DECIMAL(3,2) DEFAULT 0.00,
    `review_count` INT DEFAULT 0,

    `stock_status` VARCHAR(30) DEFAULT 'IN_STOCK',
    `store_name` VARCHAR(200) NULL,
    `store_url` TEXT NULL,
    `store_city` VARCHAR(100) NULL,
    `store_type` VARCHAR(50) DEFAULT 'Power Merchant',

    `product_url` TEXT NOT NULL,
    `is_anomalous` TINYINT(1) DEFAULT 0,
    `scraped_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_results_job` FOREIGN KEY (`job_id`) REFERENCES `scrape_jobs` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_results_watch` FOREIGN KEY (`watch_item_id`) REFERENCES `watch_items` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_results_mp` FOREIGN KEY (`marketplace_id`) REFERENCES `marketplaces` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 7. OWN PRODUCTS (SKU KITA) & PRODUCT MAPPINGS
-- -----------------------------------------------------------------------------
CREATE TABLE `own_products` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `sku` VARCHAR(100) NOT NULL UNIQUE,
    `name` VARCHAR(200) NOT NULL,
    `brand` VARCHAR(150) NULL,
    `category` VARCHAR(100) NULL,
    `unit_category` VARCHAR(20) NOT NULL DEFAULT 'KG',
    `unit_quantity` DECIMAL(10,2) NOT NULL DEFAULT 1.00,
    `target_price` DECIMAL(15,2) NOT NULL,
    `cost_price` DECIMAL(15,2) NULL,
    `min_margin_pct` DECIMAL(5,2) DEFAULT 15.00,
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_own_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `own_products` (`id`, `user_id`, `sku`, `name`, `brand`, `category`, `unit_category`, `unit_quantity`, `target_price`, `cost_price`, `min_margin_pct`) VALUES
('op-jw-01', 'u-admin-001', 'JW-BIMOLI-2L', 'Minyak Goreng Bimoli Klasik 2 Liter', 'Bimoli', 'Minyak Goreng', 'LITER', 2.00, 36575.00, 30000.00, 18.00),
('op-jw-02', 'u-admin-001', 'JW-BERAS-5KG', 'Beras Premium Super Ramos 5kg', 'Jalanin Web Rice', 'Beras', 'KG', 5.00, 68500.00, 56000.00, 15.00);

CREATE TABLE `product_mappings` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `own_product_id` VARCHAR(36) NOT NULL,
    `marketplace_slug` VARCHAR(50) DEFAULT 'tokopedia',
    `marketplace_url` TEXT NOT NULL,
    `competitor_product_name` VARCHAR(255) NOT NULL,
    `competitor_store_name` VARCHAR(150) NULL,
    `match_confidence` DECIMAL(3,2) DEFAULT 1.00,
    `notes` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_map_own` FOREIGN KEY (`own_product_id`) REFERENCES `own_products` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 8. RESEARCH RUNS & RESEARCH RUN ITEMS
-- -----------------------------------------------------------------------------
CREATE TABLE `research_runs` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `name` VARCHAR(200) NOT NULL,
    `keyword` VARCHAR(200) NOT NULL,
    `platforms` JSON NULL,
    `target_size` JSON NULL,
    `filters` JSON NULL,
    `item_count` INT DEFAULT 0,
    `min_price` DECIMAL(15,2) NULL,
    `avg_price` DECIMAL(15,2) NULL,
    `max_price` DECIMAL(15,2) NULL,
    `median_price` DECIMAL(15,2) NULL,
    `status` VARCHAR(30) DEFAULT 'COMPLETED',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_research_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `research_run_items` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `run_id` VARCHAR(36) NOT NULL,
    `platform` VARCHAR(50) DEFAULT 'tokopedia',
    `platform_product_id` VARCHAR(100) NULL,
    `product_name` TEXT NOT NULL,
    `price` DECIMAL(15,2) NOT NULL,
    `unit_price` DECIMAL(15,2) NOT NULL,
    `unit_category` VARCHAR(20) DEFAULT 'PCS',
    `unit_quantity` DECIMAL(10,2) DEFAULT 1.00,
    `size_label` VARCHAR(100) NULL,
    `is_sachet` TINYINT(1) DEFAULT 0,
    `is_bundle` TINYINT(1) DEFAULT 0,
    `store_name` VARCHAR(150) NULL,
    `store_city` VARCHAR(100) NULL,
    `rating` DECIMAL(3,2) DEFAULT 0.00,
    `units_sold` INT DEFAULT 0,
    `product_url` TEXT NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_run_items` FOREIGN KEY (`run_id`) REFERENCES `research_runs` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 9. TRACKED COMPETITORS, ALERTS, & DAILY SCHEDULER CONFIG
-- -----------------------------------------------------------------------------
CREATE TABLE `tracked_competitors` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `store_name` VARCHAR(150) NOT NULL,
    `store_city` VARCHAR(100) NULL,
    `marketplace_slug` VARCHAR(50) DEFAULT 'tokopedia',
    `store_url` TEXT NULL,
    `store_tier` VARCHAR(50) DEFAULT 'Power Merchant',
    `is_starred` TINYINT(1) NOT NULL DEFAULT 1,
    `notes` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_tc_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `alert_rules` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `rule_type` VARCHAR(50) NOT NULL,
    `target_own_product_id` VARCHAR(36) NULL,
    `threshold_pct` DECIMAL(5,2) DEFAULT 5.00,
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_ar_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `alert_events` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL,
    `rule_type` VARCHAR(50) NOT NULL,
    `severity` VARCHAR(20) DEFAULT 'WARNING',
    `title` VARCHAR(255) NOT NULL,
    `message` TEXT NOT NULL,
    `product_name` VARCHAR(255) NULL,
    `store_name` VARCHAR(150) NULL,
    `old_price` DECIMAL(15,2) NULL,
    `new_price` DECIMAL(15,2) NULL,
    `is_acknowledged` TINYINT(1) NOT NULL DEFAULT 0,
    `acknowledged_at` DATETIME NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_ae_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `daily_schedule_configs` (
    `id` VARCHAR(36) NOT NULL PRIMARY KEY,
    `user_id` VARCHAR(36) NOT NULL UNIQUE,
    `cron_time` VARCHAR(10) DEFAULT '06:00',
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `last_run_at` DATETIME NULL,
    `last_status` VARCHAR(30) DEFAULT 'SUCCESS',
    `last_items_scraped` INT DEFAULT 3,
    `last_duration_sec` DECIMAL(6,2) DEFAULT 4.25,
    `log_summary` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_sched_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `daily_schedule_configs` (`id`, `user_id`, `cron_time`, `is_active`, `last_run_at`, `last_status`, `last_items_scraped`, `last_duration_sec`, `log_summary`) VALUES
('dsc-001', 'u-admin-001', '06:00', 1, NOW(), 'SUCCESS', 3, 4.25, 'Auto-scrape jam 06:00 WIB sukses untuk seluruh Produk Pantauan.');
