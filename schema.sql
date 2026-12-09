-- ============================================================
-- Workshop Performance Reporting System
-- Database Schema (PostgreSQL 15+)
-- Project: Electrical & Instrument Installation - Farasco / BNP
-- ============================================================

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- ============================================================
-- 1. ENUM TYPES
-- ============================================================

CREATE TYPE user_role AS ENUM (
    'admin',          -- مدیر سیستم
    'manager',        -- مدیر پروژه / ناظر
    'supervisor',     -- سرپرست کارگاه
    'foreman',        -- فورمن
    'viewer'          -- فقط مشاهده
);

CREATE TYPE activity_category AS ENUM (
    'tray_ladder',        -- سینی و لدر
    'tray_cover',         -- کاور سینی/لدر
    'support_install',    -- نصب ساپورت
    'support_prefab',     -- پیش‌ساخت ساپورت
    'device_inst',        -- نصب تجهیزات ابزار دقیق
    'device_lhd',         -- نصب تجهیزات LHD
    'lighting_fixture',   -- فیکسچر روشنایی
    'tubing',             -- تیوبینگ
    'cable_ele',          -- کابل برق
    'gland_ele',          -- گلند برق
    'cable_inst',         -- کابل ابزار دقیق
    'gland_inst',         -- گلند ابزار دقیق
    'conduit',            -- کانduit
    'earthing',           -- ارت
    'other'               -- سایر
);

CREATE TYPE measure_unit AS ENUM (
    'M',      -- متر
    'MTR',    -- متر (جایگزین)
    'PCS',    -- عدد
    'KG',     -- کیلوگرم
    'RUN',    -- ران (کابل)
    'LIT'     -- لیتر
);

CREATE TYPE report_status AS ENUM (
    'draft',       -- پیش‌نویس
    'submitted',   -- ارسال‌شده
    'approved',    -- تأییدشده
    'rejected',    -- ردشده
    'closed'       -- بسته‌شده
);

CREATE TYPE area_code AS ENUM (
    'AREA_04',
    'AREA_12',
    'SUBSTATION',
    'DIESEL_GENERATOR',
    'HVAC',
    'CABLE_GALLERY',
    'OTHER'
);

-- ============================================================
-- 2. USERS & AUTH
-- ============================================================

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    telegram_id     BIGINT UNIQUE,
    username        VARCHAR(100),
    full_name       VARCHAR(200) NOT NULL,
    role            user_role NOT NULL DEFAULT 'foreman',
    phone           VARCHAR(20),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_telegram ON users(telegram_id);
CREATE INDEX idx_users_role ON users(role);

-- ============================================================
-- 3. ACTIVITY CATALOG (آیتم‌های قراردادی)
-- ============================================================

