# VEHIX — Vehicle Maintenance Platform
> **Course / Context:** Advanced Database Management Systems (DBMS) Academic Capstone  
> **Status:** Functional prototype

---

## 1. Executive Summary & Project Purpose

**VEHIX** is a vehicle maintenance application for managing vehicle records, service history, component replacements, and usage data. It includes a supervised failure-estimation workflow whose results depend on the quality of the labeled history used for training.

### Academic & DBMS Focus
Designed specifically as a database-driven capstone application, VEHIX demonstrates:
- **3NF Normalized Relational Schema**: 22 relational entities and 3 association tables with strict referential integrity (`ON DELETE RESTRICT` and `ON DELETE SET NULL`).
- **ACID Transaction Management**: Multi-table updates on service completion and pessimistic concurrency control (`SELECT FOR UPDATE`) on spare-part inventory transactions.
- **Complex Analytical Queries & Aggregation**: Multi-table joins, subqueries, and windowing for fleet health distributions, fuel efficiency trends, and technician throughput.
- **Supervised Predictive Modeling**: A scikit-learn random forest trained only from recorded inspection outcomes, with vehicle-separated holdout metrics and persisted inference records.
- **Multi-Tenant Role-Based Access Control (RBAC)**: 6 roles with query-level row isolation for individual vehicle owners.

---

## 2. Technology Stack

### Frontend
- **Framework:** React 18 with Vite
- **Styling & Design System:** Tailwind CSS with custom VEHIX design tokens (Carbon Black, Graphite, Deep Graphite, Titanium, Acid Lime, Warm Ivory, Tabular Numerals)
- **State Management:** TanStack Query (React Query)
- **Icons & Graphics:** Lucide React
- **Charting & Visualizations:** Recharts (responsive expenditure bars, fuel efficiency trends, risk distribution pies)
- **UX Components:** Global `Ctrl+K` Command Palette, 8-Tab Vehicle Profile Drawer, Modal forms with validation.

### Backend
- **Framework:** Python 3 (Application Factory pattern, Blueprints, modular architecture)
- **ORM & DB Engine:** Flask-SQLAlchemy with SQLAlchemy 2.x
- **Authentication & Security:** Flask-JWT-Extended (Stateless JWT Bearer tokens), `scrypt` password hashing, Flask-Limiter rate limiting
- **Concurrency & Transactions:** Explicit transaction blocks and database-level pessimistic locking (`with_for_update`)
- **Reporting & Exports:** Dialect-agnostic SQL aggregations and formula-injection-safe CSV streaming (mitigating CVE-2014-3524).

### Database
- **Primary DBMS:** MySQL 8.0+ (InnoDB Storage Engine, UTF8MB4 charset, DDL in `backend/schema.sql`)
- **Development/Test Fallback:** SQLite. MySQL is the deployment database; behavior differs for some locking and concurrency guarantees.

---

## 3. Accounts

The database initializer does not create demonstration accounts or shared default passwords. Public sign-up creates a vehicle-owner account; staff accounts must be provisioned by an administrator.

---

## 4. Data Initialization

`backend/seed.py` creates the database schema and initializes the component reference catalog only. It does not insert vehicle readings, service histories, predictions, accounts, or other demonstration records. The application starts with no operational vehicle data; existing user accounts are not deleted by the initializer.

To add the clearly labeled synthetic spare-parts catalog, run the following from `backend/` after confirming the configured database:

```bash
python seed_synthetic_parts.py --dry-run
python seed_synthetic_parts.py
```

The script checks for the three original demo parts and active components, inserts missing synthetic part numbers in one transaction, skips matching numbers on later runs, and never changes existing rows. It does not create inventory or service records. Verify the inserted catalog with:

```sql
SELECT part_number, name, category, compatible_components AS component,
       unit_cost, compatible_vehicles AS compatibility
FROM spare_parts
WHERE description LIKE '[SYNTHETIC]%'
ORDER BY part_number;

SELECT COUNT(*) AS synthetic_part_count
FROM spare_parts
WHERE description LIKE '[SYNTHETIC]%';
```

To add synthetic service history, run these from `backend/` after confirming the configured database:

```bash
python seed_synthetic_service_history.py --dry-run
python seed_synthetic_service_history.py
```

