ALTER TABLE service_records ADD COLUMN service_code VARCHAR(20);
CREATE UNIQUE INDEX uq_service_records_service_code ON service_records (service_code);
ALTER TABLE inspection_outcomes ADD COLUMN is_synthetic BOOLEAN NOT NULL DEFAULT 0;
