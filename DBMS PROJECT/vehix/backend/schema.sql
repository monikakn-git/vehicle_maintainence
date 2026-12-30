-- ==============================================================================
-- VEHIX — Vehicle Intelligence & Predictive Maintenance Platform
-- Relational MySQL Database DDL Schema (3NF Normalized)
-- Database Engine: MySQL 8.0+ / MariaDB 10.5+ (InnoDB, utf8mb4)
-- ==============================================================================

CREATE DATABASE IF NOT EXISTS `vehix` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `vehix`;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS `audit_logs`;
DROP TABLE IF EXISTS `assistant_chat_turns`;
DROP TABLE IF EXISTS `alerts`;
DROP TABLE IF EXISTS `vehicle_documents`;
DROP TABLE IF EXISTS `stock_movements`;
DROP TABLE IF EXISTS `part_inventory`;
DROP TABLE IF EXISTS `part_suppliers`;
DROP TABLE IF EXISTS `suppliers`;
DROP TABLE IF EXISTS `inspection_outcomes`;
DROP TABLE IF EXISTS `failure_predictions`;
DROP TABLE IF EXISTS `maintenance_schedules`;
DROP TABLE IF EXISTS `vehicle_usage`;
DROP TABLE IF EXISTS `part_replacements`;
DROP TABLE IF EXISTS `maintenance_records`;
DROP TABLE IF EXISTS `service_records`;
DROP TABLE IF EXISTS `mechanic_skills`;
DROP TABLE IF EXISTS `mechanics`;
DROP TABLE IF EXISTS `service_centers`;
DROP TABLE IF EXISTS `vehicle_components`;
DROP TABLE IF EXISTS `spare_parts`;
DROP TABLE IF EXISTS `components`;
DROP TABLE IF EXISTS `vehicles`;
DROP TABLE IF EXISTS `owners`;
DROP TABLE IF EXISTS `users`;
DROP TABLE IF EXISTS `workload_summaries`;
SET FOREIGN_KEY_CHECKS = 1;

