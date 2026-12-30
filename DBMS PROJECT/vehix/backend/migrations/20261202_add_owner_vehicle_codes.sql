ALTER TABLE owners ADD COLUMN owner_code VARCHAR(20);
CREATE UNIQUE INDEX uq_owners_owner_code ON owners (owner_code);
ALTER TABLE vehicles ADD COLUMN vehicle_code VARCHAR(20);
CREATE UNIQUE INDEX uq_vehicles_vehicle_code ON vehicles (vehicle_code);
