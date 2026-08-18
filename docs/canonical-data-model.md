# Canonical Data Model

<!-- Generated from model/*.json by `python -m mdm.cli docs`. Edit the model, not this file. -->

Canonical, standards-aligned model for airport master and reference data. This file is the single source of truth: physical DDL, data-quality rules, the REST contract and the published business glossary are all generated from it.

## Subject areas

| Area | Entities | Steward | Definition |
| --- | --- | --- | --- |
| **Global Reference Data** | 18 | Reference Data Steward | Externally standardised code lists syndicated from ISO, ICAO, IATA and IANA. The airport consumes but never authors these values. |
| **Aerodrome Infrastructure** | 19 | Airport Operations Data Steward | The physical and operational estate of the aerodrome: movement area, terminals and passenger-processing resources, modelled on AIXM 5.1 and the ACRIS semantic model. |
| **Business Partner** | 3 | Commercial Data Steward | Legal and operating parties the airport deals with, and their operating presence at the aerodrome. |
| **Operational Reference** | 3 | Airport Operations Data Steward | Rules and catalogues that govern how resources are allocated and services are delivered. |

## Global Reference Data

```mermaid
erDiagram
    aerodrome_reference_code {
        string code PK
    }
    aircraft_type {
        string icao_type_designator PK
        code wake_turbulence_category FK
        code aerodrome_reference_code FK
    }
    airline {
        string icao_designator PK
        code country FK
    }
    airport {
        string icao_code PK
        code country FK
        code time_zone FK
    }
    baggage_status_code {
        string code PK
    }
    country {
        string iso_alpha_2 PK
        code default_currency FK
    }
    currency {
        string iso_code PK
    }
    delay_code {
        string code PK
    }
    language {
        string iso_code PK
    }
    movement_type {
        string code PK
    }
    season {
        string code PK
    }
    service_type {
        string code PK
    }
    slot_coordination_level {
        string code PK
    }
    surface_composition {
        string code PK
    }
    time_zone {
        string tz_name PK
    }
    traffic_type {
        string code PK
    }
    unit_of_measure {
        string common_code PK
    }
    wake_turbulence_category {
        string code PK
    }
    wake_turbulence_category ||--o{ aircraft_type : "wake_turbulence_category"
    aerodrome_reference_code ||--o{ aircraft_type : "aerodrome_reference_code"
    country |o--o{ airline : "country"
    country ||--o{ airport : "country"
    time_zone |o--o{ airport : "time_zone"
    currency |o--o{ country : "default_currency"
```

| Entity | Class | Change control | Standard | Natural key |
| --- | --- | --- | --- | --- |
| `aerodrome_reference_code` | reference | SYNDICATED | ICAO-ANNEX-14 | code |
| `aircraft_type` | reference | SYNDICATED | ICAO-DOC-8643 | icao_type_designator |
| `airline` | reference | SYNDICATED | IATA-RES-762 | icao_designator |
| `airport` | reference | SYNDICATED | ICAO-DOC-7910 | icao_code |
| `baggage_status_code` | reference | SYNDICATED | IATA-RP-1745 | code |
| `country` | reference | SYNDICATED | ISO-3166-1 | iso_alpha_2 |
| `currency` | reference | SYNDICATED | ISO-4217 | iso_code |
| `delay_code` | reference | SYNDICATED | IATA-AHM-730 | code |
| `language` | reference | SYNDICATED | ISO-639-1 | iso_code |
| `movement_type` | reference | SYNDICATED | ACRIS | code |
| `season` | reference | SYNDICATED | IATA-WSG | code |
| `service_type` | reference | SYNDICATED | IATA-SSIM | code |
| `slot_coordination_level` | reference | SYNDICATED | IATA-WSG | code |
| `surface_composition` | reference | SYNDICATED | AIXM-5.1 | code |
| `time_zone` | reference | SYNDICATED | IANA-TZ | tz_name |
| `traffic_type` | reference | SYNDICATED | ACRIS | code |
| `unit_of_measure` | reference | SYNDICATED | UNECE-REC20 | common_code |
| `wake_turbulence_category` | reference | SYNDICATED | ICAO-DOC-4444 | code |

## Aerodrome Infrastructure

```mermaid
erDiagram
    aerodrome {
        string icao_code PK
        code country FK
        code time_zone FK
        code aerodrome_reference_code FK
        code slot_coordination_level FK
        ref operator_organization FK
    }
    aircraft_stand {
        ref apron PK
        string designator PK
        code max_aerodrome_reference_code FK
    }
    apron {
        ref aerodrome PK
        string designator PK
        code surface_composition FK
    }
    baggage_make_up_unit {
        ref terminal PK
        string designator PK
    }
    baggage_reclaim_unit {
        ref terminal PK
        string designator PK
    }
    boarding_gate {
        ref pier PK
        string designator PK
    }
    border_control_post {
        ref terminal PK
        string designator PK
    }
    car_park {
        ref aerodrome PK
        string code PK
    }
    check_in_desk {
        ref terminal PK
        string designator PK
    }
    de_icing_pad {
        ref aerodrome PK
        string designator PK
        code max_aerodrome_reference_code FK
    }
    gate_stand_association {
        ref boarding_gate PK
        ref aircraft_stand PK
    }
    lounge {
        ref pier PK
        string code PK
        ref operator_organization FK
    }
    pier {
        ref terminal PK
        string code PK
    }
    runway {
        ref aerodrome PK
        string designator PK
        code surface_composition FK
        code aerodrome_reference_code FK
    }
    runway_direction {
        ref runway PK
        string designator PK
    }
    security_checkpoint {
        ref terminal PK
        string designator PK
    }
    stand_aircraft_compatibility {
        ref aircraft_stand PK
        code aircraft_type PK
    }
    taxiway {
        ref aerodrome PK
        string designator PK
        code surface_composition FK
    }
    terminal {
        ref aerodrome PK
        string code PK
    }
    apron ||--o{ aircraft_stand : "apron"
    aerodrome ||--o{ apron : "aerodrome"
    terminal ||--o{ baggage_make_up_unit : "terminal"
    terminal ||--o{ baggage_reclaim_unit : "terminal"
    pier ||--o{ boarding_gate : "pier"
    terminal ||--o{ border_control_post : "terminal"
    aerodrome ||--o{ car_park : "aerodrome"
    terminal ||--o{ check_in_desk : "terminal"
    aerodrome ||--o{ de_icing_pad : "aerodrome"
    boarding_gate ||--o{ gate_stand_association : "boarding_gate"
    aircraft_stand ||--o{ gate_stand_association : "aircraft_stand"
    pier ||--o{ lounge : "pier"
    terminal ||--o{ pier : "terminal"
    aerodrome ||--o{ runway : "aerodrome"
    runway ||--o{ runway_direction : "runway"
    terminal ||--o{ security_checkpoint : "terminal"
    aircraft_stand ||--o{ stand_aircraft_compatibility : "aircraft_stand"
    aerodrome ||--o{ taxiway : "aerodrome"
    aerodrome ||--o{ terminal : "aerodrome"
```

| Entity | Class | Change control | Standard | Natural key |
| --- | --- | --- | --- | --- |
| `aerodrome` | master | GOVERNED | AIXM-5.1 | icao_code |
| `aircraft_stand` | master | GOVERNED | AIXM-5.1 | apron, designator |
| `apron` | master | GOVERNED | AIXM-5.1 | aerodrome, designator |
| `baggage_make_up_unit` | master | STEWARDED | ACRIS | terminal, designator |
| `baggage_reclaim_unit` | master | STEWARDED | ACRIS | terminal, designator |
| `boarding_gate` | master | GOVERNED | ACRIS | pier, designator |
| `border_control_post` | master | GOVERNED | ICAO-DOC-9303 | terminal, designator |
| `car_park` | master | STEWARDED | ACRIS | aerodrome, code |
| `check_in_desk` | master | STEWARDED | ACRIS | terminal, designator |
| `de_icing_pad` | master | GOVERNED | AIXM-5.1 | aerodrome, designator |
| `gate_stand_association` | master | GOVERNED | ACRIS | boarding_gate, aircraft_stand |
| `lounge` | master | STEWARDED | ACRIS | pier, code |
| `pier` | master | GOVERNED | ACRIS | terminal, code |
| `runway` | master | GOVERNED | AIXM-5.1 | aerodrome, designator |
| `runway_direction` | master | GOVERNED | AIXM-5.1 | runway, designator |
| `security_checkpoint` | master | GOVERNED | ACRIS | terminal, designator |
| `stand_aircraft_compatibility` | master | GOVERNED | ICAO-ANNEX-14 | aircraft_stand, aircraft_type |
| `taxiway` | master | GOVERNED | AIXM-5.1 | aerodrome, designator |
| `terminal` | master | GOVERNED | ACRIS | aerodrome, code |

## Business Partner

```mermaid
erDiagram
    airline_operation {
        ref aerodrome PK
        code airline PK
        ref organization FK
        ref home_terminal FK
        ref preferred_pier FK
        ref default_ground_handler FK
    }
    handling_licence {
        ref aerodrome PK
        ref organization PK
        code handling_service PK
    }
    organization {
        string organization_code PK
        code airline FK
        code country_of_registration FK
        code billing_currency FK
    }
    organization |o--o{ airline_operation : "organization"
    organization |o--o{ airline_operation : "default_ground_handler"
    organization ||--o{ handling_licence : "organization"
```

| Entity | Class | Change control | Standard | Natural key |
| --- | --- | --- | --- | --- |
| `airline_operation` | master | STEWARDED | ACRIS | aerodrome, airline |
| `handling_licence` | master | GOVERNED | IATA-AHM-810 | aerodrome, organization, handling_service |
| `organization` | master | STEWARDED | ACRIS | organization_code |

## Operational Reference

```mermaid
erDiagram
    handling_service {
        string section_code PK
    }
    operating_hours {
        string resource_entity PK
        string resource_mdm_id PK
        integer day_of_week PK
        integer sequence_no PK
    }
    source_system {
        string system_code PK
        ref owner_organization FK
    }
```

| Entity | Class | Change control | Standard | Natural key |
| --- | --- | --- | --- | --- |
| `handling_service` | reference | SYNDICATED | IATA-AHM-810 | section_code |
| `operating_hours` | master | STEWARDED | ACRIS | resource_entity, resource_mdm_id, day_of_week, sequence_no |
| `source_system` | reference | STEWARDED | ACRIS | system_code |

## Cross-area references

References that cross a subject-area boundary are where governance friction actually appears, because the two sides answer to different stewards.

| From | Attribute | To | Mandatory |
| --- | --- | --- | --- |
| `aerodrome` | `country` | `country` | yes |
| `aerodrome` | `time_zone` | `time_zone` | yes |
| `aerodrome` | `aerodrome_reference_code` | `aerodrome_reference_code` | yes |
| `aerodrome` | `slot_coordination_level` | `slot_coordination_level` | yes |
| `aerodrome` | `operator_organization` | `organization` | no |
| `aircraft_stand` | `max_aerodrome_reference_code` | `aerodrome_reference_code` | yes |
| `airline_operation` | `aerodrome` | `aerodrome` | yes |
| `airline_operation` | `airline` | `airline` | yes |
| `airline_operation` | `home_terminal` | `terminal` | yes |
| `airline_operation` | `preferred_pier` | `pier` | no |
| `apron` | `surface_composition` | `surface_composition` | yes |
| `de_icing_pad` | `max_aerodrome_reference_code` | `aerodrome_reference_code` | yes |
| `handling_licence` | `aerodrome` | `aerodrome` | yes |
| `handling_licence` | `handling_service` | `handling_service` | yes |
| `lounge` | `operator_organization` | `organization` | no |
| `organization` | `airline` | `airline` | no |
| `organization` | `country_of_registration` | `country` | yes |
| `organization` | `billing_currency` | `currency` | no |
| `runway` | `surface_composition` | `surface_composition` | yes |
| `runway` | `aerodrome_reference_code` | `aerodrome_reference_code` | yes |
| `source_system` | `owner_organization` | `organization` | no |
| `stand_aircraft_compatibility` | `aircraft_type` | `aircraft_type` | yes |
| `taxiway` | `surface_composition` | `surface_composition` | yes |