-- ------------------------------------------------------------------------------
-- 1. Users & Multi-Tenant Authentication
-- ------------------------------------------------------------------------------
CREATE TABLE `users` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(80) NOT NULL UNIQUE,
    `email` VARCHAR(120) NOT NULL UNIQUE,
    `password_hash` VARCHAR(256) NOT NULL,
    `full_name` VARCHAR(150) NOT NULL,
    `role` ENUM('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'INVENTORY_MANAGER', 'VEHICLE_OWNER') NOT NULL DEFAULT 'VEHICLE_OWNER',
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `phone` VARCHAR(20) NULL,
    `avatar_url` VARCHAR(500) NULL,
    `last_login` DATETIME NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_users_role` (`role`),
    INDEX `idx_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 2. Vehicle Owners (Corporate Fleet / Individual)
-- ------------------------------------------------------------------------------
CREATE TABLE `owners` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `user_id` BIGINT NULL,
    `name` VARCHAR(150) NOT NULL,
    `email` VARCHAR(120) NULL,
    `phone` VARCHAR(20) NULL,
    `address` TEXT NULL,
    `city` VARCHAR(100) NULL,
    `state` VARCHAR(100) NULL,
    `pincode` VARCHAR(20) NULL,
    `owner_type` ENUM('INDIVIDUAL', 'CORPORATE', 'FLEET') NOT NULL DEFAULT 'INDIVIDUAL',
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_owners_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL,
    INDEX `idx_owners_type` (`owner_type`),
    INDEX `idx_owners_city` (`city`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 3. Regional Service Centers (Hubs & Garages)
-- ------------------------------------------------------------------------------
CREATE TABLE `service_centers` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(150) NOT NULL,
    `code` VARCHAR(20) NOT NULL UNIQUE,
    `address` TEXT NULL,
    `city` VARCHAR(100) NULL,
    `state` VARCHAR(100) NULL,
    `phone` VARCHAR(20) NULL,
    `email` VARCHAR(120) NULL,
    `capacity` INT NOT NULL DEFAULT 10,
    `operating_hours` VARCHAR(100) NULL,
    `manager_name` VARCHAR(150) NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `specializations` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_centers_city` (`city`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 4. Mechanics & Technicians
-- ------------------------------------------------------------------------------
CREATE TABLE `mechanics` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `employee_id` VARCHAR(30) NOT NULL UNIQUE,
    `name` VARCHAR(150) NOT NULL,
    `email` VARCHAR(120) NULL,
    `phone` VARCHAR(20) NULL,
    `service_center_id` BIGINT NULL,
    `specialization` VARCHAR(200) NULL,
    `experience_years` INT NOT NULL DEFAULT 0,
    `status` ENUM('AVAILABLE', 'BUSY', 'ON_LEAVE', 'INACTIVE') NOT NULL DEFAULT 'AVAILABLE',
    `shift` ENUM('MORNING', 'AFTERNOON', 'EVENING', 'NIGHT') NOT NULL DEFAULT 'MORNING',
    `max_jobs_per_day` INT NOT NULL DEFAULT 4,
    `hourly_rate` DECIMAL(8, 2) NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_mechanics_center` FOREIGN KEY (`service_center_id`) REFERENCES `service_centers` (`id`) ON DELETE SET NULL,
    INDEX `idx_mechanics_status` (`status`),
    INDEX `idx_mechanics_center` (`service_center_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 5. Subsystem Components Catalog
-- ------------------------------------------------------------------------------
CREATE TABLE `components` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(150) NOT NULL,
    `category` ENUM('ENGINE', 'TRANSMISSION', 'BRAKES', 'ELECTRICAL', 'SUSPENSION', 'COOLING', 'EXHAUST', 'FUEL', 'STEERING', 'BODY', 'TYRES', 'OTHER') NOT NULL,
    `compatible_types` VARCHAR(500) NULL,
    `service_interval_km` INT NULL,
    `service_interval_days` INT NULL,
    `typical_lifespan_km` INT NULL,
    `typical_lifespan_days` INT NULL,
    `criticality` ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM',
    `notes` TEXT NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_components_category` (`category`),
    INDEX `idx_components_criticality` (`criticality`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 6. Vehicles Registry
-- ------------------------------------------------------------------------------
CREATE TABLE `vehicles` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `registration_number` VARCHAR(20) NOT NULL UNIQUE,
    `vin` VARCHAR(50) NOT NULL UNIQUE,
    `make` VARCHAR(80) NOT NULL,
    `model` VARCHAR(100) NOT NULL,
    `year` INT NOT NULL,
    `vehicle_type` ENUM('TRUCK', 'BUS', 'VAN', 'CAR', 'SUV', 'MOTORCYCLE', 'HEAVY_EQUIPMENT', 'OTHER') NOT NULL DEFAULT 'TRUCK',
    `fuel_type` ENUM('DIESEL', 'PETROL', 'ELECTRIC', 'HYBRID', 'CNG', 'LPG', 'HYDROGEN') NOT NULL DEFAULT 'DIESEL',
    `color` VARCHAR(50) NULL,
    `transmission` ENUM('MANUAL', 'AUTOMATIC', 'AMT', 'CVT') NOT NULL DEFAULT 'MANUAL',
    `owner_id` BIGINT NOT NULL,
    `service_center_id` BIGINT NULL,
    `registration_date` DATE NULL,
    `current_odometer` INT NOT NULL DEFAULT 0,
    `status` ENUM('ACTIVE', 'IN_SERVICE', 'MAINTENANCE_DUE', 'OUT_OF_SERVICE', 'RETIRED') NOT NULL DEFAULT 'ACTIVE',
    `notes` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_vehicles_owner` FOREIGN KEY (`owner_id`) REFERENCES `owners` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_vehicles_center` FOREIGN KEY (`service_center_id`) REFERENCES `service_centers` (`id`) ON DELETE SET NULL,
    INDEX `idx_vehicles_reg` (`registration_number`),
    INDEX `idx_vehicles_vin` (`vin`),
    INDEX `idx_vehicles_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Junction: vehicle_components
CREATE TABLE `vehicle_components` (
    `vehicle_id` BIGINT NOT NULL,
    `component_id` BIGINT NOT NULL,
    `installed_date` DATE NULL,
    `mileage_at_install` INT NULL,
    PRIMARY KEY (`vehicle_id`, `component_id`),
    CONSTRAINT `fk_vc_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_vc_component` FOREIGN KEY (`component_id`) REFERENCES `components` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 7. Spare Parts Catalog
-- ------------------------------------------------------------------------------
CREATE TABLE `spare_parts` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `part_number` VARCHAR(50) NOT NULL UNIQUE,
    `name` VARCHAR(200) NOT NULL,
    `category` ENUM('ENGINE', 'TRANSMISSION', 'BRAKES', 'ELECTRICAL', 'SUSPENSION', 'COOLING', 'EXHAUST', 'FUEL', 'STEERING', 'BODY', 'TYRES', 'FILTERS', 'FLUIDS', 'BELTS', 'OTHER') NOT NULL,
    `description` TEXT NULL,
    `unit` VARCHAR(20) NOT NULL DEFAULT 'piece',
    `unit_cost` DECIMAL(12, 2) NOT NULL,
    `reorder_threshold` INT NOT NULL DEFAULT 5,
    `compatible_components` VARCHAR(500) NULL,
    `compatible_vehicles` VARCHAR(500) NULL,
    `brand` VARCHAR(100) NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_parts_number` (`part_number`),
    INDEX `idx_parts_category` (`category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 8. Suppliers
-- ------------------------------------------------------------------------------
CREATE TABLE `suppliers` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(200) NOT NULL,
    `code` VARCHAR(30) NOT NULL UNIQUE,
    `contact_person` VARCHAR(150) NULL,
    `email` VARCHAR(120) NULL,
    `phone` VARCHAR(20) NULL,
    `address` TEXT NULL,
    `city` VARCHAR(100) NULL,
    `state` VARCHAR(100) NULL,
    `gstin` VARCHAR(20) NULL,
    `payment_terms` VARCHAR(100) NULL,
    `lead_time_days` INT NOT NULL DEFAULT 7,
    `rating` DECIMAL(3, 1) NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `notes` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_suppliers_code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Junction: part_suppliers
CREATE TABLE `part_suppliers` (
    `spare_part_id` BIGINT NOT NULL,
    `supplier_id` BIGINT NOT NULL,
    `unit_cost` DECIMAL(12, 2) NULL,
    `lead_days` INT NULL,
    PRIMARY KEY (`spare_part_id`, `supplier_id`),
    CONSTRAINT `fk_ps_part` FOREIGN KEY (`spare_part_id`) REFERENCES `spare_parts` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_ps_supplier` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 9. Part Inventory by Service Center
-- ------------------------------------------------------------------------------
CREATE TABLE `part_inventory` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `spare_part_id` BIGINT NOT NULL,
    `service_center_id` BIGINT NOT NULL,
    `quantity` INT NOT NULL DEFAULT 0,
    `reserved_quantity` INT NOT NULL DEFAULT 0,
    `bin_location` VARCHAR(50) NULL,
    `last_restocked` DATETIME NULL,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `uq_part_location` UNIQUE (`spare_part_id`, `service_center_id`),
    CONSTRAINT `ck_inv_quantity_positive` CHECK (`quantity` >= 0),
    CONSTRAINT `fk_inv_part` FOREIGN KEY (`spare_part_id`) REFERENCES `spare_parts` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_inv_center` FOREIGN KEY (`service_center_id`) REFERENCES `service_centers` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 10. Stock Movements (Receipts, Issues, Adjustments)
-- ------------------------------------------------------------------------------
CREATE TABLE `stock_movements` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `spare_part_id` BIGINT NOT NULL,
    `service_center_id` BIGINT NOT NULL,
    `movement_type` ENUM('RECEIVED', 'ISSUED', 'RETURNED', 'DAMAGED', 'ADJUSTED', 'TRANSFERRED') NOT NULL,
    `quantity` INT NOT NULL,
    `unit_cost` DECIMAL(10, 2) NULL,
    `reference_id` BIGINT NULL,
    `reference_type` VARCHAR(50) NULL,
    `reason` TEXT NULL,
    `performed_by` VARCHAR(150) NULL,
    `batch_number` VARCHAR(50) NULL,
    `movement_date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_sm_part` FOREIGN KEY (`spare_part_id`) REFERENCES `spare_parts` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_sm_center` FOREIGN KEY (`service_center_id`) REFERENCES `service_centers` (`id`) ON DELETE RESTRICT,
    INDEX `idx_sm_date` (`movement_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 11. Service Records & Work Orders
-- ------------------------------------------------------------------------------
CREATE TABLE `service_records` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NOT NULL,
    `service_center_id` BIGINT NULL,
    `mechanic_id` BIGINT NULL,
    `service_type` ENUM('ROUTINE', 'REPAIR', 'INSPECTION', 'EMERGENCY', 'PREVENTIVE', 'WARRANTY', 'RECALL') NOT NULL,
    `reported_problem` TEXT NULL,
    `inspection_findings` TEXT NULL,
    `work_performed` TEXT NULL,
    `start_date` DATETIME NOT NULL,
    `completion_date` DATETIME NULL,
    `odometer_reading` INT NOT NULL,
    `labor_cost` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    `parts_cost` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    `other_charges` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    `total_cost` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    `status` ENUM('SCHEDULED', 'IN_PROGRESS', 'WAITING_PARTS', 'COMPLETED', 'CANCELLED') NOT NULL DEFAULT 'SCHEDULED',
    `next_service_date` DATE NULL,
    `next_service_km` INT NULL,
    `notes` TEXT NULL,
    `invoice_number` VARCHAR(50) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_sr_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_sr_center` FOREIGN KEY (`service_center_id`) REFERENCES `service_centers` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_sr_mechanic` FOREIGN KEY (`mechanic_id`) REFERENCES `mechanics` (`id`) ON DELETE SET NULL,
    INDEX `idx_sr_status` (`status`),
    INDEX `idx_sr_vehicle` (`vehicle_id`),
    INDEX `idx_sr_start_date` (`start_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 12. Maintenance Records (Completed Routine Records)
-- ------------------------------------------------------------------------------
CREATE TABLE `maintenance_records` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NOT NULL,
    `service_record_id` BIGINT NULL,
    `maintenance_type` VARCHAR(100) NOT NULL,
    `description` TEXT NULL,
    `performed_date` DATE NOT NULL,
    `odometer_at_service` INT NOT NULL,
    `next_due_date` DATE NULL,
    `next_due_km` INT NULL,
    `cost` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    `performed_by` VARCHAR(150) NULL,
    `status` ENUM('COMPLETED', 'SKIPPED', 'OVERDUE') NOT NULL DEFAULT 'COMPLETED',
    `notes` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_mr_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_mr_sr` FOREIGN KEY (`service_record_id`) REFERENCES `service_records` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 13. Part Replacements (Parts used during repairs)
-- ------------------------------------------------------------------------------
CREATE TABLE `part_replacements` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NOT NULL,
    `component_id` BIGINT NULL,
    `spare_part_id` BIGINT NOT NULL,
    `service_record_id` BIGINT NULL,
    `mechanic_id` BIGINT NULL,
    `replacement_date` DATE NOT NULL,
    `odometer_reading` INT NULL,
    `quantity` INT NOT NULL DEFAULT 1,
    `unit_cost` DECIMAL(10, 2) NOT NULL,
    `total_cost` DECIMAL(10, 2) NOT NULL,
    `reason` ENUM('ROUTINE', 'PREVENTIVE', 'FAILURE', 'DAMAGE', 'WEAR', 'RECALL', 'UPGRADE') NOT NULL DEFAULT 'ROUTINE',
    `warranty_months` INT NULL,
    `warranty_expiry` DATE NULL,
    `notes` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_pr_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_pr_comp` FOREIGN KEY (`component_id`) REFERENCES `components` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_pr_part` FOREIGN KEY (`spare_part_id`) REFERENCES `spare_parts` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_pr_sr` FOREIGN KEY (`service_record_id`) REFERENCES `service_records` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_pr_mech` FOREIGN KEY (`mechanic_id`) REFERENCES `mechanics` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 14. Vehicle Usage & Daily Telemetry
-- ------------------------------------------------------------------------------
CREATE TABLE `vehicle_usage` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NOT NULL,
    `recorded_date` DATE NOT NULL,
    `odometer_reading` INT NOT NULL,
    `distance_traveled` INT NULL,
    `engine_hours` DECIMAL(8, 1) NULL,
    `usage_category` ENUM('CITY', 'HIGHWAY', 'OFF_ROAD', 'MIXED', 'IDLE') NOT NULL DEFAULT 'MIXED',
    `fuel_consumed` DECIMAL(8, 2) NULL,
    `notes` VARCHAR(500) NULL,
    `recorded_by` VARCHAR(100) NULL,
    `is_correction` BOOLEAN NOT NULL DEFAULT FALSE,
    `correction_reason` VARCHAR(500) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `uq_vehicle_usage_date` UNIQUE (`vehicle_id`, `recorded_date`),
    CONSTRAINT `fk_usage_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    INDEX `idx_usage_date` (`recorded_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 15. Maintenance Schedules (Preventive Routine Tasks)
-- ------------------------------------------------------------------------------
CREATE TABLE `maintenance_schedules` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NOT NULL,
    `component_id` BIGINT NULL,
    `service_center_id` BIGINT NULL,
    `mechanic_id` BIGINT NULL,
    `task_name` VARCHAR(200) NOT NULL,
    `description` TEXT NULL,
    `due_date` DATE NULL,
    `due_km` INT NULL,
    `estimated_duration_hours` DECIMAL(4, 1) NULL,
    `priority` ENUM('LOW', 'MEDIUM', 'HIGH', 'URGENT') NOT NULL DEFAULT 'MEDIUM',
    `status` ENUM('PENDING', 'SCHEDULED', 'IN_PROGRESS', 'COMPLETED', 'OVERDUE', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
    `completion_date` DATE NULL,
    `completion_notes` TEXT NULL,
    `recurrence_interval_days` INT NULL,
    `recurrence_interval_km` INT NULL,
    `is_personalized` BOOLEAN NOT NULL DEFAULT FALSE,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_ms_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_ms_component` FOREIGN KEY (`component_id`) REFERENCES `components` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_ms_center` FOREIGN KEY (`service_center_id`) REFERENCES `service_centers` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_ms_mechanic` FOREIGN KEY (`mechanic_id`) REFERENCES `mechanics` (`id`) ON DELETE SET NULL,
    INDEX `idx_ms_status` (`status`),
    INDEX `idx_ms_due_date` (`due_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 16. Failure Predictions (Predictive Wear Engine)
-- ------------------------------------------------------------------------------
CREATE TABLE `failure_predictions` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NOT NULL,
    `component_id` BIGINT NOT NULL,
    `risk_category` ENUM('LOW', 'MODERATE', 'HIGH', 'CRITICAL') NOT NULL,
    `risk_score` DECIMAL(5, 2) NULL,
    `contributing_factors` TEXT NULL,
    `last_service_date` DATE NULL,
    `last_service_km` INT NULL,
    `km_since_last_service` INT NULL,
    `days_since_last_service` INT NULL,
    `recommended_action` TEXT NULL,
    `suggested_service_window` VARCHAR(200) NULL,
    `data_sufficient` BOOLEAN NOT NULL DEFAULT TRUE,
    `assessment_method` VARCHAR(100) NOT NULL DEFAULT 'RULE_BASED',
    `model_version` VARCHAR(50) NULL,
    `assessed_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `is_current` BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT `fk_fp_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_fp_component` FOREIGN KEY (`component_id`) REFERENCES `components` (`id`) ON DELETE CASCADE,
    INDEX `idx_fp_risk` (`risk_category`),
    INDEX `idx_fp_current` (`is_current`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 17. Inspection Outcomes
-- ------------------------------------------------------------------------------
CREATE TABLE `inspection_outcomes` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `service_record_id` BIGINT NOT NULL,
    `vehicle_id` BIGINT NOT NULL,
    `component_id` BIGINT NULL,
    `inspection_date` DATE NOT NULL,
    `condition` ENUM('GOOD', 'FAIR', 'POOR', 'CRITICAL', 'REPLACED') NOT NULL,
    `finding` TEXT NULL,
    `action_taken` TEXT NULL,
    `follow_up_required` BOOLEAN NOT NULL DEFAULT FALSE,
    `follow_up_by` DATE NULL,
    `inspector` VARCHAR(150) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_io_sr` FOREIGN KEY (`service_record_id`) REFERENCES `service_records` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_io_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_io_component` FOREIGN KEY (`component_id`) REFERENCES `components` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 18. Vehicle Compliance Documents
-- ------------------------------------------------------------------------------
CREATE TABLE `vehicle_documents` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NOT NULL,
    `uploaded_by` BIGINT NULL,
    `document_type` ENUM('RC', 'INSURANCE', 'PUC', 'INVOICE', 'WARRANTY', 'INSPECTION', 'ROAD_TAX', 'FITNESS', 'PERMIT', 'OTHER') NOT NULL,
    `original_filename` VARCHAR(300) NOT NULL,
    `storage_key` VARCHAR(500) NOT NULL UNIQUE,
    `file_data` LONGBLOB NULL,
    `mime_type` VARCHAR(100) NULL,
    `file_size` INT NULL,
    `expiry_date` DATE NULL,
    `document_number` VARCHAR(100) NULL,
    `issuing_authority` VARCHAR(200) NULL,
    `notes` TEXT NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `upload_date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_vd_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_vd_user` FOREIGN KEY (`uploaded_by`) REFERENCES `users` (`id`) ON DELETE SET NULL,
    INDEX `idx_vd_expiry` (`expiry_date`),
    INDEX `idx_vd_type` (`document_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 19. System & Operational Alerts
-- ------------------------------------------------------------------------------
CREATE TABLE `alerts` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `vehicle_id` BIGINT NULL,
    `alert_type` ENUM('MAINTENANCE_DUE', 'MAINTENANCE_OVERDUE', 'HIGH_RISK_COMPONENT', 'LOW_STOCK', 'DOCUMENT_EXPIRING', 'MECHANIC_OVERLOADED', 'SYSTEM_ERROR', 'IMPORT_FAILED', 'CUSTOM') NOT NULL,
    `severity` ENUM('INFO', 'WARNING', 'CRITICAL') NOT NULL DEFAULT 'WARNING',
    `title` VARCHAR(300) NOT NULL,
    `message` TEXT NOT NULL,
    `related_entity_type` VARCHAR(50) NULL,
    `related_entity_id` BIGINT NULL,
    `action_url` VARCHAR(500) NULL,
    `is_read` BOOLEAN NOT NULL DEFAULT FALSE,
    `is_resolved` BOOLEAN NOT NULL DEFAULT FALSE,
    `resolved_at` DATETIME NULL,
    `resolved_by` BIGINT NULL,
    `dedup_key` VARCHAR(200) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_alerts_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_alerts_user` FOREIGN KEY (`resolved_by`) REFERENCES `users` (`id`) ON DELETE SET NULL,
    INDEX `idx_alerts_read` (`is_read`),
    INDEX `idx_alerts_severity` (`severity`),
    INDEX `idx_alerts_dedup` (`dedup_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 20. Audit Logs
-- ------------------------------------------------------------------------------
CREATE TABLE `audit_logs` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `user_id` BIGINT NULL,
    `action` VARCHAR(100) NOT NULL,
    `entity_type` VARCHAR(50) NULL,
    `entity_id` BIGINT NULL,
    `old_values` TEXT NULL,
    `new_values` TEXT NULL,
    `description` TEXT NULL,
    `ip_address` VARCHAR(45) NULL,
    `user_agent` VARCHAR(500) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_audit_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL,
    INDEX `idx_audit_action` (`action`),
    INDEX `idx_audit_created` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 21. Workload Summaries
-- ------------------------------------------------------------------------------
CREATE TABLE `workload_summaries` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `service_center_id` BIGINT NOT NULL,
    `mechanic_id` BIGINT NULL,
    `summary_date` DATE NOT NULL,
    `total_jobs` INT NOT NULL DEFAULT 0,
    `completed_jobs` INT NOT NULL DEFAULT 0,
    `in_progress_jobs` INT NOT NULL DEFAULT 0,
    `overdue_jobs` INT NOT NULL DEFAULT 0,
    `total_hours` DECIMAL(6, 1) NOT NULL DEFAULT 0.0,
    `utilization_pct` DECIMAL(5, 2) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `uq_workload_summary` UNIQUE (`service_center_id`, `mechanic_id`, `summary_date`),
    CONSTRAINT `fk_ws_center` FOREIGN KEY (`service_center_id`) REFERENCES `service_centers` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_ws_mechanic` FOREIGN KEY (`mechanic_id`) REFERENCES `mechanics` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 22. Per-user Vehicle Assistant Chat History
-- ------------------------------------------------------------------------------
CREATE TABLE `assistant_chat_turns` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `user_id` BIGINT NOT NULL,
    `vehicle_id` BIGINT NOT NULL,
    `question` TEXT NOT NULL,
    `answer` JSON NULL,
    `sources` JSON NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_assistant_chat_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_assistant_chat_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`id`) ON DELETE CASCADE,
    INDEX `idx_assistant_chat_user_vehicle_created` (`user_id`, `vehicle_id`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ==============================================================================
-- DATABASE VIEWS (Analytical & Operational Reporting)
-- ==============================================================================

-- View 1: Fleet Telemetry & Health Status
CREATE OR REPLACE VIEW `vw_fleet_telemetry_status` AS
SELECT 
    v.id AS vehicle_id,
    v.registration_number,
    v.make,
    v.model,
    v.fuel_type,
    v.current_odometer,
    v.status,
    o.name AS owner_name,
    sc.name AS service_center_name,
    COUNT(DISTINCT sr.id) AS lifetime_service_count,
    COALESCE(SUM(sr.total_cost), 0) AS lifetime_maintenance_cost,
    MAX(fp.risk_score) AS highest_component_risk
FROM `vehicles` v
LEFT JOIN `owners` o ON v.owner_id = o.id
LEFT JOIN `service_centers` sc ON v.service_center_id = sc.id
LEFT JOIN `service_records` sr ON v.id = sr.vehicle_id AND sr.status = 'COMPLETED'
LEFT JOIN `failure_predictions` fp ON v.id = fp.vehicle_id AND fp.is_current = TRUE
GROUP BY v.id, v.registration_number, v.make, v.model, v.fuel_type, v.current_odometer, v.status, o.name, sc.name;

-- View 2: Low Stock & Reorder Triggers
CREATE OR REPLACE VIEW `vw_low_stock_reorder_matrix` AS
SELECT 
    pi.id AS inventory_id,
    sp.part_number,
    sp.name AS part_name,
    sp.category,
    sp.unit_cost,
    sp.reorder_threshold,
    pi.quantity AS current_stock,
    pi.reserved_quantity,
    sc.name AS service_center_name,
    sc.city,
    (sp.reorder_threshold - pi.quantity) AS deficit_units,
    ROUND((sp.reorder_threshold - pi.quantity) * sp.unit_cost, 2) AS estimated_reorder_cost
FROM `part_inventory` pi
JOIN `spare_parts` sp ON pi.spare_part_id = sp.id
JOIN `service_centers` sc ON pi.service_center_id = sc.id
WHERE pi.quantity <= sp.reorder_threshold;

-- View 3: Overdue Preventive Maintenance Schedules
CREATE OR REPLACE VIEW `vw_overdue_preventive_maintenance` AS
SELECT 
    ms.id AS schedule_id,
    v.registration_number,
    v.make,
    v.model,
    v.current_odometer,
    c.name AS component_name,
    ms.task_name,
    ms.due_date,
    ms.due_km,
    ms.priority,
    DATEDIFF(CURRENT_DATE, ms.due_date) AS days_overdue,
    (v.current_odometer - ms.due_km) AS km_overdue
FROM `maintenance_schedules` ms
JOIN `vehicles` v ON ms.vehicle_id = v.id
LEFT JOIN `components` c ON ms.component_id = c.id
WHERE ms.status = 'OVERDUE' OR (ms.status IN ('PENDING', 'SCHEDULED') AND (ms.due_date < CURRENT_DATE OR v.current_odometer > ms.due_km));

-- View 4: Mechanic Monthly Productivity
CREATE OR REPLACE VIEW `vw_mechanic_productivity` AS
SELECT 
    m.id AS mechanic_id,
    m.name AS mechanic_name,
    m.employee_id,
    m.specialization,
    sc.name AS service_center_name,
    COUNT(sr.id) AS total_jobs_assigned,
    SUM(CASE WHEN sr.status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_jobs,
    SUM(CASE WHEN sr.status = 'IN_PROGRESS' THEN 1 ELSE 0 END) AS in_progress_jobs,
    COALESCE(SUM(sr.labor_cost), 0) AS total_labor_generated
FROM `mechanics` m
LEFT JOIN `service_centers` sc ON m.service_center_id = sc.id
LEFT JOIN `service_records` sr ON m.id = sr.mechanic_id
GROUP BY m.id, m.name, m.employee_id, m.specialization, sc.name;


-- ==============================================================================
-- DATABASE TRIGGERS (Automated Business Logic)
-- ==============================================================================

DELIMITER $$

-- Trigger 1: Automatic Stock Inventory Update on Movement
CREATE TRIGGER `trg_after_stock_movement_insert`
AFTER INSERT ON `stock_movements`
FOR EACH ROW
BEGIN
    IF NEW.movement_type = 'RECEIVED' OR NEW.movement_type = 'RETURNED' THEN
        UPDATE `part_inventory`
        SET `quantity` = `quantity` + NEW.quantity,
            `last_restocked` = NOW(),
            `updated_at` = NOW()
        WHERE `spare_part_id` = NEW.spare_part_id 
          AND `service_center_id` = NEW.service_center_id;
    ELSEIF NEW.movement_type = 'ISSUED' OR NEW.movement_type = 'DAMAGED' THEN
        UPDATE `part_inventory`
        SET `quantity` = GREATEST(0, `quantity` - NEW.quantity),
            `updated_at` = NOW()
        WHERE `spare_part_id` = NEW.spare_part_id 
          AND `service_center_id` = NEW.service_center_id;
    END IF;
END$$

-- Trigger 2: Automatic Alert Generation on Critical Failure Prediction
CREATE TRIGGER `trg_alert_on_critical_prediction`
AFTER INSERT ON `failure_predictions`
FOR EACH ROW
BEGIN
    IF NEW.risk_category = 'CRITICAL' THEN
        INSERT INTO `alerts` (
            `vehicle_id`, 
            `alert_type`, 
            `severity`, 
            `title`, 
            `message`, 
            `related_entity_type`, 
            `related_entity_id`, 
            `action_url`, 
            `dedup_key`
        ) VALUES (
            NEW.vehicle_id,
            'HIGH_RISK_COMPONENT',
            'CRITICAL',
            CONCAT('Critical Risk Detected on Component #', NEW.component_id),
            COALESCE(NEW.recommended_action, 'Immediate mechanical inspection recommended due to elevated wear parameters.'),
            'FailurePrediction',
            NEW.id,
            '/predictions',
            CONCAT('CRIT_PRED_V', NEW.vehicle_id, '_C', NEW.component_id, '_', DATE(NOW()))
        );
    END IF;
END$$

-- Trigger 3: Vehicle Odometer Update from Daily Telemetry
CREATE TRIGGER `trg_after_usage_insert_update_odometer`
AFTER INSERT ON `vehicle_usage`
FOR EACH ROW
BEGIN
    UPDATE `vehicles`
    SET `current_odometer` = GREATEST(`current_odometer`, NEW.odometer_reading),
        `updated_at` = NOW()
    WHERE `id` = NEW.vehicle_id;
END$$

-- Trigger 4: Audit Logging on Vehicle Status Change
CREATE TRIGGER `trg_audit_vehicle_status_change`
AFTER UPDATE ON `vehicles`
FOR EACH ROW
BEGIN
    IF OLD.status != NEW.status THEN
        INSERT INTO `audit_logs` (
            `action`,
            `entity_type`,
            `entity_id`,
            `old_values`,
            `new_values`,
            `description`
        ) VALUES (
            'VEHICLE_STATUS_CHANGE',
            'Vehicle',
            NEW.id,
            CONCAT('{"status":"', OLD.status, '"}'),
            CONCAT('{"status":"', NEW.status, '"}'),
            CONCAT('Status updated from ', OLD.status, ' to ', NEW.status)
        );
    END IF;
END$$

-- ==============================================================================
-- STORED PROCEDURES (Complex Operations & Workflows)
-- ==============================================================================

-- Stored Procedure 1: Complete Service Ticket Workflow
CREATE PROCEDURE `sp_complete_service_ticket`(
    IN p_service_record_id BIGINT,
    IN p_work_performed TEXT,
    IN p_labor_cost DECIMAL(10, 2),
    IN p_parts_cost DECIMAL(10, 2),
    IN p_other_charges DECIMAL(10, 2),
    IN p_invoice_number VARCHAR(50)
)
BEGIN
    DECLARE v_vehicle_id BIGINT;
    DECLARE v_total_cost DECIMAL(10, 2);

    SET v_total_cost = COALESCE(p_labor_cost, 0) + COALESCE(p_parts_cost, 0) + COALESCE(p_other_charges, 0);

    SELECT `vehicle_id` INTO v_vehicle_id FROM `service_records` WHERE `id` = p_service_record_id;

    UPDATE `service_records`
    SET `work_performed` = p_work_performed,
        `labor_cost` = p_labor_cost,
        `parts_cost` = p_parts_cost,
        `other_charges` = p_other_charges,
        `total_cost` = v_total_cost,
        `invoice_number` = p_invoice_number,
        `status` = 'COMPLETED',
        `completion_date` = NOW(),
        `updated_at` = NOW()
    WHERE `id` = p_service_record_id;

    -- Return vehicle to ACTIVE status
    IF v_vehicle_id IS NOT NULL THEN
        UPDATE `vehicles`
        SET `status` = 'ACTIVE',
            `updated_at` = NOW()
        WHERE `id` = v_vehicle_id;
    END IF;
END$$

-- Stored Procedure 2: Log Part Receipt & Update Average Cost
CREATE PROCEDURE `sp_receive_stock_batch`(
    IN p_spare_part_id BIGINT,
    IN p_service_center_id BIGINT,
    IN p_quantity INT,
    IN p_unit_cost DECIMAL(10, 2),
    IN p_batch_number VARCHAR(50),
    IN p_performed_by VARCHAR(150)
)
BEGIN
    -- Insert movement (trigger will automatically increase part_inventory quantity)
    INSERT INTO `stock_movements` (
        `spare_part_id`,
        `service_center_id`,
        `movement_type`,
        `quantity`,
        `unit_cost`,
        `batch_number`,
        `performed_by`,
        `reason`,
        `movement_date`
    ) VALUES (
        p_spare_part_id,
        p_service_center_id,
        'RECEIVED',
        p_quantity,
        p_unit_cost,
        p_batch_number,
        p_performed_by,
        'Stock batch replenishment',
        NOW()
    );
END$$

DELIMITER ;
