-- =========================================================
-- Campus Placement Portal — Initial MySQL bootstrap script
-- Run once as a MySQL admin (e.g. root) before starting the app:
--   mysql -u root -p < create_db.sql
-- =========================================================

CREATE DATABASE IF NOT EXISTS campus_placement_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE DATABASE IF NOT EXISTS campus_placement_test_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'placement_user'@'localhost' IDENTIFIED BY 'change-this-password';

GRANT ALL PRIVILEGES ON campus_placement_db.* TO 'placement_user'@'localhost';
GRANT ALL PRIVILEGES ON campus_placement_test_db.* TO 'placement_user'@'localhost';

FLUSH PRIVILEGES;