CREATE TABLE activity_catalog (
    id              SERIAL PRIMARY KEY,
    code            VARCHAR(20) UNIQUE NOT NULL,          -- مثلاً EL-75, IN-58
    category        activity_category NOT NULL,
    name_fa         VARCHAR(200) NOT NULL,
    name_en         VARCHAR(200),
    default_unit    measure_unit NOT NULL,
    contract_qty    NUMERIC(14, 3),                       -- حجم کل قرارداد
    unit_weight     NUMERIC(10, 4),                       -- وزن پایه (برای ساپورت)
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order      INT NOT NULL DEFAULT 100,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_catalog_category ON activity_catalog(category);

-- Seed data (آیتم‌های اصلی گزارش شما)
INSERT INTO activity_catalog (code, category, name_fa, name_en, default_unit, contract_qty, sort_order) VALUES
('TRAY-HDG',    'tray_ladder',      'سینی و لدر HDG مستقیم',           'HDG Straight Cable Tray & Ladder',      'M',   11510,  10),
('COVER-HDG',   'tray_cover',       'کاور سینی و لدر HDG',             'HDG Straight Cable Tray & Ladder Cover','M',   7000,   20),
('SUP-INST',    'support_install',  'نصب ساپورت',                      'Installation SUPPORT',                 'KG',  22000,  30),
('SUP-PREFAB',  'support_prefab',   'پیش‌ساخت ساپورت',                  'Prefabrication SUPPORT',               'KG',  22000,  40),
('DEV-INST',    'device_inst',      'نصب تجهیزات ابزار دقیق',          'Installation DEVICE INST',             'PCS', 242,    50),
('DEV-LHD',     'device_lhd',       'نصب تجهیزات LHD',                 'Installation DEVICE LHD',              'PCS', 18,     60),
('LIGHT-FIX',   'lighting_fixture', 'فیکسچر روشنایی',                  'LIGHTING FIXTURE',                     'PCS', 500,    70),
('TUBING',      'tubing',           'تیوبینگ',                         'TUBING',                               'M',   1506,   80),
('CABLE-ELE',   'cable_ele',        'کابل برق',                        'CABLE ELE',                            'M',   117672, 90),
('GLAND-ELE',   'gland_ele',        'گلند برق',                        'Cable Gland ELE',                      'PCS', 3919,   100),
('CABLE-INST',  'cable_inst',       'کابل ابزار دقیق',                 'CABLE INSTRUMENT',                     'M',   99386,  110),
('GLAND-INST',  'gland_inst',       'گلند ابزار دقیق',                 'Cable Gland INSTRUMENT',               'PCS', 1423,   120);

-- ============================================================
-- 4. DAILY REPORTS (گزارش روزانه)
-- ============================================================

CREATE TABLE daily_reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_no       VARCHAR(30) NOT NULL,                 -- EL/INS--457
    report_date     DATE NOT NULL,
    shift           VARCHAR(20) NOT NULL DEFAULT 'day',    -- day / night
    status          report_status NOT NULL DEFAULT 'draft',
    created_by      UUID REFERENCES users(id),
    approved_by     UUID REFERENCES users(id),
    approved_at     TIMESTAMPTZ,
    rejection_note  TEXT,
    notes           TEXT,                                 -- توضیحات کلی روز
    weather         VARCHAR(50),
    site_status     VARCHAR(50) DEFAULT 'Active',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(report_date, shift)
);

CREATE INDEX idx_reports_date ON daily_reports(report_date DESC);
CREATE INDEX idx_reports_status ON daily_reports(status);

-- ============================================================
-- 5. WORK ENTRIES (آیتم‌های کار انجام‌شده)
-- ============================================================

