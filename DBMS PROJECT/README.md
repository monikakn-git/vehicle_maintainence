# VEHIX — Vehicle Intelligence & Predictive Maintenance Platform
> **Tagline:** *Know Your Fleet. Predict What’s Next.*  
> **Course / Context:** Advanced Database Management Systems (DBMS) Academic Capstone  
> **Status:** Production-Ready Functional Prototype (100% Test Verified)

---

## 1. Executive Summary & Project Purpose

**VEHIX** is an enterprise-grade vehicle fleet intelligence and proactive maintenance management system. Moving away from traditional *reactive* repair models (servicing assets only after catastrophic roadside breakdown), VEHIX centralizes vehicle telemetry, service histories, component lifecycle tracking, and spare-part supply chain logistics into a normalized relational database to forecast component failure risks and schedule interventions preemptively.

### Academic & DBMS Focus
Designed specifically as a database-driven capstone application, VEHIX demonstrates:
- **3NF Normalized Relational Schema**: 21 relational entities and 3 association tables with strict referential integrity (`ON DELETE RESTRICT` and `ON DELETE SET NULL`).
- **ACID Transaction Management**: Multi-table updates on service completion and pessimistic concurrency control (`SELECT FOR UPDATE`) on spare-part inventory transactions.
- **Complex Analytical Queries & Aggregation**: Multi-table joins, subqueries, and windowing for fleet health distributions, fuel efficiency trends, and technician throughput.
- **Transparent Predictive Modeling**: A rule-based risk evaluation engine that mathematically scores subsystem wear based on actual telemetry and previous failures without hallucinating ML accuracy.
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
- **Development/Test Fallback:** SQLite with custom dialect adapters (100% feature and test parity).

---

## 3. Preconfigured Demonstration Accounts

All accounts share the default development password: `password123` (or `admin123` for the default admin):

| Role | Username | Password | Access Scope & Primary Permissions |
| :--- | :--- | :--- | :--- |
| **System Administrator** | `admin` | `admin123` | Full system access: User management, database diagnostics, risk weights, global operations. |
| **Fleet Manager** | `fleet_manager` | `password123` | Complete fleet oversight: Vehicle CRUD, usage entry, maintenance planning, risk reports. |
| **Service Manager** | `service_mgr` | `password123` | Hub operations: Technician bay scheduling, work order dispatch, service completion, stock audits. |
| **Master Mechanic** | `mechanic1` | `password123` | Workshop execution: Assigned service logs, inspection checklists, part replacement entry. |
| **Inventory Manager** | `inventory_mgr` | `password123` | Warehouse control: Stock receipts, part creation, supplier management, reorder thresholds. |
| **Vehicle Owner** | `owner1` | `password123` | Multi-tenant customer portal: View *only* owned vehicles, maintenance history, and documents. |

---

## 4. Scale Demonstration Dataset

The included deterministic seed engine (`seed.py`) populates realistic fleet data:
- **180 Vehicles**: Spanning Trucks (BharatBenz, Tata Prima, Ashok Leyland), Buses (Volvo 9600, Eicher), Light Commercial Vehicles (Mahindra Bolero Maxi, Tata Ace), Cars, and Heavy Earthmovers.
- **65 Fleet Owners**: Corporate logistics firms (Mahindra Logistics, Blue Dart, Delhivery) and private individual operators.
- **6 Regional Service Hubs**: Mumbai, Delhi NCR, Bengaluru, Chennai, Pune, and Ahmedabad with bay capacities.
- **18 Certified Mechanics**: Mechanics categorized by specialization (Diesel Engine Master, Brake Systems, Electrical/HV, Transmission).
- **24 Standard Spare Parts**: Heavy-duty brake pads, air filters, oil filters, synthetic lubricants, clutch plates, alternators.
- **1,250 Service Records**: Preventive services, repairs, scheduled overhauls, and inspections with itemized labor/part costs.
- **1,650 Part Replacements**: Component replacements tied to service records with warranty tracking.
- **4,500 Usage Readings**: Daily telemetry logs including odometer readings, engine running hours, and fuel consumption.
- **75 Compliance Documents**: Digital records of RC books, insurance policies, and pollution certificates (PUC).
- **Active Real-Time Alerts**: Deduplicated notifications for low warehouse stock and critical vehicle failure risks.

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

# Seed the database (Generates 180 vehicles, 1,250 service records, users)
python seed.py

# Start Flask Backend server
python run.py
```
*Backend runs on `http://localhost:5000`.*

#### Step 2: Setup and Start Frontend
```bash
cd ../frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
*Frontend runs on `http://localhost:5173`.*

---

### Option B: Docker Compose Deployment

To deploy the entire production stack (MySQL 8.0 container, Python Flask backend container, and Nginx-served React frontend container):

```bash
# From repository root or vehix/ directory:
docker compose up -d --build
```
- Web Application: `http://localhost`
- Backend API: `http://localhost:5000/api/v1`
- MySQL Database: `localhost:3306` (`user: vehix`, `password: vehixpassword`, `db: vehix`)

---

## 6. Running Automated Tests

VEHIX includes an automated test suite verifying all critical business logic, security layers, concurrency constraints, and the full 14-step end-to-end master scenario:

```bash
cd vehix/backend
python -m pytest tests -v
```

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
10. `test_predictive_risk_assessment`: Validates risk scoring algorithms and factor weighting.
11. `test_document_upload_and_download`: Validates secure multipart upload, SHA-256 verification, and streaming download.
12. `test_reports_and_csv_export`: Validates CVE-2014-3524 formula injection sanitization in CSV streams.
13. `test_complete_master_e2e_scenario`: Executes the full 14-step critical lifecycle workflow from vehicle creation to service completion, inventory decrement, and dashboard metrics update.

---

## 7. Predictive Risk Engine Formulation

VEHIX evaluates vehicle component risks using a transparent, multi-factor rule engine:

$$\text{Risk Score} = (0.35 \times S_{\text{km}}) + (0.25 \times S_{\text{age}}) + (0.25 \times S_{\text{stress}}) + (0.15 \times S_{\text{history}})$$

- **$S_{\text{km}}$ (Mileage Wear):** Ratio of distance traveled since component replacement relative to recommended manufacturer interval.
- **$S_{\text{age}}$ (Chronological Wear):** Ratio of elapsed days since replacement relative to rated component lifespan.
- **$S_{\text{stress}}$ (Operating Stress):** Ratio of engine running hours to distance traveled (detecting urban idling and extreme operating conditions).
- **$S_{\text{history}}$ (Failure Recurrence):** Count of previous corrective service records on the subsystem.
- **Insufficient Data Behavior:** If a vehicle has fewer than 3 usage records or no baseline maintenance history, the engine explicitly outputs `INSUFFICIENT_DATA` rather than generating false scores.

---

## 8. Relational Schema Summary (21 Tables)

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

