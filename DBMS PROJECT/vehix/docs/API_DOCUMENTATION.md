# VEHIX — REST API Specification & Endpoint Catalog
**Version:** 1.0.0  
**Base URL:** `http://localhost:5000/api/v1`  
**Authentication Scheme:** JSON Web Token (JWT) Bearer Authentication  
**Default Header:** `Authorization: Bearer <jwt_access_token>`  

---

## 1. Global Standards & Status Codes

All API endpoints follow REST conventions and return responses in standard `application/json` format unless exporting binary or CSV streams.

### HTTP Response Codes
| Code | Meaning | Usage Scenario |
| :--- | :--- | :--- |
| `200 OK` | Success | Successful resource retrieval or mutation |
| `201 Created` | Created | Resource successfully created |
| `400 Bad Request` | Validation Error | Missing required fields, invalid date formats, negative values |
| `401 Unauthorized` | Authentication Failure | Missing, expired, or malformed JWT token |
| `403 Forbidden` | Access Denied | Insufficient RBAC role privileges or vehicle isolation violation |
| `404 Not Found` | Resource Not Found | Referenced entity ID does not exist |
| `409 Conflict` | Business Logic Error | Duplicate unique key (VIN, reg number) or insufficient stock |
| `429 Too Many Requests` | Rate Limited | Exceeded rate quota on login or public endpoints |
| `500 Internal Error` | Server Exception | Uncaught exception; logged to server output |

### Standard Error Response Envelope
```json
{
  "error": "Human readable explanation of failure",
  "code": "MACHINE_READABLE_CODE",
  "details": { "field": "Field specific validation failure" }
}
```

---

## 2. Authentication & Session Endpoints

### 2.1 User Login
- **Endpoint:** `POST /api/v1/auth/login`
- **Access:** Public (Rate limited: 10 requests / minute)
- **Request Body:**
  ```json
  {
    "username": "admin",
    "password": "admin123"
  }
  ```
