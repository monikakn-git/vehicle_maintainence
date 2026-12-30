# VEHIX — System Architecture & Technical Specifications
**System Tagline:** *Know Your Fleet. Predict What’s Next.*  
**Application Scope:** Enterprise Fleet Intelligence, 3NF Database Platform, and Predictive Maintenance Engine.

---

## 1. High-Level Architecture & Topology

VEHIX is built on a decoupled, three-tier architecture ensuring clean separation of concerns, scalability, deterministic testing, and ACID-compliant relational data management.

```mermaid
graph TD
    subgraph Client Tier ["Client Tier (Browser)"]
        UI["React 18 + Vite SPA"]
        Tailwind["Tailwind CSS + VEHIX Theme Tokens"]
        ReactQuery["TanStack Query (Cache & State)"]
        Palette["Ctrl+K Global Command Palette"]
    end

    subgraph Application Tier ["Application Tier (Flask Backend)"]
        Router["REST Blueprint Router (/api/v1)"]
        AuthModule["JWT Auth & RBAC Interceptor"]
        RiskEngine["Predictive Risk Engine (Rule-Based)"]
        ReportEngine["Reporting & Sanitized CSV Exporter"]
        DocManager["Document Vault & SHA-256 Verifier"]
    end

    subgraph Data Tier ["Data Tier (MySQL 8.0 / InnoDB)"]
        RelationalDB[("MySQL 8.0 Primary Storage<br/>(3NF Normalized, InnoDB Engines)")]
        Transactions["ACID Transactions & Pessimistic Locks"]
        AuditTrail[("System Audit Trail & Telemetry")]
    end

    UI -->|HTTPS / REST API| Router
    Router --> AuthModule
    AuthModule --> RiskEngine
    AuthModule --> ReportEngine
    AuthModule --> DocManager
    RiskEngine --> Transactions
    Transactions --> RelationalDB
    Transactions --> AuditTrail
```

---

## 2. Relational Database Design & 3NF Normalization

The VEHIX relational schema contains 21 core tables and 3 association tables designed specifically to demonstrate rigorous database architecture principles.

### 2.1 Normalization Rationale

1. **First Normal Form (1NF):**
   - Every column contains atomic (indivisible) values. No comma-separated strings or composite structures are used for relational data.
   - Each table possesses an explicit primary key (`id` BIGINT).
   - Duplicate columns across rows are strictly eliminated.

2. **Second Normal Form (2NF):**
   - Satisfies 1NF.
   - All non-key attributes are fully functionally dependent on the entire primary key. In associative tables (such as `vehicle_components`), attributes depend on the composite key or synthetic primary key.

3. **Third Normal Form (3NF):**
   - Satisfies 2NF.
   - Non-key attributes depend only on the primary key, with zero transitive dependencies:
     - Vehicle owner details (address, contact) reside in `owners`, never duplicated in `vehicles`.
     - Spare part unit prices and supplier metadata reside in `spare_parts` and `suppliers`, not in `part_inventory` or `vehicles`.
     - Service center location data is referenced solely by foreign key `service_center_id`.

### 2.2 Referential Integrity & Constraint Strategy

- **Foreign Key Actions:**
  - `ON DELETE RESTRICT`: Used on critical historical records (e.g. deleting a `Vehicle` with existing `service_records` is blocked to protect historical audit compliance).
  - `ON DELETE CASCADE`: Used on tightly coupled child entities (e.g. deleting a draft schedule deletes associated reminder notifications).
  - `ON DELETE SET NULL`: Used when optional relationships are severed (e.g. when an owner or mechanic account is removed, vehicle historical links remain intact with `NULL`).
- **Unique Constraints:** Enforced on natural business keys including `vehicles.registration_number`, `vehicles.vin`, `users.username`, `users.email`, `service_centers.code`, and `spare_parts.part_number`.
- **Check Constraints & Enums:** Enforced on numerical fields (`quantity >= 0`, `current_odometer >= 0`) and domain states (`status`, `severity`, `fuel_type`).

---

## 3. Predictive Failure Risk Assessment Engine

### 3.1 Academic Positioning
VEHIX does not claim to use a black-box AI model where suitable labeled historical fleet breakdown datasets are absent. Instead, it implements a transparent, weighted rule-based risk evaluation model based on industry preventive maintenance parameters.

### 3.2 Mathematical Formulation
For any vehicle $v$ and subsystem component $c$, the Composite Risk Score $R(v, c) \in [0, 100]$ is computed as:

$$R(v, c) = w_{\text{km}} \cdot S_{\text{km}}(v, c) + w_{\text{age}} \cdot S_{\text{age}}(v, c) + w_{\text{stress}} \cdot S_{\text{stress}}(v) + w_{\text{history}} \cdot S_{\text{history}}(v, c)$$

Where:
- $w_{\text{km}} = 0.35$: Component mileage factor weight
- $w_{\text{age}} = 0.25$: Component chronological age factor weight
- $w_{\text{stress}} = 0.25$: Operating severity factor weight (derived from engine hours vs mileage)
- $w_{\text{history}} = 0.15$: Past breakdown history factor weight

#### Factor Sub-Formulas:
1. **Mileage Factor $S_{\text{km}}$:**
   $$S_{\text{km}} = \min\left(100, \frac{\Delta \text{km Since Last Replacement}}{\text{Recommended Interval}} \times 100\right)$$
2. **Age Factor $S_{\text{age}}$:**
   $$S_{\text{age}} = \min\left(100, \frac{\Delta \text{Days Since Last Replacement}}{\text{Recommended Lifespan Days}} \times 100\right)$$
