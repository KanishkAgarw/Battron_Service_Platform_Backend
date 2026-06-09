-- 1. Users (technicians + admins) ---------------------------------
CREATE TABLE users (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  full_name     VARCHAR(120)    NOT NULL,
  email         VARCHAR(190)    NOT NULL,
  password_hash VARCHAR(255)    NOT NULL,
  role          ENUM('technician','admin') NOT NULL DEFAULT 'technician',
  is_active     TINYINT(1)      NOT NULL DEFAULT 1,
  created_at    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
);

-- 2. Jobs (one row per job card) ----------------------------------
CREATE TABLE jobs (
  id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  jcno            VARCHAR(24)     NOT NULL,        -- BTN-YYMMDD-NNN, generated server-side
  status          ENUM('draft','in_progress','done') NOT NULL DEFAULT 'draft',
  technician_id   BIGINT UNSIGNED NULL,

  -- §1 job & customer
  channel         VARCHAR(40)  NULL,
  customer_name   VARCHAR(120) NULL,
  mobile          VARCHAR(20)  NULL,
  vehicle_reg     VARCHAR(20)  NULL,
  vehicle_model   VARCHAR(80)  NULL,
  date_in         DATETIME     NULL,

  -- §2 financing
  financed        VARCHAR(10)  NULL,               -- Unknown/Yes/No
  lender          VARCHAR(80)  NULL,
  loan_id         VARCHAR(60)  NULL,

  -- §3 battery identification
  brand           VARCHAR(80)  NULL,
  chemistry       VARCHAR(20)  NULL,               -- LFP/NMC/Lead-acid
  pack_voltage    DECIMAL(7,2) NULL,
  rated_ah        DECIMAL(7,2) NULL,
  config          VARCHAR(20)  NULL,
  cell_qty        SMALLINT UNSIGNED NULL,
  bms             VARCHAR(80)  NULL,
  serial          VARCHAR(80)  NULL,
  invoice_date    DATE         NULL,
  age_months      SMALLINT UNSIGNED NULL,
  orig_warranty_months SMALLINT UNSIGNED NULL,

  -- §4 complaint
  reported_backup VARCHAR(40)  NULL,               -- repkm
  complaint_notes TEXT         NULL,

  -- §5 diagnostics: multimeter
  rest_v          DECIMAL(7,2) NULL,
  load_v          DECIMAL(7,2) NULL,
  charger_v       DECIMAL(7,2) NULL,
  -- BMS read
  soc             DECIMAL(5,2) NULL,
  bms_soh         DECIMAL(5,2) NULL,
  cycle_count     INT UNSIGNED NULL,
  min_cell_v      DECIMAL(6,3) NULL,
  max_cell_v      DECIMAL(6,3) NULL,
  max_temp        DECIMAL(5,2) NULL,
  fault_codes     VARCHAR(255) NULL,
  -- charger
  charge_current  DECIMAL(7,2) NULL,
  charge_time     VARCHAR(10)  NULL,               -- hh:mm
  reached_full    VARCHAR(5)   NULL,               -- Yes/No
  -- discharger (capacity test → SoH)
  discharge_current DECIMAL(7,2) NULL,
  measured_ah     DECIMAL(7,2) NULL,
  discharge_time  VARCHAR(10)  NULL,
  cutoff_v        DECIMAL(7,2) NULL,
  -- balancer
  balance_time    VARCHAR(10)  NULL,

  -- §6 diagnosis & work
  subsystem       VARCHAR(40)  NULL,
  root_cause      VARCHAR(40)  NULL,
  diagnosis_notes TEXT         NULL,

  -- §8 result & handover
  date_out        DATETIME      NULL,
  final_ah        DECIMAL(7,2)  NULL,
  new_battery_price DECIMAL(12,2) NULL,
  charges         DECIMAL(12,2) NULL,
  warranty_given_months SMALLINT UNSIGNED NULL,
  outcome         VARCHAR(40)   NULL,
  verdict         TEXT          NULL,

  -- derived / computed (written by backend on every save)
  sag_v           DECIMAL(7,2) NULL,
  dv_bms_mv       INT          NULL,
  dv_before_mv    INT          NULL,
  dv_after_mv     INT          NULL,
  soh_incoming    DECIMAL(5,2) NULL,
  soh_after       DECIMAL(5,2) NULL,
  soh_gain        DECIMAL(6,2) NULL,
  warranty_status VARCHAR(60)  NULL,
  tat_minutes     INT          NULL,
  est_range_km    INT          NULL,
  safety_flag     TINYINT(1)   NOT NULL DEFAULT 0,
  score           TINYINT UNSIGNED NULL,           -- 0..100
  grade           CHAR(1)      NULL,               -- A/B/C/D
  resale_value    DECIMAL(12,2) NULL,
  resale_fit      TINYINT(1)   NULL,
  underwriting_flag VARCHAR(60) NULL,              -- ok / warn / bad

  -- audit
  created_by      BIGINT UNSIGNED NULL,
  updated_by      BIGINT UNSIGNED NULL,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  PRIMARY KEY (id)
);

-- 3. Controlled vocab for chips -----------------------------------
CREATE TABLE chip_options (
  id         SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  category   ENUM('complaint','visual','action') NOT NULL,
  label      VARCHAR(80) NOT NULL,
  is_safety  TINYINT(1)  NOT NULL DEFAULT 0,        -- VIS_SAFETY → caps score at 55
  sort_order SMALLINT    NOT NULL DEFAULT 0,
  is_active  TINYINT(1)  NOT NULL DEFAULT 1,
  PRIMARY KEY (id)
);

CREATE TABLE job_chips (
  id int not null,
  job_id   INT    NOT NULL,
  chip_id   int UNSIGNED NOT NULL,
  PRIMARY KEY (id)
);

-- 4. Parts / cells used (§7) --------------------------------------
CREATE TABLE job_parts (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  job_id     BIGINT UNSIGNED NOT NULL,
  brand      VARCHAR(120) NULL,
  spec       VARCHAR(120) NULL,
  qty        DECIMAL(8,2) NULL,
  position   VARCHAR(120) NULL,
  sort_order SMALLINT NOT NULL DEFAULT 0,
  PRIMARY KEY (id)
);

-- 5. Per-cell voltages, before/after grids (§5) -------------------
CREATE TABLE job_cell_readings (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  job_id     BIGINT UNSIGNED NOT NULL,
  phase      ENUM('before','after') NOT NULL,
  cell_index SMALLINT UNSIGNED NOT NULL,            -- 1..64
  voltage    DECIMAL(6,3) NULL,
  PRIMARY KEY (id)
);

-- 6. OPTIONAL: score history (collateral health over time) --------
CREATE TABLE job_score_history (
  id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  job_id       BIGINT UNSIGNED NOT NULL,
  score        TINYINT UNSIGNED NULL,
  grade        CHAR(1) NULL,
  soh          DECIMAL(5,2) NULL,
  dv_mv        INT NULL,
  resale_value DECIMAL(12,2) NULL,
  safety_flag  TINYINT(1) NOT NULL DEFAULT 0,
  computed_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
);
