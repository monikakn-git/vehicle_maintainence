# VEHIX — Relational Database Schema & Data Dictionary
**DBMS**: MySQL 8.0+ / MariaDB 10.5+ (Engine: InnoDB, Character Set: utf8mb4)  
**Normalization**: 3rd Normal Form (3NF)  
**Schema File**: [`backend/schema.sql`](file:///c:/Users/hp/OneDrive/Desktop/DBMS%20PROJECT/vehix/backend/schema.sql)  

---

## 1. Relational Tables Catalog

### 1.1 `users` (System Users & Authentication)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Unique user identifier |
| `username` | VARCHAR(80) | NOT NULL, UNIQUE, INDEX | Unique login username |
| `email` | VARCHAR(120) | NOT NULL, UNIQUE, INDEX | Email address |
| `password_hash` | VARCHAR(256) | NOT NULL | Salted password hash (`scrypt`) |
| `full_name` | VARCHAR(150) | NOT NULL | Human-readable user name |
| `role` | ENUM | NOT NULL, DEFAULT 'VEHICLE_OWNER' | Role (`ADMIN`, `FLEET_MANAGER`, `SERVICE_MANAGER`, `MECHANIC`, `INVENTORY_MANAGER`, `VEHICLE_OWNER`) |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | Soft-delete / active status |
| `phone` | VARCHAR(20) | NULL | Contact phone number |
| `avatar_url` | VARCHAR(500) | NULL | Profile image link |
| `last_login` | DATETIME | NULL | Timestamp of last session |
| `created_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Audit creation timestamp |
| `updated_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Audit modification timestamp |

---

### 1.2 `owners` (Corporate & Individual Fleet Owners)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Unique owner ID |
| `user_id` | BIGINT | FOREIGN KEY -> `users.id` (ON DELETE SET NULL) | Optional linked system user account |
| `name` | VARCHAR(150) | NOT NULL, INDEX | Fleet operator name |
| `email` | VARCHAR(120) | NULL | Contact email |
| `phone` | VARCHAR(20) | NULL | Phone number |
| `address` | TEXT | NULL | Registered address |
| `city` | VARCHAR(100) | NULL | City |
| `state` | VARCHAR(100) | NULL | State |
| `pincode` | VARCHAR(20) | NULL | Postal / ZIP code |
| `owner_type` | ENUM | NOT NULL, DEFAULT 'INDIVIDUAL' | Type (`INDIVIDUAL`, `CORPORATE`, `FLEET`) |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | Active flag |

---

### 1.3 `service_centers` (Regional Maintenance Hubs)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Service Center ID |
| `name` | VARCHAR(150) | NOT NULL | Hub name (e.g. Metro Central Fleet Hub) |
| `code` | VARCHAR(20) | NOT NULL, UNIQUE | Center code (e.g. `SC-MUM-01`) |
| `address` | TEXT | NULL | Street address |
| `city` | VARCHAR(100) | NULL | City |
| `state` | VARCHAR(100) | NULL | State |
| `phone` | VARCHAR(20) | NULL | Dispatch phone |
| `email` | VARCHAR(120) | NULL | Hub email |
| `capacity` | INT | NOT NULL, DEFAULT 10 | Max bays / simultaneous service slots |
| `operating_hours`| VARCHAR(100) | NULL | Operating window |
| `manager_name` | VARCHAR(150) | NULL | Center Manager |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | Operating status |
| `specializations`| TEXT | NULL | Comma-separated technical capabilities |

---

### 1.4 `mechanics` (Technicians & Specialists)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Mechanic ID |
| `employee_id` | VARCHAR(30) | NOT NULL, UNIQUE | Employee number (e.g. `MEC-001`) |
| `name` | VARCHAR(150) | NOT NULL | Technician name |
| `email` | VARCHAR(120) | NULL | Email |
| `phone` | VARCHAR(20) | NULL | Contact number |
| `service_center_id`| BIGINT | FOREIGN KEY -> `service_centers.id` | Assigned workshop hub |
| `specialization`| VARCHAR(200) | NULL | Area of expertise (Powertrain, Brakes, EV) |
| `experience_years`| INT | NOT NULL, DEFAULT 0 | Years of experience |
| `status` | ENUM | NOT NULL, DEFAULT 'AVAILABLE' | (`AVAILABLE`, `BUSY`, `ON_LEAVE`, `INACTIVE`) |
| `shift` | ENUM | NOT NULL, DEFAULT 'MORNING' | (`MORNING`, `AFTERNOON`, `EVENING`, `NIGHT`) |
| `max_jobs_per_day`| INT | NOT NULL, DEFAULT 4 | Capacity cap |
| `hourly_rate` | DECIMAL(8, 2)| NULL | Billable hourly labor rate |

---

### 1.5 `components` (Vehicle Subsystem Catalog)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Component ID |
| `name` | VARCHAR(150) | NOT NULL | Component name |
| `category` | ENUM | NOT NULL | `ENGINE`, `TRANSMISSION`, `BRAKES`, `ELECTRICAL`, `SUSPENSION`, `COOLING`, `EXHAUST`, `FUEL`, `STEERING`, `BODY`, `TYRES`, `OTHER` |
| `compatible_types`| VARCHAR(500)| NULL | Compatible vehicle types (e.g. `TRUCK,BUS`) |
| `service_interval_km`| INT | NULL | Scheduled service interval in km |
| `service_interval_days`| INT | NULL | Scheduled service interval in calendar days |
| `typical_lifespan_km`| INT | NULL | Typical design life in km |
| `typical_lifespan_days`| INT | NULL | Typical design life in days |
| `criticality` | ENUM | NOT NULL, DEFAULT 'MEDIUM' | Safety tier (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) |

---

### 1.6 `vehicles` (Commercial Fleet Registry)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Vehicle primary key |
| `registration_number`| VARCHAR(20)| NOT NULL, UNIQUE, INDEX | License registration plate |
| `vin` | VARCHAR(50) | NOT NULL, UNIQUE, INDEX | 17-character chassis number |
| `make` | VARCHAR(80) | NOT NULL | Manufacturer (Tata, Ashok Leyland, etc.) |
| `model` | VARCHAR(100) | NOT NULL | Commercial model name |
| `year` | INT | NOT NULL | Manufacturing year |
| `vehicle_type` | ENUM | NOT NULL, DEFAULT 'TRUCK' | `TRUCK`, `BUS`, `VAN`, `CAR`, `SUV`, `OTHER` |
| `fuel_type` | ENUM | NOT NULL, DEFAULT 'DIESEL'| `DIESEL`, `PETROL`, `ELECTRIC`, `CNG`, etc. |
| `transmission` | ENUM | NOT NULL, DEFAULT 'MANUAL'| `MANUAL`, `AUTOMATIC`, `AMT`, `CVT` |
| `owner_id` | BIGINT | FOREIGN KEY -> `owners.id` (RESTRICT) | Fleet owner |
| `service_center_id`| BIGINT | FOREIGN KEY -> `service_centers.id` | Home service base |
| `current_odometer`| INT | NOT NULL, DEFAULT 0 | Cumulative distance traveled in km |
| `status` | ENUM | NOT NULL, DEFAULT 'ACTIVE' | `ACTIVE`, `IN_SERVICE`, `MAINTENANCE_DUE`, `OUT_OF_SERVICE`, `RETIRED` |

---

### 1.7 `spare_parts` (OEM Spare Parts Master)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Spare Part ID |
| `part_number` | VARCHAR(50) | NOT NULL, UNIQUE, INDEX | OEM SKU (e.g. `BRK-PAD-HD01`) |
| `name` | VARCHAR(200) | NOT NULL | Part item name |
| `category` | ENUM | NOT NULL | Category enum |
| `unit` | VARCHAR(20) | NOT NULL, DEFAULT 'piece' | Unit of measurement |
| `unit_cost` | DECIMAL(12,2)| NOT NULL | Standard unit purchase price |
| `reorder_threshold`| INT | NOT NULL, DEFAULT 5 | Minimum inventory trigger level |
| `brand` | VARCHAR(100) | NULL | Brand / OEM manufacturer |

---

### 1.8 `part_inventory` (Real-Time Stock Allocations)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Inventory record ID |
| `spare_part_id`| BIGINT | FOREIGN KEY -> `spare_parts.id` (CASCADE) | Part reference |
| `service_center_id`| BIGINT | FOREIGN KEY -> `service_centers.id` (CASCADE)| Service center |
| `quantity` | INT | NOT NULL, CHECK (`quantity` >= 0) | Physical stock count |
| `reserved_quantity`| INT | NOT NULL, DEFAULT 0 | Reserved for in-progress work orders |
| `bin_location` | VARCHAR(50) | NULL | Warehouse storage bin |
| `last_restocked`| DATETIME | NULL | Timestamp of latest stock receipt |
| *Composite* | UNIQUE | `(spare_part_id, service_center_id)` | Unique location constraint |

---

### 1.9 `stock_movements` (Immutable Inventory Audit Trail)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Movement ID |
| `spare_part_id`| BIGINT | FOREIGN KEY -> `spare_parts.id` | Part SKU |
| `service_center_id`| BIGINT | FOREIGN KEY -> `service_centers.id`| Service center hub |
| `movement_type`| ENUM | NOT NULL | `RECEIVED`, `ISSUED`, `RETURNED`, `DAMAGED`, `ADJUSTED`, `TRANSFERRED` |
| `quantity` | INT | NOT NULL | Movement unit quantity |
| `unit_cost` | DECIMAL(10,2)| NULL | Unit cost at time of movement |
| `batch_number` | VARCHAR(50) | NULL | Lot / batch identifier |
| `movement_date`| DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Event timestamp |

---

### 1.10 `service_records` (Work Orders & Maintenance Tickets)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Work Order ID |
| `vehicle_id` | BIGINT | FOREIGN KEY -> `vehicles.id` (RESTRICT) | Fleet vehicle |
| `service_center_id`| BIGINT | FOREIGN KEY -> `service_centers.id` | Workshop bay |
| `mechanic_id` | BIGINT | FOREIGN KEY -> `mechanics.id` | Assigned lead technician |
| `service_type` | ENUM | NOT NULL | `ROUTINE`, `REPAIR`, `INSPECTION`, `EMERGENCY`, `PREVENTIVE`, `WARRANTY`, `RECALL` |
| `reported_problem`| TEXT | NULL | Driver complaint / intake note |
| `work_performed`| TEXT | NULL | Technical summary of actions |
| `odometer_reading`| INT | NOT NULL | Intake odometer reading |
| `labor_cost` | DECIMAL(10,2)| DEFAULT 0.00 | Total technician labor fee |
| `parts_cost` | DECIMAL(10,2)| DEFAULT 0.00 | Total spare parts invoiced |
| `total_cost` | DECIMAL(10,2)| DEFAULT 0.00 | Invoiced total (Labor + Parts + Other) |
| `status` | ENUM | NOT NULL, DEFAULT 'SCHEDULED' | `SCHEDULED`, `IN_PROGRESS`, `WAITING_PARTS`, `COMPLETED`, `CANCELLED` |
| `invoice_number`| VARCHAR(50) | NULL | Invoice code (e.g. `INV-2026-1001`) |

---

### 1.11 `failure_predictions` (Predictive Diagnostics Intelligence)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Prediction ID |
| `vehicle_id` | BIGINT | FOREIGN KEY -> `vehicles.id` (CASCADE) | Evaluated vehicle |
| `component_id` | BIGINT | FOREIGN KEY -> `components.id` (CASCADE) | Evaluated subsystem |
| `risk_category` | ENUM | NOT NULL | `LOW`, `MODERATE`, `HIGH`, `CRITICAL` |
| `risk_score` | DECIMAL(5,2)| NULL | Probabilistic risk score (0.00 - 100.00%) |
| `contributing_factors`| TEXT | NULL (JSON) | Telemetry wear drivers (heat, wear index) |
| `recommended_action`| TEXT | NULL | Specific remediation guidance |
| `suggested_service_window`| VARCHAR(200)| NULL | Target deadline (e.g. "Within 48 hours") |
| `is_current` | BOOLEAN | NOT NULL, DEFAULT TRUE | Active flag for latest assessment |

---

### 1.12 `maintenance_schedules` (Preventive Maintenance Scheduler)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Schedule task ID |
| `vehicle_id` | BIGINT | FOREIGN KEY -> `vehicles.id` (CASCADE) | Target vehicle |
| `task_name` | VARCHAR(200) | NOT NULL | Maintenance task title |
| `due_date` | DATE | NULL | Calendar deadline |
| `due_km` | INT | NULL | Target odometer milestone |
| `priority` | ENUM | NOT NULL, DEFAULT 'MEDIUM' | `LOW`, `MEDIUM`, `HIGH`, `URGENT` |
| `status` | ENUM | NOT NULL, DEFAULT 'PENDING' | `PENDING`, `SCHEDULED`, `IN_PROGRESS`, `COMPLETED`, `OVERDUE`, `CANCELLED` |
| `recurrence_interval_km`| INT | NULL | Automatic reschedule interval (km) |
| `recurrence_interval_days`| INT | NULL | Automatic reschedule interval (days) |

---

### 1.13 `vehicle_usage` (Daily Transit & Telemetry Log)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Telemetry log ID |
| `vehicle_id` | BIGINT | FOREIGN KEY -> `vehicles.id` (CASCADE) | Fleet vehicle |
| `recorded_date` | DATE | NOT NULL | Day of reading |
| `odometer_reading`| INT | NOT NULL | Ending odometer reading |
| `distance_traveled`| INT | NULL | Computed daily distance in km |
| `engine_hours` | DECIMAL(8,1)| NULL | Daily engine operating hours |
| `fuel_consumed` | DECIMAL(8,2)| NULL | Fuel consumption in liters |
| *Composite* | UNIQUE | `(vehicle_id, recorded_date)` | Unique daily reading |

---

### 1.14 `vehicle_documents` (Compliance & Document Vault)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Document record ID |
| `vehicle_id` | BIGINT | FOREIGN KEY -> `vehicles.id` (CASCADE) | Associated vehicle |
| `document_type` | ENUM | NOT NULL | `RC`, `INSURANCE`, `PUC`, `INVOICE`, `WARRANTY`, `PERMIT`, `OTHER` |
| `original_filename`| VARCHAR(300)| NOT NULL | Uploaded filename |
| `storage_key` | VARCHAR(500)| NOT NULL, UNIQUE | Secure storage key in filesystem/S3 |
| `expiry_date` | DATE | NULL | Policy / permit expiration date |
| `document_number`| VARCHAR(100)| NULL | Govt registration or policy code |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | Active flag |

---

### 1.15 `alerts` (System-Wide Operational Notifications)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Alert ID |
| `vehicle_id` | BIGINT | FOREIGN KEY -> `vehicles.id` (CASCADE) | Associated vehicle (optional) |
| `alert_type` | ENUM | NOT NULL | `HIGH_RISK_COMPONENT`, `MAINTENANCE_OVERDUE`, `LOW_STOCK`, `DOCUMENT_EXPIRING`, etc. |
| `severity` | ENUM | NOT NULL, DEFAULT 'WARNING' | `INFO`, `WARNING`, `CRITICAL` |
| `title` | VARCHAR(300) | NOT NULL | Notification headline |
| `message` | TEXT | NOT NULL | Detailed explanation |
| `is_read` | BOOLEAN | NOT NULL, DEFAULT FALSE | Read badge status |
| `is_resolved` | BOOLEAN | NOT NULL, DEFAULT FALSE | Resolved flag |
| `dedup_key` | VARCHAR(200) | NULL, INDEX | Duplicate prevention key |

---

### 1.16 `audit_logs` (Security & Mutation Trail)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY, AUTO_INCREMENT | Audit log ID |
| `user_id` | BIGINT | FOREIGN KEY -> `users.id` (SET NULL) | Actor |
| `action` | VARCHAR(100) | NOT NULL, INDEX | Event verb (`CREATE_VEHICLE`, `UPDATE_USER`, etc.) |
| `entity_type` | VARCHAR(50) | NULL | Subject model (`Vehicle`, `ServiceRecord`) |
| `entity_id` | BIGINT | NULL | Primary key of modified entity |
| `old_values` | TEXT | NULL (JSON) | State before mutation |
| `new_values` | TEXT | NULL (JSON) | State after mutation |
| `ip_address` | VARCHAR(45) | NULL | Client IP address |
| `created_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Immutable timestamp |

---

## 2. Relational Triggers
1. **`trg_after_stock_movement_insert`**: Automatically computes new physical on-hand quantity in `part_inventory` upon any incoming shipment (`RECEIVED`) or outgoing work order (`ISSUED`).
2. **`trg_alert_on_critical_prediction`**: Automatically generates an urgent notification in `alerts` whenever a component assessment yields `risk_category = 'CRITICAL'`.
3. **`trg_after_usage_insert_update_odometer`**: Automatically advances the vehicle's `current_odometer` when daily usage readings are recorded.
4. **`trg_audit_vehicle_status_change`**: Emits an audit entry in `audit_logs` whenever a vehicle shifts between `ACTIVE`, `IN_SERVICE`, or `MAINTENANCE_DUE`.

## 3. Stored Views
1. **`vw_fleet_telemetry_status`**: Consolidated overview of vehicle specifications, current mileage, lifetime repair costs, and highest component failure risk.
2. **`vw_low_stock_reorder_matrix`**: Stock deficit analysis calculating parts below their reorder threshold and estimated purchase order cost.
3. **`vw_overdue_preventive_maintenance`**: Priority list of overdue maintenance jobs with days and km overdue.
4. **`vw_mechanic_productivity`**: Workload and revenue metrics tracking assigned jobs, completion rates, and billable labor generated per technician.
