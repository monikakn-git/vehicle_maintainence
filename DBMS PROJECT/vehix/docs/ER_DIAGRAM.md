# VEHIX — Entity-Relationship (ER) Diagram
**Notation**: Crow's Foot Notation (Mermaid Markdown)  
**Schema Level**: Physical 3NF Normalized Relational Model  

---

```mermaid
erDiagram
    users ||--o{ owners : "owns (1:N)"
    users ||--o{ audit_logs : "acts in (1:N)"
    users ||--o{ vehicle_documents : "uploads (1:N)"
    users ||--o{ alerts : "resolves (1:N)"

    owners ||--|{ vehicles : "owns (1:N)"

    service_centers ||--o{ vehicles : "home base (1:N)"
    service_centers ||--o{ mechanics : "employs (1:N)"
    service_centers ||--o{ service_records : "services at (1:N)"
    service_centers ||--o{ part_inventory : "stocks (1:N)"
    service_centers ||--o{ stock_movements : "records (1:N)"
    service_centers ||--o{ workload_summaries : "aggregates (1:N)"

    mechanics ||--o{ service_records : "assigned to (1:N)"
    mechanics ||--o{ part_replacements : "installs (1:N)"
    mechanics ||--o{ maintenance_schedules : "executes (1:N)"
    mechanics ||--o{ workload_summaries : "logged in (1:N)"

    vehicles ||--o{ service_records : "undergoes (1:N)"
    vehicles ||--o{ maintenance_records : "history (1:N)"
    vehicles ||--o{ part_replacements : "receives (1:N)"
    vehicles ||--o{ vehicle_usage : "telemetry (1:N)"
    vehicles ||--o{ maintenance_schedules : "scheduled for (1:N)"
    vehicles ||--o{ failure_predictions : "evaluated (1:N)"
    vehicles ||--o{ inspection_outcomes : "inspected (1:N)"
    vehicles ||--o{ vehicle_documents : "documents (1:N)"
    vehicles ||--o{ alerts : "triggers (1:N)"
    vehicles }|--|{ components : "vehicle_components"

    components ||--o{ failure_predictions : "predicts risk (1:N)"
    components ||--o{ maintenance_schedules : "targets (1:N)"
    components ||--o{ part_replacements : "replaces in (1:N)"
    components ||--o{ inspection_outcomes : "evaluates (1:N)"

    spare_parts ||--o{ part_inventory : "quantity in (1:N)"
    spare_parts ||--o{ stock_movements : "movement log (1:N)"
    spare_parts ||--o{ part_replacements : "installed as (1:N)"
    spare_parts }|--|{ suppliers : "part_suppliers"

    service_records ||--o{ maintenance_records : "generates (1:1)"
    service_records ||--o{ part_replacements : "consumes (1:N)"
    service_records ||--o{ inspection_outcomes : "includes (1:N)"

    users {
        bigint id PK
        string username UK
        string email UK
        string role
        boolean is_active
    }

    owners {
        bigint id PK
        bigint user_id FK
        string name
        string owner_type
    }

    vehicles {
        bigint id PK
        string registration_number UK
        string vin UK
        string make
        string model
        int current_odometer
        string status
        bigint owner_id FK
        bigint service_center_id FK
    }

    service_centers {
        bigint id PK
        string code UK
        string name
        int capacity
        string city
    }

    mechanics {
        bigint id PK
        string employee_id UK
        string name
        string specialization
        bigint service_center_id FK
    }

    components {
        bigint id PK
        string name
        string category
        int service_interval_km
        string criticality
    }

    spare_parts {
        bigint id PK
        string part_number UK
        string name
        decimal unit_cost
        int reorder_threshold
    }

    part_inventory {
        bigint id PK
        bigint spare_part_id FK
        bigint service_center_id FK
        int quantity
        int reserved_quantity
        string bin_location
    }

    service_records {
        bigint id PK
        bigint vehicle_id FK
        bigint service_center_id FK
        bigint mechanic_id FK
        string service_type
        decimal total_cost
        string status
        string invoice_number
    }

    failure_predictions {
        bigint id PK
        bigint vehicle_id FK
        bigint component_id FK
        string risk_category
        decimal risk_score
        text contributing_factors
        string suggested_service_window
    }
```