3. **Severe Operating Stress $S_{\text{stress}}$:**
   $$S_{\text{stress}} = \min\left(100, \left(\frac{\text{Engine Hours}}{\text{Distance Traveled}} \times 60\right) \times 1.2\right)$$
4. **Prior Breakdown History $S_{\text{history}}$:**
   $$S_{\text{history}} = \min\left(100, N_{\text{corrective failures}} \times 25\right)$$

### 3.3 Risk Classification & Action Triggers
| Score Range | Category | Action Trigger |
| :---: | :---: | :--- |
| $0 \le R < 35$ | `LOW` | Normal operational monitoring; next routine inspection. |
| $35 \le R < 65$ | `MODERATE` | Planned inspection at next scheduled service interval. |
| $65 \le R < 80$ | `HIGH` | Immediate maintenance planner task created; alert dispatched. |
| $80 \le R \le 100$ | `CRITICAL` | Ground vehicle warning; preemptive parts reservation initiated. |

### 3.4 Handling Insufficient Data
If a vehicle has fewer than 3 usage records or zero baseline service records, the engine explicitly reports:
```json
{
  "status": "INSUFFICIENT_DATA",
  "confidence": 0.0,
  "message": "Baseline telemetry insufficient for statistical risk projection. Minimum 3 usage logs required."
}
```
This guarantees zero hallucinated predictions.

---

## 4. Concurrency, Locking, and Transaction Management

### 4.1 Pessimistic Concurrency for Inventory Movements
When issuing parts from inventory, race conditions could lead to negative stock or double-allocation. VEHIX prevents this using SQL `SELECT FOR UPDATE` locking:

```python
inv = PartInventory.query.filter_by(
    spare_part_id=data['spare_part_id'],
    service_center_id=data['service_center_id']
).with_for_update().first()

if inv.quantity < requested_quantity:
    db.session.rollback()
    return jsonify({'error': 'Insufficient stock'}), 409

inv.quantity -= requested_quantity
db.session.commit()
```

### 4.2 Multi-Table Atomic Workflows
During service completion, multiple relational tables must update atomically within a single transaction:
1. `service_records`: Status set to `COMPLETED`, completion timestamp recorded, total cost finalized.
2. `vehicles`: Status restored from `IN_SERVICE` to `ACTIVE`, odometer updated.
3. `stock_movements`: Movement logs verified and committed.
4. `audit_logs`: Immutable audit trail written with user identity and timestamp.

If any step raises an exception, SQLAlchemy triggers an automatic rollback, preserving database integrity.

---

## 5. Security & Defense in Depth

### 5.1 Authentication & Role-Based Access Control (RBAC)
- Passwords are encrypted using salted key-derivation algorithms (`scrypt`).
- JWT tokens carry user identity and role claims.
- Six distinct roles are enforced via decorators:
  1. `ADMIN`: Full platform access, user management, and system configuration.
  2. `FLEET_MANAGER`: Complete fleet oversight, scheduling, and risk reports.
  3. `SERVICE_MANAGER`: Center operations, technician dispatch, and work order approval.
  4. `MECHANIC`: Task execution, inspection logs, and parts requisition.
  5. `INVENTORY_MANAGER`: Stock receipts, reorder fulfillment, and warehouse counts.
  6. `VEHICLE_OWNER`: Isolated multi-tenant visibility into only vehicles owned by that user.

### 5.2 CSV Formula Injection Mitigation (CVE-2014-3524)
When exporting service records or expense reports to CSV, untrusted text fields (e.g. notes or problem descriptions) could contain formulas designed to trigger DDE code execution in Microsoft Excel or Google Sheets.

VEHIX implements sanitization on all exported cells:
```python
def sanitize_csv_cell(value):
    val_str = str(value)
    if val_str.startswith(('=', '+', '-', '@', '\t', '\r')):
        return "'" + val_str
    return val_str
```

### 5.3 Document Vault Security
- Uploads are restricted to whitelisted MIME types and extensions (`.pdf`, `.png`, `.jpg`).
- Uploaded files are stored with random UUID filenames outside web root to prevent direct directory traversal.
- SHA-256 hashes are computed and verified upon write.
- File downloads require authentication and verify vehicle access rights before streaming.

---

## 6. Frontend Design Tokens & UI Architecture

VEHIX avoids generic templates, utilizing a bespoke automotive engineering studio aesthetic:

| Design Token | Hex Code | Visual Application |
| :--- | :--- | :--- |
| **Carbon Black** | `#111310` | Main application background and dark panels |
| **Graphite** | `#1C201B` | Navigation sidebar, dialogs, elevated containers |
| **Deep Graphite** | `#252A23` | Secondary cards, borders, input backgrounds |
| **Titanium** | `#777D74` | Subdued metadata labels, breadcrumbs, borders |
| **Warm Ivory** | `#F2F0E7` | High-contrast body text and crisp numbers |
| **Acid Lime** | `#D6FF43` | Primary accent, active tabs, critical action buttons |
| **Signal Amber** | `#FFB547` | Upcoming maintenance warnings and alerts |
| **Signal Red** | `#FF625C` | Critical failure risks and overdue inspections |
| **Diagnostic Green**| `#65D6A1` | Healthy component status and completed service orders |

Tabular numerals (`font-variant-numeric: tabular-nums`) are enforced across all financial tables, odometer counters, and telemetry readouts to ensure alignment and readability.