The script tops up each vehicle to three completed service records, preserves existing records, and commits all new rows in one transaction. It uses assigned centers where available; because the service-center relationship is nullable, it leaves missing assignments unset and reports them rather than inventing assignments. Synthetic parts costs are estimates only; no inventory, part replacement, inspection outcome, or vehicle-usage rows are created.

Verify service history with:

```sql
SELECT COUNT(*) AS total_service_records FROM service_records;

SELECT v.registration_number, COUNT(*) AS completed_count
FROM service_records sr
JOIN vehicles v ON v.id = sr.vehicle_id
WHERE sr.status = 'COMPLETED'
GROUP BY v.registration_number
ORDER BY v.registration_number;

SELECT COALESCE(sc.code, 'UNASSIGNED') AS service_center, COUNT(*) AS record_count
FROM service_records sr
LEFT JOIN service_centers sc ON sc.id = sr.service_center_id
GROUP BY service_center
ORDER BY service_center;

SELECT COALESCE(m.employee_id, 'UNASSIGNED') AS mechanic, COUNT(*) AS record_count
FROM service_records sr
LEFT JOIN mechanics m ON m.id = sr.mechanic_id
GROUP BY mechanic
ORDER BY mechanic;

SELECT service_type, COUNT(*) AS record_count
FROM service_records
GROUP BY service_type
ORDER BY service_type;

SELECT SUM(labor_cost) AS synthetic_labor_cost,
       SUM(parts_cost) AS synthetic_parts_cost_estimate,
       SUM(other_charges) AS synthetic_other_cost,
       SUM(total_cost) AS synthetic_maintenance_cost
FROM service_records
WHERE service_code LIKE 'SYN-%'
  AND notes LIKE '[SYNTHETIC] Cost values are service estimates only.%';
```

To create synthetic opening stock, run these from `backend/` after confirming the configured database:

```bash
python seed_synthetic_inventory.py --dry-run
python seed_synthetic_inventory.py
```

The inventory seeder uses active spare parts and components, plus existing service-center assignments and service history, to select compatible part/center combinations. It preserves existing inventory, stock movements, and part replacements; it creates only missing inventory rows and matching positive `RECEIVED` movements. Stock is not issued and no replacement records, supplier records, invoices, or purchase orders are created. Opening movements are dated 2026-12-08, and the script reports skipped combinations, low stock, duplicates, and reconciliation mismatches. Re-running it skips combinations that already have inventory or movement rows.

Verify the inventory and movements with:

```sql
SELECT COUNT(*) AS inventory_record_count FROM part_inventory;

SELECT COUNT(*) AS stock_movement_count FROM stock_movements;

SELECT p.part_number, p.name, sc.code AS service_center,
       pi.quantity, COALESCE(pi.reserved_quantity, 0) AS reserved_quantity,
       pi.quantity - COALESCE(pi.reserved_quantity, 0) AS available_quantity,
       p.reorder_threshold
FROM part_inventory pi
JOIN spare_parts p ON p.id = pi.spare_part_id
JOIN service_centers sc ON sc.id = pi.service_center_id
ORDER BY p.part_number, sc.code;

SELECT p.part_number, sc.code AS service_center, pi.quantity,
       p.reorder_threshold
FROM part_inventory pi
JOIN spare_parts p ON p.id = pi.spare_part_id
JOIN service_centers sc ON sc.id = pi.service_center_id
WHERE pi.quantity - COALESCE(pi.reserved_quantity, 0) <= p.reorder_threshold
ORDER BY p.part_number, sc.code;

SELECT p.part_number, sc.code AS service_center, sm.movement_type,
       SUM(sm.quantity) AS movement_quantity
FROM stock_movements sm
JOIN spare_parts p ON p.id = sm.spare_part_id
JOIN service_centers sc ON sc.id = sm.service_center_id
GROUP BY p.part_number, sc.code, sm.movement_type
ORDER BY p.part_number, sc.code, sm.movement_type;

WITH movement_balance AS (
    SELECT spare_part_id, service_center_id,
           SUM(CASE
                 WHEN movement_type IN ('RECEIVED', 'RETURNED') THEN quantity
                 WHEN movement_type IN ('ISSUED', 'DAMAGED') THEN -quantity
                 WHEN movement_type = 'ADJUSTED' THEN quantity
                 ELSE 0
               END) AS net_quantity,
           SUM(CASE WHEN movement_type = 'TRANSFERRED' THEN 1 ELSE 0 END) AS transfer_count
    FROM stock_movements
    GROUP BY spare_part_id, service_center_id
)
SELECT p.part_number, sc.code AS service_center, pi.quantity AS inventory_quantity,
       COALESCE(mb.net_quantity, 0) AS movement_balance
FROM part_inventory pi
JOIN spare_parts p ON p.id = pi.spare_part_id
JOIN service_centers sc ON sc.id = pi.service_center_id
LEFT JOIN movement_balance mb
       ON mb.spare_part_id = pi.spare_part_id
      AND mb.service_center_id = pi.service_center_id
WHERE COALESCE(mb.transfer_count, 0) = 0
  AND pi.quantity != COALESCE(mb.net_quantity, 0)
UNION ALL
SELECT p.part_number, sc.code AS service_center, NULL AS inventory_quantity,
       mb.net_quantity AS movement_balance
FROM movement_balance mb
JOIN spare_parts p ON p.id = mb.spare_part_id
JOIN service_centers sc ON sc.id = mb.service_center_id
LEFT JOIN part_inventory pi
       ON pi.spare_part_id = mb.spare_part_id
      AND pi.service_center_id = mb.service_center_id
WHERE pi.id IS NULL;

SELECT spare_part_id, service_center_id, COUNT(*) AS duplicate_count
FROM part_inventory
GROUP BY spare_part_id, service_center_id
HAVING COUNT(*) > 1;

SELECT spare_part_id, service_center_id, reference_type, reason,
       COUNT(*) AS duplicate_count
FROM stock_movements
WHERE reference_type = 'SYNTHETIC_OPENING_BALANCE'
GROUP BY spare_part_id, service_center_id, reference_type, reason
HAVING COUNT(*) > 1;
```