- **Response `200 OK`:**
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
    "user": {
      "id": 1,
      "username": "admin",
      "email": "admin@vehix.io",
      "full_name": "System Administrator",
      "role": "ADMIN"
    }
  }
  ```

### 2.2 Current User Profile
- **Endpoint:** `GET /api/v1/auth/me`
- **Access:** Authenticated (Any role)
- **Response `200 OK`:** Returns the authenticated user entity with assigned permissions.

### 2.3 Token Refresh
- **Endpoint:** `POST /api/v1/auth/refresh`
- **Access:** Authenticated (Requires valid Refresh Token in `Authorization: Bearer <refresh_token>`)
- **Response `200 OK`:** Returns new short-lived `access_token`.

---

## 3. Command Center & Metrics

### 3.1 Fleet Executive Metrics
- **Endpoint:** `GET /api/v1/dashboard/metrics`
- **Access:** Authenticated (Filtered automatically for `VEHICLE_OWNER` to own fleet)
- **Response `200 OK`:**
  ```json
  {
    "total_vehicles": 180,
    "active_vehicles": 162,
    "in_service": 12,
    "total_services": 1250,
    "active_alerts": 5,
    "high_risk_vehicles": 8,
    "total_spend_30d": 412500.0,
    "monthly_fuel_cost": 312450.0,
    "parts_needing_reorder": 4
  }
  ```

### 3.2 Analytics & Chart Series
- **Endpoint:** `GET /api/v1/dashboard/charts`
- **Access:** Authenticated
- **Parameters:** `months` (optional int, default 6)
- **Response `200 OK`:** Returns historical trend points for monthly expenditures, service volume, category risk distributions, and fleet availability percentage.

---

## 4. Vehicle Management & Profiles

### 4.1 List Vehicles
- **Endpoint:** `GET /api/v1/vehicles`
- **Access:** Authenticated (Owners see only assigned vehicles; managers/admin see all)
- **Query Parameters:**
  - `page`: Page index (default 1)
  - `per_page`: Page size (default 20, max 100)
  - `search`: Match registration, make, model, or VIN
  - `status`: Filter by vehicle status
  - `type`: Filter by the exact vehicle type (`SEDAN`, `SUV`, `HATCHBACK`, `TRUCK`, `BUS`, `MOTORCYCLE`, `VAN`, `PICKUP`, `COUPE`, or `OTHER`)
  - `category`: Group vehicles as `bikes`, `cars` (sedan, SUV, hatchback, coupe), or `other` (truck, bus, van, pickup, other)
  - `fuel`: Filter by fuel type
  - `owner_id`: Filter by assigned owner
- **Response `200 OK`:**
  ```json
  {
    "vehicles": [...],
    "total": 180,
    "page": 1,
    "pages": 9,
    "category_counts": {
      "all": 180,
      "bikes": 0,
      "cars": 21,
      "other": 159
    }
  }
  ```

### 4.2 Create Vehicle
- **Endpoint:** `POST /api/v1/vehicles`
- **Access:** `ADMIN`, `FLEET_MANAGER`
- **Request Body:**
  ```json
  {
    "registration_number": "MH-12-AB-1234",
    "vin": "MB1T4ABCD99102450",
    "make": "BharatBenz",
    "model": "3528C Heavy Hauler",
    "year": 2023,
    "vehicle_type": "TRUCK",
    "fuel_type": "DIESEL",
    "current_odometer": 84200,
    "owner_id": 1,
    "home_service_center_id": 1,
    "status": "ACTIVE"
  }
  ```
- **Response `201 Created`**: Returns created vehicle object.

### 4.3 Vehicle Sub-Resource Endpoints (8-Tab Profile)
- `GET /api/v1/vehicles/<id>`: Full vehicle specification, assigned owner, and current condition.
- `PUT /api/v1/vehicles/<id>`: Update vehicle properties, mileage, or operational status.
- `GET /api/v1/vehicles/<id>/history`: Complete chronologically ordered service history records.
- `GET /api/v1/vehicles/<id>/replacements`: Component replacement audit trail and part warranties.
- `GET /api/v1/vehicles/<id>/usage`: Historical daily mileage, engine hours, and fuel telemetry.
- `GET /api/v1/vehicles/<id>/costs`: Aggregate maintenance spend categorized by parts, labor, and fuel.
- `GET /api/v1/vehicles/<id>/documents`: Digital compliance document records (PUC, Insurance, RC).
- `GET /api/v1/vehicles/<id>/schedules`: Future preventive maintenance tasks and inspection due dates.

---

## 5. Owners & Fleets

### 5.1 List Owners
- **Endpoint:** `GET /api/v1/owners`
- **Access:** Authenticated
- **Response `200 OK`:** Returns list of individual and corporate fleet owners with count of registered vehicles.

### 5.2 Create Owner
- **Endpoint:** `POST /api/v1/owners`
- **Access:** `ADMIN`, `FLEET_MANAGER`
- **Request Body:**
  ```json
  {
    "name": "Mahindra Logistics West Fleet",
    "owner_type": "CORPORATE",
    "email": "fleet.mumbai@mahindralogistics.com",
    "phone": "+91 22 2490 1441",
    "city": "Mumbai",
    "state": "Maharashtra",
    "pincode": "400018"
  }
  ```

---

## 6. Vehicle Telemetry & Usage Logs

### 6.1 Record Usage Entry
- **Endpoint:** `POST /api/v1/usage`
- **Access:** `ADMIN`, `FLEET_MANAGER`, `MECHANIC`, `VEHICLE_OWNER`
- **Validation:** `odometer_reading` cannot be less than current odometer. If higher, updates vehicle's `current_odometer`.
- **Request Body:**
  ```json
  {
    "vehicle_id": 1,
    "recorded_date": "2026-10-29",
    "odometer_reading": 84550,
    "distance_traveled": 350.0,
    "engine_hours": 7.5,
    "fuel_consumed": 92.4,
    "usage_category": "HIGHWAY"
  }
  ```
- **Response `201 Created`:** Records usage and updates vehicle lifetime odometer.

---

## 7. Service Records & Work Orders

### 7.1 Create Work Order / Service Entry
- **Endpoint:** `POST /api/v1/service-records`
- **Access:** `ADMIN`, `FLEET_MANAGER`, `SERVICE_MANAGER`, `MECHANIC`
- **Request Body:**
  ```json
  {
    "vehicle_id": 1,
    "service_center_id": 1,
    "mechanic_id": 2,
    "service_type": "PREVENTIVE",
    "reported_problem": "Scheduled 80k km differential oil and brake inspection",
    "start_date": "2026-10-29T09:00:00",
    "odometer_reading": 84550,
    "labor_cost": 2500.0,
    "parts_cost": 6400.0,
    "other_charges": 350.0,
    "status": "IN_PROGRESS"
  }
  ```
- **Response `201 Created`**: Returns created record and sets vehicle status to `IN_SERVICE`.

### 7.2 Complete Service Work Order
- **Endpoint:** `POST /api/v1/service-records/<id>/complete`
- **Access:** `ADMIN`, `SERVICE_MANAGER`, `MECHANIC`
- **Request Body:**
  ```json
  {
    "work_performed": "Replaced differential lubricant and brake linings. Flushed pneumatic system.",
    "labor_cost": 2500.0,
    "parts_cost": 6400.0,
    "next_service_km": 95000,
    "next_service_date": "2027-01-25"
  }
  ```
- **Behavior:** Calculates total cost, sets record status to `COMPLETED`, restores vehicle status to `ACTIVE`, and sets `completion_date`.

---

## 8. Predictive Risk Engine & Health

### 8.1 Evaluate Single Vehicle Risk
- **Endpoint:** `POST /api/v1/predictions/assess`
- **Access:** Authenticated
- **Request Body:** `{"vehicle_id": 1}`
- **Response `200 OK`:**
  ```json
  {
    "vehicle_id": 1,
    "predictions": [
      {
        "component_name": "Brake System",
        "risk_score": 78.4,
        "risk_category": "HIGH",
        "recommended_action": "Schedule disc & pad overhaul within 1,200 km",
        "urgency": "IMMEDIATE",
        "days_to_service": 14,
        "contributing_factors": [
          "18,400 km traveled since last replacement (recommended interval: 20,000 km)",
          "High frequency of hard stop cycles in telemetry"
        ]
      }
    ]
  }
  ```

### 8.2 Batch Fleet Risk Assessment
- **Endpoint:** `POST /api/v1/predictions/batch-assess`
- **Access:** `ADMIN`, `FLEET_MANAGER`, `SERVICE_MANAGER`
- **Behavior:** Scans all active vehicles in the database, applies the weighted risk formula across all components, creates alerts for any high/critical risks, and returns summary stats.

---

## 9. Spare Parts & Inventory Management

### 9.1 Issue Stock for Work Order
- **Endpoint:** `POST /api/v1/inventory/issue`
- **Access:** `ADMIN`, `INVENTORY_MANAGER`, `SERVICE_MANAGER`, `MECHANIC`
- **Concurrency & Validation:** Employs `SELECT FOR UPDATE` pessimistic locking. If `quantity > available`, aborts transaction and returns `409 Conflict`.
- **Request Body:**
  ```json
  {
    "spare_part_id": 4,
    "service_center_id": 1,
    "quantity": 2,
    "service_record_id": 12,
    "reason": "Issued for heavy duty brake overhaul"
  }
  ```
- **Response `200 OK`**: Returns remaining stock count and automatically triggers a low-stock alert if remaining count $\le$ part reorder threshold.

### 9.2 Receive Restock Delivery
- **Endpoint:** `POST /api/v1/inventory/receive`
- **Access:** `ADMIN`, `INVENTORY_MANAGER`
- **Request Body:**
  ```json
  {
    "spare_part_id": 4,
    "service_center_id": 1,
    "quantity": 25,
    "unit_cost": 2400.0,
    "batch_number": "BAT-2026-OCT-88"
  }
  ```
- **Behavior:** Increments inventory, logs `StockMovement` entry, and automatically resolves any active `LOW_STOCK` alerts for that part and hub.

### 9.3 Record Part Replacement
- **Endpoint:** `POST /api/v1/spare-parts/replacements`
- **Access:** `ADMIN`, `FLEET_MANAGER`, `SERVICE_MANAGER`, `MECHANIC`
- **Request Body:**
  ```json
  {
    "vehicle_id": 1,
    "spare_part_id": 4,
    "component_id": 2,
    "service_record_id": 12,
    "mechanic_id": 1,
    "quantity": 2,
    "reason": "PREVENTIVE"
  }
  ```

---

## 10. Operations Hub (Centers, Mechanics, Suppliers)

- `GET /api/v1/operations/service-centers`: List all maintenance hubs with active bay capacities.
- `GET /api/v1/operations/mechanics`: List mechanics with current active job assignments and specialization tags.
- `GET /api/v1/operations/suppliers`: List registered parts vendors and contact details.
- `GET /api/v1/operations/components`: List standard vehicle subsystem catalog.

---

## 11. Documents Vault

### 11.1 Upload Vehicle Document
- **Endpoint:** `POST /api/v1/documents`
- **Access:** Authenticated
- **Content-Type:** `multipart/form-data`
- **Fields:**
  - `file`: Binary file payload (PDF, JPG, PNG)
  - `vehicle_id`: Target vehicle ID
  - `document_type`: `REGISTRATION`, `INSURANCE`, `PUC`, `FITNESS`, `PERMIT`, `SERVICE_INVOICE`
  - `document_number`: Unique reference code
  - `expiry_date`: Optional ISO date
- **Security:** Validates extension against whitelist, computes SHA-256 integrity hash, uses sanitized secure UUID filenames.

### 11.2 Secure Document Retrieval
- **Endpoint:** `GET /api/v1/documents/<id>/download`
- **Access:** Authenticated (Enforces ownership isolation)
- **Response:** Binary file stream with `Content-Disposition: attachment`.

---

## 12. Alerts & Notifications

- `GET /api/v1/alerts`: List alerts with optional filters (`is_resolved=false`, `severity=CRITICAL`).
- `PATCH /api/v1/alerts/<id>/read`: Mark individual alert notification as acknowledged.
- `POST /api/v1/alerts/<id>/resolve`: Mark alert as formally resolved with resolution timestamp.

---

## 13. Reports & Sanitized CSV Export

- `GET /api/v1/reports/summary`: High level cost breakdown across labor, parts, and fuel.
- `GET /api/v1/reports/monthly-costs`: Monthly expenditure aggregation for charting.
- `GET /api/v1/reports/fuel-efficiency`: Kilometers per liter analysis by vehicle category.
- `GET /api/v1/reports/component-costs`: Expenditure distribution by vehicle component.
- `GET /api/v1/reports/service-performance`: Average turnaround times and mechanic throughput.
- `GET /api/v1/reports/export/services-csv`: Downloads service history CSV.
- `GET /api/v1/reports/export/expenses-csv`: Downloads fleet expense breakdown CSV.
  - *Formula Injection Mitigation (CVE-2014-3524):* Any cell starting with `=, +, -, @` is prepended with a single quote `'` to prevent command execution in Excel/Sheets.

---

## 14. RBAC Permission Matrix

| Endpoint Group | ADMIN | FLEET_MGR | SERVICE_MGR | MECHANIC | INVENTORY_MGR | VEHICLE_OWNER |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Auth & Profiles | Full | Full | Full | Full | Full | Own Profile |
| Vehicles View | All | All | All | All | All | Own Only |
| Vehicles Create/Edit | Full | Full | Read | Read | Read | Read |
| Service Records View | All | All | All | Center | Center | Own Only |
| Service Records Create/Edit| Full | Full | Full | Assigned | Read | None |
| Inventory View | Full | Full | Full | Hub | Full | None |
| Inventory Issue/Receive | Full | None | Full | Issue Only | Full | None |
| Risk Predictions View | Full | Full | Full | Full | Full | Own Only |
| Document Download | Full | Full | Full | Full | Full | Own Only |
| User Administration | Full | None | None | None | None | None |
| Audit Trail | Full | Read | None | None | None | None |

