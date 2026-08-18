# Data Quality Rule Catalogue

<!-- Generated from model/*.json by `python -m mdm.cli docs`. Edit the model, not this file. -->

Structural rules (`STRUCT-*`) and referential rules (`REF-*`) are derived automatically from the attribute declarations and are not listed individually. The rules below are the domain assertions declared in the model.

| Severity | Meaning |
| --- | --- |
| `ERROR` | Violation blocks publication. The record cannot reach ACTIVE. |
| `WARNING` | Violation is recorded and reported to the steward but does not block publication. |
| `INFO` | Advisory observation used for completeness and enrichment metrics. |

| Rule | Entity | Severity | Assertion | Rationale |
| --- | --- | --- | --- | --- |
| `ACT-001` | `aircraft_type` | ERROR | `wingspan_m > 0 and length_m > 0` | Physical dimensions are mandatory because stand compatibility cannot be derived without them. |
| `ACT-002` | `aircraft_type` | WARNING | `mtow_kg is not None` | Maximum take-off weight is required for aeronautical billing. |
| `AER-001` | `aerodrome` | ERROR | `-90 <= arp_latitude <= 90 and -180 <= arp_longitude <= 180` | The aerodrome reference point must be a valid WGS-84 coordinate. |
| `AER-002` | `aerodrome` | ERROR | `certificate_expiry_date is None or certificate_expiry_date > valid_from` | An aerodrome may not be published as active with an already-expired certificate. |
| `AER-003` | `aerodrome` | WARNING | `magnetic_variation_deg is not None` | Magnetic variation is needed to validate runway designators against true bearings. |
| `ALO-001` | `airline_operation` | WARNING | `minimum_connect_time_international_minutes is None or minimum_connect_time_domestic_minutes is None or minimum_connect_time_international_minutes >= minimum_connect_time_domestic_minutes` | An international connection crosses a border control and should not be shorter than the domestic equivalent. |
| `APT-001` | `airport` | ERROR | `(latitude is None) == (longitude is None)` | Latitude and longitude are only meaningful as a pair. |
| `APT-002` | `airport` | WARNING | `iata_code is not None` | An airport without an IATA identifier cannot be scheduled commercially and is unlikely to appear in airline feeds. |
| `ARC-001` | `aerodrome_reference_code` | ERROR | `wingspan_max_m > wingspan_min_m` | The wingspan band must be non-empty. |
| `ARC-002` | `aerodrome_reference_code` | ERROR | `code == str(code_number) + code_letter` | The composite code must agree with its two elements. |
| `ARL-001` | `airline` | WARNING | `iata_designator is not None` | An operator without an IATA designator cannot file commercial schedules through standard channels. |
| `BCP-001` | `border_control_post` | ERROR | `manned_booth_count + egate_count > 0` | A border control post must have at least one processing position. |
| `CKD-001` | `check_in_desk` | ERROR | `desk_type not in ('STANDARD', 'SELF_SERVICE_BAG_DROP', 'OVERSIZE_BAGGAGE') or has_baggage_belt` | A desk type that accepts hold baggage must be connected to the hold baggage system. |
| `CPK-001` | `car_park` | ERROR | `accessible_space_count is None or accessible_space_count <= space_count` | Accessible spaces are a subset of total spaces. |
| `CPK-002` | `car_park` | WARNING | `accessible_space_count is None or space_count == 0 or accessible_space_count / space_count >= 0.02` | Fewer than two percent accessible spaces is likely to fall short of accessibility obligations. |
| `CTY-001` | `country` | ERROR | `iso_alpha_2 == iso_alpha_2.upper()` | ISO alpha-2 codes are exchanged in upper case. |
| `CTY-002` | `country` | WARNING | `default_currency is not None` | A default currency should be present to support commercial pricing. |
| `CUR-001` | `currency` | ERROR | `0 <= minor_unit <= 4` | ISO 4217 minor units range from zero to four digits. |
| `GAT-001` | `boarding_gate` | WARNING | `hold_room_capacity_pax is None or hold_room_capacity_pax >= 40` | A hold room below forty passengers cannot serve any commercial aircraft type and is likely a data error. |
| `HSV-001` | `handling_service` | ERROR | `all(part.isdigit() for part in section_code.split('.'))` | An SGHA section code is a section number, optionally followed by a dot and a sub-section number. |
| `LIC-001` | `handling_licence` | ERROR | `licence_end_date > licence_start_date` | A licence must end after it begins. |
| `OPH-001` | `operating_hours` | ERROR | `is_24_hour or open_time != close_time` | An interval of zero length is not a valid operating period. |
| `ORG-001` | `organization` | ERROR | `'AIRLINE' not in organization_roles or airline is not None` | An organisation acting as an airline must be linked to its airline reference record, otherwise flights cannot be attributed to a billable party. |
| `ORG-002` | `organization` | WARNING | `legal_entity_identifier is not None` | A Legal Entity Identifier materially improves duplicate detection across finance and operations systems. |
| `ORG-003` | `organization` | WARNING | `primary_contact_email is not None or primary_contact_phone is not None` | At least one operational contact route must be held for disruption management. |
| `RWD-001` | `runway_direction` | ERROR | `toda_m >= tora_m` | Take-off distance available includes the take-off run available plus any clearway, so it can never be shorter. |
| `RWD-002` | `runway_direction` | ERROR | `asda_m >= tora_m` | Accelerate-stop distance available includes the take-off run available plus any stopway, so it can never be shorter. |
| `RWD-003` | `runway_direction` | ERROR | `lda_m <= tora_m` | Landing distance available cannot exceed the take-off run available on the same direction. |
| `RWD-004` | `runway_direction` | WARNING | `abs(((true_bearing_deg / 10.0) - int(designator[:2])) % 36) <= 2 or abs(((true_bearing_deg / 10.0) - int(designator[:2])) % 36) >= 34` | The direction designator should agree with the bearing to within about twenty degrees once magnetic variation is allowed for. A larger gap usually means the designator was not updated after a magnetic model revision. |
| `RWD-005` | `runway_direction` | WARNING | `approach_category == 'NONE' or has_approach_lighting` | An instrument approach without approach lighting will attract far higher visibility minima. |
| `RWY-001` | `runway` | ERROR | `length_m >= 500 and width_m >= 15` | Runway dimensions below these values are implausible for a commercial aerodrome and indicate a unit or data entry error. |
| `RWY-002` | `runway` | WARNING | `pcn is not None` | Pavement classification is required before an aircraft compatibility assessment can be made. |
| `SAC-001` | `stand_aircraft_compatibility` | ERROR | `is_permitted or condition == 'NONE'` | A prohibition cannot carry an operating condition. |
| `SEA-001` | `season` | ERROR | `end_date > start_date` | A season must end after it starts. |
| `SEC-001` | `security_checkpoint` | WARNING | `throughput_pax_per_hour is None or lane_count == 0 or 100 <= throughput_pax_per_hour / lane_count <= 400` | Declared throughput per lane outside roughly one hundred to four hundred passengers an hour is implausible and should be re-derived. |
| `STD-001` | `aircraft_stand` | ERROR | `stand_type != 'CONTACT' or boarding_bridge_count >= 1` | A contact stand must have at least one passenger boarding bridge, otherwise it is a remote stand. |
| `STD-002` | `aircraft_stand` | ERROR | `stand_type != 'REMOTE' or boarding_bridge_count == 0` | A remote stand cannot have a passenger boarding bridge. |
| `STD-003` | `aircraft_stand` | ERROR | `not is_mars or mars_sibling_designators` | A MARS stand must name the stands it is mutually exclusive with, or the allocation engine cannot prevent a double booking. |
| `STD-004` | `aircraft_stand` | WARNING | `max_wingspan_m <= max_length_m * 1.35` | A stand accepting a wingspan far greater than its length is unusual and should be confirmed against the stand drawing. |
| `STD-005` | `aircraft_stand` | INFO | `has_fixed_electrical_ground_power and has_preconditioned_air` | Stands lacking fixed power and preconditioned air force auxiliary power unit running, which carries an emissions and noise penalty. |
| `SVC-001` | `service_type` | ERROR | `not is_scheduled or carries_passengers or carries_cargo` | A scheduled service must carry passengers, cargo or both. Non-revenue types such as positioning, test and training flights legitimately carry neither. |
| `TRM-001` | `terminal` | WARNING | `design_capacity_pax_peak_hour is None or design_capacity_pax_year is None or design_capacity_pax_peak_hour * 2000 <= design_capacity_pax_year * 3` | Peak hour and annual design capacities should be of a plausible relative magnitude. |
| `TWY-001` | `taxiway` | ERROR | `(max_code_letter in ('A','B') and width_m >= 10.5) or (max_code_letter == 'C' and width_m >= 15) or (max_code_letter in ('D','E') and width_m >= 23) or (max_code_letter == 'F' and width_m >= 25)` | Taxiway width must meet the ICAO Annex 14 minimum for its declared code letter. |
| `UOM-001` | `unit_of_measure` | ERROR | `si_factor is None or si_factor > 0` | A conversion factor must be strictly positive. |

## Automatically derived rules

| Rule | Applies to | Meaning |
| --- | --- | --- |
| `STRUCT-NOTNULL` | every mandatory attribute | The value is present. |
| `STRUCT-LENGTH` | every attribute with a declared length | The value fits. |
| `STRUCT-PATTERN` | every attribute with a declared format | The value matches the format the citing standard requires. |
| `STRUCT-ENUM` | every attribute with a permitted value set | The value is one of them. |
| `STRUCT-MIN` / `STRUCT-MAX` | every bounded numeric attribute | The value is in range. |
| `STRUCT-TEMPORAL` | every record | The business validity window is non-empty. |
| `STRUCT-OVERLAP` | every record | Two versions of one record never claim the same business date. |
| `REF-UNRESOLVED` | every reference | The referent has a published version overlapping the referring record's validity window. |
| `REF-DEPRECATED` | every reference | The referent is not deprecated. |