---

## 5. Quick Start & Installation

### Option A: Local Development Setup

#### Prerequisites
- Python 3.10+ (Tested on Python 3.11 and 3.13)
- Node.js 18+ (Tested on Node.js 20)
- MySQL 8.0 (Optional; SQLite is enabled by default for zero-setup local execution)

#### Step 1: Clone and Setup Backend
```bash
cd vehix/backend

# Create virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize the schema and component reference catalog
python seed.py

# Start Flask Backend server
python run.py
```
*Backend runs on `http://localhost:5000`.*

The deployment stack does not include a pre-trained model. Train from verified inspection outcomes after sufficient real labels are collected. Synthetic training is available only as an explicitly selected prototype for development and must not be used for operational decisions.

#### Step 2: Setup and Start Frontend
```bash
cd ../frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
*Frontend runs on `http://localhost:5173`.*

### OpenRouter assistant setup

The general-purpose Ask AI and symptom-response features use OpenRouter. For local development, add your key to `backend/.env`; for Docker Compose, add it to the project-root `.env`. Set `OPENROUTER_API_KEY` and optionally `OPENROUTER_MODEL` (defaults to `openrouter/auto`), then restart the backend. Do not paste keys into source code or commit `.env` files.

The assistant sends the question and the selected vehicle's saved service records, inspections, schedules, replacements, and assigned service-center inventory to OpenRouter. Vehicle registration identifiers and document numbers are answered directly from the authenticated VEHIX database and are not sent to OpenRouter. Document uploads require a document number; both document metadata and uploaded file bytes are stored in the database. Existing installations must apply `backend/migrations/20261208_add_document_file_data_mysql.sql` (MySQL) or `backend/migrations/20261208_add_document_file_data_sqlite.sql` (SQLite) before using the updated server. Legacy files already stored in the uploads directory remain downloadable. Do not include passwords or sensitive personal information in questions. Without a configured key, general Ask AI requests return a setup error; saved record lookups remain available.

Dashboard vehicle assistant questions, answers, and sources are saved in `assistant_chat_turns`, scoped to the signed-in user and vehicle. The latest saved chat is restored when selecting that vehicle, and recent answered turns are included as context for follow-up questions. On an existing MySQL deployment, apply `backend/migrations/20261208_create_assistant_chat_turns.sql` once; for SQLite/local development, rerun `python backend/seed.py` from the `vehix/` directory to create the new table without deleting existing records.

---

### Option B: Docker Compose Deployment

To deploy the entire production stack (MySQL 8.0 container, Python Flask backend container, and Nginx-served React frontend container):

