-- ═══════════════════════════════════════════════════════
-- Identity Verification System — MySQL 8.0
-- ═══════════════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS ivs_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE ivs_db;

-- ─── ROLES ────────────────────────────────────────────
CREATE TABLE roles (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  name        VARCHAR(50) NOT NULL UNIQUE,
  description TEXT,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─── USERS ────────────────────────────────────────────
CREATE TABLE users (
  id              CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  first_name      VARCHAR(100) NOT NULL,
  last_name       VARCHAR(100) NOT NULL,
  email           VARCHAR(255) NOT NULL UNIQUE,
  password_hash   VARCHAR(255) NOT NULL,
  role_id         INT NOT NULL DEFAULT 1,
  status          ENUM('PENDING','ACTIVE','SUSPENDED','DELETED') NOT NULL DEFAULT 'PENDING',
  face_enrolled   TINYINT(1) NOT NULL DEFAULT 0,
  failed_attempts INT NOT NULL DEFAULT 0,
  locked_until    DATETIME NULL,
  last_login      DATETIME NULL,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_user_role FOREIGN KEY (role_id) REFERENCES roles(id)
);

CREATE INDEX idx_users_email  ON users(email);
CREATE INDEX idx_users_status ON users(status);

-- ─── FACE TEMPLATES ───────────────────────────────────
CREATE TABLE face_templates (
  id              CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  user_id         CHAR(36) NOT NULL UNIQUE,
  embedding_enc   LONGBLOB NOT NULL,
  encryption_iv   VARBINARY(32) NOT NULL,
  image_count     INT NOT NULL DEFAULT 0,
  quality_score   FLOAT NULL,
  model_version   VARCHAR(50) NOT NULL DEFAULT 'insightface-0.7',
  enrolled_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_template_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ─── VERIFICATION HISTORY ─────────────────────────────
CREATE TABLE verification_history (
  id               CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  user_id          CHAR(36) NOT NULL,
  result           ENUM('MATCH','NO_MATCH','ERROR') NOT NULL,
  similarity_score FLOAT NOT NULL,
  threshold_used   FLOAT NOT NULL DEFAULT 0.65,
  processing_ms    INT NULL,
  ip_address       VARCHAR(45) NULL,
  user_agent       TEXT NULL,
  device_info      JSON NULL,
  error_message    TEXT NULL,
  created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_verif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_verif_user_id ON verification_history(user_id);
CREATE INDEX idx_verif_created ON verification_history(created_at DESC);
CREATE INDEX idx_verif_result  ON verification_history(result);

-- ─── SESSIONS ─────────────────────────────────────────
CREATE TABLE sessions (
  id            CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  user_id       CHAR(36) NOT NULL,
  refresh_token VARCHAR(512) NOT NULL UNIQUE,
  expires_at    DATETIME NOT NULL,
  is_revoked    TINYINT(1) NOT NULL DEFAULT 0,
  ip_address    VARCHAR(45) NULL,
  user_agent    TEXT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_session_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_sessions_user  ON sessions(user_id);
CREATE INDEX idx_sessions_token ON sessions(refresh_token(255));

-- ─── AUDIT LOG ────────────────────────────────────────
CREATE TABLE audit_log (
  id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  event_type  VARCHAR(100) NOT NULL,
  actor_id    CHAR(36) NULL,
  target_id   CHAR(36) NULL,
  ip_address  VARCHAR(45) NULL,
  user_agent  TEXT NULL,
  metadata    JSON NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_actor   ON audit_log(actor_id);
CREATE INDEX idx_audit_event   ON audit_log(event_type);
CREATE INDEX idx_audit_created ON audit_log(created_at DESC);

-- ─── SEED DATA ────────────────────────────────────────
INSERT INTO roles (name, description) VALUES
  ('USER',       'Standard application user'),
  ('ADMIN',      'System administrator'),
  ('SUPERVISOR', 'Read-only supervisor');