CREATE TABLE work_entries (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id       UUID NOT NULL REFERENCES daily_reports(id) ON DELETE CASCADE,
    catalog_id      INT REFERENCES activity_catalog(id),
    category        activity_category NOT NULL,
    description     VARCHAR(300),                         -- توضیح تکمیلی (مثلاً W=100 H50)
    quantity        NUMERIC(14, 3) NOT NULL,
    unit            measure_unit NOT NULL,
    area            area_code,
    location        VARCHAR(150),                         -- TK-2050B, HVAC-Cable Gallery
    subsystem       VARCHAR(50),                          -- ELCT / INST
    system_type     VARCHAR(50),                          -- Lighting / POWER / INSTRUMENT
    remark          TEXT,
    is_hand_made    BOOLEAN DEFAULT FALSE,                -- Bendهای دست‌ساز
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_entries_report ON work_entries(report_id);
CREATE INDEX idx_entries_category ON work_entries(category);
CREATE INDEX idx_entries_area ON work_entries(area);

-- ============================================================
-- 6. MANPOWER (نفرات)
-- ============================================================

CREATE TABLE manpower_roles (
    id              SERIAL PRIMARY KEY,
    name_fa         VARCHAR(100) NOT NULL,
    name_en         VARCHAR(100),
    sort_order      INT NOT NULL DEFAULT 100
);

INSERT INTO manpower_roles (name_fa, name_en, sort_order) VALUES
('ستادی',           'Staff',            10),
('حد اجرا',         'Site Limit',       20),
('جوشکار',          'Welder',           30),
('سینی‌کار',        'Tray Fitter',      40),
('کانکشن‌کار',      'Connection',       50),
('ارت‌کار',         'Earthing',         60),
('مونتاژکار',       'Assembler',        70),
('تیوب‌کار',        'Tubing',           80),
('کاندوئیت‌کار',    'Conduit',          90),
('کمکی',            'Helper',           100),
('کابل‌کش',         'Cable Puller',     110);

CREATE TABLE daily_manpower (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id       UUID NOT NULL REFERENCES daily_reports(id) ON DELETE CASCADE,
    role_id         INT NOT NULL REFERENCES manpower_roles(id),
    total_count     INT NOT NULL DEFAULT 0,
    present_count   INT NOT NULL DEFAULT 0,
    note            VARCHAR(200),
    
    UNIQUE(report_id, role_id)
);

-- جزئیات عملکرد نفرات کلیدی
CREATE TABLE worker_performance (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id       UUID NOT NULL REFERENCES daily_reports(id) ON DELETE CASCADE,
    worker_names    VARCHAR(300) NOT NULL,                -- می‌تواند چند نفر باشد
    role_label      VARCHAR(100),
    work_item       VARCHAR(200),
    reasonable_qty  NUMERIC(10, 2),                       -- آمار معقول یک نفر
    actual_qty      NUMERIC(10, 2),
    location        VARCHAR(150),
    obstacles       TEXT,                                 -- موانع و مشکلات
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 7. CUMULATIVE PROGRESS (برای سرعت گزارش‌گیری)
-- ============================================================

CREATE TABLE cumulative_progress (
    id              SERIAL PRIMARY KEY,
    catalog_id      INT NOT NULL REFERENCES activity_catalog(id),
    as_of_date      DATE NOT NULL,
    cumulative_qty  NUMERIC(14, 3) NOT NULL DEFAULT 0,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(catalog_id, as_of_date)
);

CREATE INDEX idx_cumulative_date ON cumulative_progress(as_of_date DESC);

-- ============================================================
-- 8. VIEWS (نمای‌های آماده برای داشبورد)
-- ============================================================

-- پیشرفت هر آیتم تا یک تاریخ مشخص
CREATE OR REPLACE VIEW v_progress_summary AS
SELECT
    ac.id AS catalog_id,
    ac.code,
    ac.name_fa,
    ac.name_en,
    ac.category,
    ac.default_unit AS unit,
    ac.contract_qty,
    COALESCE(SUM(we.quantity), 0) AS cumulative_qty,
    ac.contract_qty - COALESCE(SUM(we.quantity), 0) AS remaining_qty,
    CASE
        WHEN ac.contract_qty IS NULL OR ac.contract_qty = 0 THEN 0
        ELSE ROUND((COALESCE(SUM(we.quantity), 0) / ac.contract_qty) * 100, 1)
    END AS progress_pct
FROM activity_catalog ac
LEFT JOIN work_entries we ON we.catalog_id = ac.id
LEFT JOIN daily_reports dr ON dr.id = we.report_id AND dr.status IN ('submitted', 'approved', 'closed')
WHERE ac.is_active = TRUE
GROUP BY ac.id
ORDER BY ac.sort_order;

-- خلاصه گزارش یک روز
CREATE OR REPLACE VIEW v_daily_summary AS
SELECT
    dr.id AS report_id,
    dr.report_no,
    dr.report_date,
    dr.shift,
    dr.status,
    u.full_name AS created_by_name,
    COUNT(we.id) AS entry_count,
    COALESCE(SUM(we.quantity), 0) AS total_quantity_raw,
    (SELECT COALESCE(SUM(present_count), 0) FROM daily_manpower dm WHERE dm.report_id = dr.id) AS total_present,
    (SELECT COALESCE(SUM(total_count), 0) FROM daily_manpower dm WHERE dm.report_id = dr.id) AS total_manpower
FROM daily_reports dr
LEFT JOIN users u ON u.id = dr.created_by
LEFT JOIN work_entries we ON we.report_id = dr.id
GROUP BY dr.id, u.full_name;

-- ============================================================
-- 9. FUNCTIONS
-- ============================================================

-- محاسبه درصد رضایت
CREATE OR REPLACE FUNCTION calc_satisfaction(actual NUMERIC, reasonable NUMERIC)
RETURNS NUMERIC AS $$
BEGIN
    IF reasonable IS NULL OR reasonable = 0 THEN
        RETURN NULL;
    END IF;
    RETURN ROUND((actual / reasonable) * 100, 1);
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- تریگر به‌روزرسانی updated_at
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_reports_updated
    BEFORE UPDATE ON daily_reports
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- 10. COMMENTS
-- ============================================================

COMMENT ON TABLE daily_reports IS 'گزارش‌های روزانه عملکرد کارگاه';
COMMENT ON TABLE work_entries IS 'آیتم‌های کار انجام‌شده در هر گزارش';
COMMENT ON TABLE activity_catalog IS 'کاتالوگ آیتم‌های قراردادی';
COMMENT ON TABLE daily_manpower IS 'آمار نفرات به تفکیک سمت';
COMMENT ON TABLE worker_performance IS 'جزئیات عملکرد نفرات کلیدی';