```bash
# Copy .env.example to .env and set strong, unique secrets first.
# From the vehix/ directory:
cp .env.example .env
docker compose up -d --build
```
- Web Application: `http://localhost`
- Backend API: proxied through the web server at `http://localhost/api/v1`
- MySQL is available only to services on the private Compose network.

For a public deployment, set `FRONTEND_URL` to the exact HTTPS origin serving the UI and terminate TLS at a reverse proxy or load balancer. Do not expose the MySQL port publicly. Keep the `.env` file out of source control and provision secrets through the host's secret manager where available.

After startup, register an owner account and provision staff accounts through the administrative workflow. The model starts untrained; use verified inspection outcomes for operational training. Uploaded documents and model artifacts are persisted in Docker volumes.

---

## 6. Running Automated Tests

VEHIX includes an automated test suite verifying all critical business logic, security layers, concurrency constraints, and the full 14-step end-to-end master scenario:

```bash
cd vehix/backend
python -m pytest tests -v
```
The test fixtures use an isolated in-memory database with explicitly labeled test inspections; they do not populate the application database or create production model data.

### Verified Test Suite:
1. `test_health_check`: Verifies system operational status.
2. `test_auth_login_all_roles`: Validates authentication across all 6 roles.
3. `test_auth_invalid_credentials_rejected`: Rejects unauthorized passwords with 401.
4. `test_unauthenticated_request_rejected`: Verifies protected route shields.
5. `test_rbac_vehicle_owner_cannot_access_unowned_records`: Validates multi-tenant row isolation.
6. `test_rbac_mechanic_cannot_manage_users`: Validates RBAC permission restrictions.
7. `test_vehicles_crud_and_validation`: Validates unique VIN/Reg constraints and CRUD.
8. `test_service_record_lifecycle`: Tests transitions between Scheduled, In Progress, and Completed.
9. `test_inventory_transactions_and_consistency`: Tests stock issues, stock receipts, and 409 Conflict on negative stock.
10. `test_predictive_risk_assessment`: Validates trained-model assessment and prediction persistence.
11. `test_model_training_reports_holdout_metrics`: Validates model training metadata and holdout metrics.
12. `test_synthetic_model_trains_without_creating_database_records`: Confirms synthetic training supports inference without adding operational rows.
13. `test_manual_risk_inference_uses_submitted_data`: Validates submitted features are used and the inference is saved.
14. `test_record_inspection_outcome_persists_labeled_history`: Validates actual inspection entry is saved for training.
15. `test_document_upload_and_download`: Validates secure multipart upload, download, and missing-file handling.
16. `test_reports_and_csv_export`: Validates CSV export sanitization.
17. `test_complete_master_e2e_scenario`: Executes the full 14-step lifecycle workflow.

---

## 7. Prediction Model

The scikit-learn `RandomForestClassifier` supports two training sources:

- **Synthetic prototype:** Generates 12,000 examples for 600 simulated vehicles in memory. Its labels follow assumed risk patterns. Holdout metrics measure fit to those assumptions only and do not indicate real-world accuracy.
- **Recorded inspections:** Trains from actual component inspection outcomes. `POOR`, `CRITICAL`, and `REPLACED` labels are repair-needed; `GOOD` and `FAIR` are acceptable. Training requires at least 50 eligible inspections, five examples from each class, and records from at least five vehicles.

Both models use a vehicle-separated holdout for evaluation. The synthetic training examples are never inserted into operational tables. **Run demo test set** generates 12 additional in-memory cases and displays model-calculated estimates in the results area without saving them. New user assessments accept odometer and service-history values and are persisted in `failure_predictions`. Synthetic-mode results are marked in the UI and must not be treated as validated vehicle diagnostics. For operational use, train from verified inspection outcomes; neither model guarantees a future breakdown.

---

## 8. Relational Schema Summary (22 Tables)

| # | Table Name | Purpose | Normalization Key Notes |
| :---: | :--- | :--- | :--- |
| 1 | `users` | User accounts, credentials, and roles | Salted `scrypt` password hash, Unique username & email |
| 2 | `owners` | Corporate and individual vehicle owners | Decoupled from user credentials; 1:N relationship with vehicles |
| 3 | `service_centers`| Maintenance depots and regional hubs | Stores bay capacity, operating hours, and location |
| 4 | `mechanics` | Service technicians and specialists | Linked to home service center; stores specialty tags |
| 5 | `components` | Master subsystem catalog | Standard vehicle subsystems (Brakes, Engine, Transmission) |
| 6 | `spare_parts` | Part SKUs, prices, and thresholds | Unique part numbers; reorder thresholds; unit costs |
| 7 | `vehicles` | Fleet asset registry | Unique VIN and registration; FKs to owner and home hub |
| 8 | `service_records`| Work orders and service history | Full lifecycle status, odometer, itemized labor & part costs |
| 9 | `maintenance_records`| Completed historical service log | 1:1 or 1:N formal maintenance logs |
| 10 | `part_replacements` | Installed replacement parts log | Tracks replacement odometer, warranty expiry, and reason |
| 11 | `vehicle_usage`| Daily odometer and fuel telemetry | Daily distance, engine running hours, fuel volume |
| 12 | `workload_summaries` | Aggregated center & mechanic stats | Daily work hours, completed work orders |
| 13 | `maintenance_schedules`| Preventive maintenance planner | Due dates, mileage triggers, assigned technicians |
| 14 | `failure_predictions`| Component risk evaluations | Computed risk scores, risk categories, recommendations |
| 15 | `inspection_outcomes` | Detailed multi-point inspections | Condition ratings (Good, Fair, Poor) per subsystem |
| 16 | `suppliers` | Spare part vendors and OEMs | Contact details, lead times, rating metrics |
| 17 | `part_inventory`| Stock levels per service hub | Composite index `(spare_part_id, service_center_id)` |
| 18 | `stock_movements` | Stock transaction audit ledger | Movement types (`RECEIVED`, `ISSUED`, `ADJUSTED`) |
| 19 | `vehicle_documents` | Compliance document vault | Document type, expiration date, SHA-256 file hash |
| 20 | `alerts` | Actionable system notifications | Deduplication keys, severity ratings, resolution audit |
| 21 | `audit_logs` | Immutable security audit trail | User ID, action verb, entity type, IP address, timestamp |
| 22 | `assistant_chat_turns` | Saved vehicle assistant conversation turns | User- and vehicle-scoped questions, answers, and sources |

*Association Junction Tables:* `vehicle_components`, `part_suppliers`, `service_record_parts`.

---

## 9. Key Navigation & Views

- **Command Center (`/`)**: Real-time fleet health KPIs, monthly expenditure charts, active alerts, and immediate risk warnings.
- **Vehicles Registry (`/vehicles`)**: Complete fleet table with search, status filters, and the comprehensive **8-Tab Vehicle Profile** (Overview, History, Health, Schedules, Replacements, Usage, Documents, Costs).
- **Owners (`/owners`)**: Corporate and individual fleet management with modal fleet drawers.
- **Usage & Telemetry (`/usage`)**: Logging daily distance, operating hours, and fuel consumption with automatic odometer updates.
- **Service Records (`/service-records`)**: Lifecycle management from scheduled appointment to technician assignment and completion.
- **Maintenance Planner (`/maintenance`)**: Preventive maintenance scheduler with priority tags and due date tracking.
- **Predictions (`/predictions`)**: Subsystem failure risk ranking, batch fleet evaluation, and maintenance recommendations.
- **Inventory & Stock (`/inventory`)**: Real-time stock counts across hubs, restock forms, issue modal, and stock movement ledger.
- **Operations (`/operations`)**: Management of service centers, mechanics workload, suppliers, and component master catalog.
- **Documents Vault (`/documents`)**: Compliance tracking with expiration indicators and secure file downloads.
- **Alerts Center (`/alerts`)**: Centralized alert inbox with filter by severity and one-click resolution.
- **Reports & Analytics (`/reports`)**: Operational analytics, fuel efficiency metrics, and sanitized CSV exports.
- **User Management (`/users`)**: Administrator console for RBAC user creation and status activation.
- **Audit Logs (`/audit-logs`)**: Complete immutable ledger of system actions.
- **Global Command Palette (`Ctrl+K` / `Cmd+K`)**: Rapid keyboard navigation and fleet search across the entire application.

---

## 10. License & Academic Integrity

This project is submitted for academic evaluation in Database Management Systems. It represents an original, functional implementation demonstrating relational design, ACID guarantees, API integration, and front-to-back engineering.

