# Airport Reference Data Business Glossary

<!-- Generated from model/*.json by `python -m mdm.cli docs`. Edit the model, not this file. -->

Model **Airport Canonical Reference Data Model** version **1.0.0**, owned by Airport Data Governance Office.

Every term below is the *canonical* term. Where a source system uses a different label, the mapping is recorded in the crosswalk, not by renaming the term here. Where a term is fixed by an external standard, the standard is cited and the airport does not redefine it.

## Contents

- [Global Reference Data](#global-reference-data)
- [Aerodrome Infrastructure](#aerodrome-infrastructure)
- [Business Partner](#business-partner)
- [Operational Reference](#operational-reference)

## Global Reference Data

Externally standardised code lists syndicated from ISO, ICAO, IATA and IANA. The airport consumes but never authors these values.

**Accountable steward:** Reference Data Steward  
**Entities:** 18

### Aerodrome Reference Code

The ICAO Annex 14 code, made of a code number for reference field length and a code letter for wingspan and main gear span. It is the common currency in which aircraft requirements and infrastructure capability are both expressed, so compatibility becomes a comparison rather than a judgement.

**Canonical name:** `aerodrome_reference_code`  
**Physical table:** `ref_aerodrome_reference_code`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ICAO Annex 14 Aerodromes, Volume I Aerodrome Design and Operations (ICAO)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Reference Code | string | yes | — | Concatenated code number and code letter, for example 4E. format `^[1-4][A-F]$` |
| `code_number` | Code Number | integer | yes | ICAO-ANNEX-14 | Element 1 of the reference code, derived from the aeroplane reference field length. |
| `code_letter` | Code Letter | string | yes | ICAO-ANNEX-14 | Element 2 of the reference code, derived from wingspan and outer main gear wheel span. format `^[A-F]$` |
| `wingspan_min_m` | Wingspan Lower Bound | decimal [MTR] | yes | — | Inclusive lower bound of the wingspan band for the code letter, in metres. |
| `wingspan_max_m` | Wingspan Upper Bound | decimal [MTR] | yes | — | Exclusive upper bound of the wingspan band for the code letter, in metres. |
| `reference_field_length_min_m` | Reference Field Length Lower Bound | decimal [MTR] | yes | — | Inclusive lower bound of the aeroplane reference field length band for the code number, in metres. |
| `example_aircraft` | Representative Aircraft | string | no | — | Well-known aircraft in this code, given to make the band tangible to non-specialist users. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `ARC-001` | ERROR | `wingspan_max_m > wingspan_min_m` | The wingspan band must be non-empty. |
| `ARC-002` | ERROR | `code == str(code_number) + code_letter` | The composite code must agree with its two elements. |

### Aircraft Type

A model of aircraft, characterised by the physical and performance attributes that determine which infrastructure at the aerodrome can accept it.

**Canonical name:** `aircraft_type`  
**Physical table:** `ref_aircraft_type`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ICAO Doc 8643 Aircraft Type Designators (ICAO)  
**Natural key:** `icao_type_designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `icao_type_designator` | ICAO Aircraft Type Designator | string | yes | ICAO-DOC-8643 | Designator assigned in ICAO Doc 8643 and filed in item 9 of the ATC flight plan, for example A20N or B78X. format `^[A-Z0-9]{2,4}$` |
| `iata_type_code` | IATA Aircraft Type Code | string | no | IATA-SSIM | Three-character code used in commercial schedules and reservation systems. Its granularity differs from the ICAO designator, so the two are related many-to-many in general and must be mapped, never equated. format `^[A-Z0-9]{3}$` |
| `manufacturer` | Manufacturer | string | yes | — | Aircraft manufacturer. |
| `model_name` | Model Name | string | yes | — | Commercial model name of the aircraft. |
| `wake_turbulence_category` | Wake Turbulence Category | code &rarr; `wake_turbulence_category` | yes | ICAO-DOC-4444 | Category determining wake turbulence separation minima behind this aircraft. |
| `aerodrome_reference_code` | Aerodrome Reference Code | code &rarr; `aerodrome_reference_code` | yes | ICAO-ANNEX-14 | Annex 14 code element combination the aircraft requires. This is the single attribute that drives stand, taxiway and runway compatibility. |
| `wingspan_m` | Wingspan | decimal [MTR] | yes | ICAO-ANNEX-14 | Maximum wingspan in metres. Compared against stand and taxiway clearances. |
| `length_m` | Overall Length | decimal [MTR] | yes | — | Overall fuselage length in metres. Compared against stand depth. |
| `outer_main_gear_span_m` | Outer Main Gear Wheel Span | decimal [MTR] | no | ICAO-ANNEX-14 | Distance between the outer edges of the main gear wheels, the second element of the Annex 14 code letter determination. |
| `mtow_kg` | Maximum Take-Off Weight | decimal [KGM] | no | — | Maximum certificated take-off mass in kilograms. Drives pavement classification checks and landing charges. |
| `typical_seats` | Typical Seat Count | integer | no | — | Representative single-configuration seat count, used for gate lounge and reclaim unit sizing. |
| `engine_type` | Engine Type | code | no | — | Propulsion type, which affects stand blast requirements and noise treatment. one of `JET`, `TURBOPROP`, `PISTON`, `ELECTRIC` |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `ACT-001` | ERROR | `wingspan_m > 0 and length_m > 0` | Physical dimensions are mandatory because stand compatibility cannot be derived without them. |
| `ACT-002` | WARNING | `mtow_kg is not None` | Maximum take-off weight is required for aeronautical billing. |

### Airline

An aircraft operating agency. Held as reference data keyed on its ICAO designator; its commercial relationship with this airport is held separately as an Airline Operation.

**Canonical name:** `airline`  
**Physical table:** `ref_airline`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IATA Resolution 762 Airline Designators (IATA)  
**Natural key:** `icao_designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `icao_designator` | ICAO Airline Designator | string | yes | ICAO-DOC-8585 | Three-letter designator assigned in ICAO Doc 8585. Unique and non-recycled within an operator's life, which makes it the correct master key. format `^[A-Z]{3}$` |
| `iata_designator` | IATA Airline Designator | string | no | IATA-RES-762 | Two-character designator assigned under IATA Resolution 762, optionally with a controlled duplicate suffix. IATA recycles these codes after an operator ceases, so it must never be the master key. format `^[A-Z0-9]{2}[A-Z]?$` |
| `name` | Airline Name | string | yes | — | Trading name of the operator. |
| `call_sign` | Radio Telephony Call Sign | string | no | ICAO-DOC-8585 | Telephony designator used by air traffic control to address the operator. |
| `country` | Country of Registration | code &rarr; `country` | no | — | State that issued the operator's air operator certificate. |
| `accounting_prefix` | Accounting Prefix | string | no | IATA-RES-762 | Three-digit numeric prefix identifying the carrier on traffic documents and interline settlement. format `^[0-9]{3}$` |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `ARL-001` | WARNING | `iata_designator is not None` | An operator without an IATA designator cannot file commercial schedules through standard channels. |

### Airport

Any aerodrome worldwide that may appear as an origin, destination or alternate on a flight handled at this airport. Distinct from the Aerodrome entity, which describes this airport's own estate in full detail.

**Canonical name:** `airport`  
**Physical table:** `ref_airport`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ICAO Doc 7910 Location Indicators (ICAO)  
**Natural key:** `icao_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `icao_code` | ICAO Location Indicator | string | yes | ICAO-DOC-7910 | Four-letter location indicator assigned by ICAO in Doc 7910. Globally unique and the preferred key for operational and air traffic exchanges. format `^[A-Z]{4}$` |
| `iata_code` | IATA Location Identifier | string | no | IATA-RES-763 | Three-character location identifier assigned by IATA under Resolution 763. Used in commercial schedules, ticketing and baggage tags. Not every aerodrome has one, so it must never be used as the sole key. format `^[A-Z]{3}$` |
| `name` | Airport Name | string | yes | — | Published name of the airport. |
| `city_name` | Served City Name | string | no | — | Name of the city or metropolitan area the airport serves. |
| `iata_city_code` | IATA City Code | string | no | IATA-RES-763 | Three-character identifier of the served metropolitan area. Differs from the airport identifier where a city has several airports. format `^[A-Z]{3}$` |
| `country` | Country | code &rarr; `country` | yes | — | Country in which the airport is located, determining border and customs treatment of flights to and from it. |
| `time_zone` | Time Zone | code &rarr; `time_zone` | no | — | IANA time zone governing local time at the airport. |
| `latitude` | Latitude | latitude | no | — | Latitude of the aerodrome reference point in decimal degrees, WGS-84. |
| `longitude` | Longitude | longitude | no | — | Longitude of the aerodrome reference point in decimal degrees, WGS-84. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `APT-001` | ERROR | `(latitude is None) == (longitude is None)` | Latitude and longitude are only meaningful as a pair. |
| `APT-002` | WARNING | `iata_code is not None` | An airport without an IATA identifier cannot be scheduled commercially and is unlikely to appear in airline feeds. |

### Baggage Status Code

A milestone in a bag's journey, normalised from the baggage handling events exchanged in IATA Recommended Practice 1745 messages. The airport's baggage handling system and the airline departure control systems must agree on this vocabulary for reconciliation to work; the codes below are the airport's normalised set, mapped to the message-level values on ingest.

**Canonical name:** `baggage_status_code`  
**Physical table:** `ref_baggage_status_code`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IATA Recommended Practice 1745 Baggage Information Messages (IATA)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Status Code | string | yes | — | Normalised baggage milestone code, for example CHECKED_IN or LOADED. |
| `name` | Status Name | string | yes | — | Name of the baggage status. |
| `is_terminal_status` | Terminal Status Indicator | boolean | yes | — | True when the status ends the bag's journey at this airport and no further event is expected. |

### Country

A geopolitical entity listed in ISO 3166-1. Used wherever a nationality, a jurisdiction, an address or a route endpoint must be identified unambiguously.

**Canonical name:** `country`  
**Physical table:** `ref_country`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ISO 3166-1 Codes for the representation of names of countries and their subdivisions (ISO)  
**Natural key:** `iso_alpha_2`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `iso_alpha_2` | ISO Alpha-2 Code | string | yes | ISO-3166-1 | Two-letter country code assigned by ISO 3166-1 alpha-2. The primary key by which countries are exchanged with airline and border systems. format `^[A-Z]{2}$` |
| `iso_alpha_3` | ISO Alpha-3 Code | string | yes | ISO-3166-1 | Three-letter country code assigned by ISO 3166-1 alpha-3, used in travel documents per ICAO Doc 9303. format `^[A-Z]{3}$` |
| `iso_numeric` | ISO Numeric Code | string | no | ISO-3166-1 | Three-digit numeric country code assigned by ISO 3166-1, script independent. format `^[0-9]{3}$` |
| `short_name` | Country Short Name | string | yes | — | Common English short name of the country as published by ISO. |
| `official_name` | Country Official Name | string | no | — | Full official English name of the country. |
| `default_currency` | Default Currency | code &rarr; `currency` | no | — | Currency ordinarily used for transactions in the country. Advisory only; a contract may specify a different settlement currency. |
| `is_visa_exempt` | Visa Exemption Indicator | boolean | yes | — | True when ordinary passport holders of this country are exempt from an entry visa for a short stay in the State of the aerodrome. Drives the document check the border control post must perform and the advance passenger information the carrier must supply. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `CTY-001` | ERROR | `iso_alpha_2 == iso_alpha_2.upper()` | ISO alpha-2 codes are exchanged in upper case. |
| `CTY-002` | WARNING | `default_currency is not None` | A default currency should be present to support commercial pricing. |

### Currency

A monetary unit listed in ISO 4217. Every monetary amount held anywhere in the airport estate must reference one.

**Canonical name:** `currency`  
**Physical table:** `ref_currency`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ISO 4217 Currency codes (ISO)  
**Natural key:** `iso_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `iso_code` | ISO Currency Code | string | yes | ISO-4217 | Three-letter alphabetic currency code assigned by ISO 4217. format `^[A-Z]{3}$` |
| `numeric_code` | ISO Numeric Currency Code | string | no | ISO-4217 | Three-digit numeric currency code assigned by ISO 4217. format `^[0-9]{3}$` |
| `name` | Currency Name | string | yes | — | English name of the currency. |
| `minor_unit` | Minor Unit Digits | integer | yes | ISO-4217 | Number of decimal digits in the currency's minor unit. Determines rounding of every stored amount. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `CUR-001` | ERROR | `0 <= minor_unit <= 4` | ISO 4217 minor units range from zero to four digits. |

### Delay Code

Standard code attributing the cause of a departure delay, per IATA AHM 730. Because delay cost is allocated between the airport, the airline and the handler on the basis of this code, its definitions are contractually significant.

**Canonical name:** `delay_code`  
**Physical table:** `ref_delay_code`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IATA Airport Handling Manual 730 Codes to be Used in Aircraft Movement and Diversion Messages (IATA)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Delay Code | string | yes | IATA-AHM-730 | Two-character IATA delay code. format `^[0-9A-Z]{2}$` |
| `name` | Delay Reason | string | yes | — | Short description of the delay cause. |
| `category` | Delay Category | code | yes | — | Accountability grouping into which the code falls, used for cost allocation and performance reporting. one of `AIRLINE`, `AIRPORT`, `GROUND_HANDLING`, `ATFM`, `WEATHER`, `GOVERNMENT`, `REACTIONARY`, `MISCELLANEOUS` |
| `responsible_party` | Responsible Party | string | no | — | Party ordinarily accountable for delays carrying this code under the airport's operating agreements. |

### Language

A human language identified per ISO 639-1, used to tag passenger-facing content, announcements and signage.

**Canonical name:** `language`  
**Physical table:** `ref_language`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ISO 639-1 Codes for the representation of names of languages (ISO)  
**Natural key:** `iso_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `iso_code` | ISO Language Code | string | yes | ISO-639-1 | Two-letter lower-case language code assigned by ISO 639-1. format `^[a-z]{2}$` |
| `name` | Language Name | string | yes | — | English name of the language. |
| `native_name` | Native Language Name | string | no | — | Name of the language written in that language, used for language pickers on passenger channels. |

### Movement Type

Direction of an aircraft movement relative to this aerodrome, per the ACRIS semantic model. Every operational event, resource allocation and charge attaches to exactly one movement.

**Canonical name:** `movement_type`  
**Physical table:** `ref_movement_type`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Movement Type Code | string | yes | — | Code for the movement direction: ARR, DEP or TRN. |
| `name` | Movement Type Name | string | yes | — | Name of the movement type. |
| `description` | Description | text | yes | — | Operational meaning of the movement type. |

### Scheduling Season

A scheduling period defined by IATA, either Northern Summer or Northern Winter. Slots, capacity declarations and published schedules are all bounded by a season, so it is the natural validity window for much operational reference data.

**Canonical name:** `season`  
**Physical table:** `ref_season`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IATA Worldwide Airport Slot Guidelines (IATA / ACI / WWACG)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Season Code | string | yes | IATA-SSIM | Season code in SSIM form, for example S26 for Northern Summer 2026. format `^[SW][0-9]{2}$` |
| `name` | Season Name | string | yes | — | Descriptive name of the season. |
| `start_date` | Season Start Date | date | yes | IATA-WSG | First date of the season, being the last Sunday in March for Northern Summer and the last Sunday in October for Northern Winter. |
| `end_date` | Season End Date | date | yes | — | Last date of the season. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `SEA-001` | ERROR | `end_date > start_date` | A season must end after it starts. |

### Service Type

Single-character code classifying the commercial and operational nature of a flight, as defined in IATA SSIM Appendix C. Drives whether a movement is billed, counted in scheduled traffic statistics and offered passenger facilities.

**Canonical name:** `service_type`  
**Physical table:** `ref_service_type`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IATA Standard Schedules Information Manual (IATA)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Service Type Code | string | yes | IATA-SSIM | SSIM Appendix C service type code, for example J for scheduled passenger normal service. format `^[A-Z0-9]$` |
| `name` | Service Type Name | string | yes | — | Name of the service type. |
| `is_scheduled` | Scheduled Indicator | boolean | yes | — | True when movements of this type count as scheduled traffic for reporting. |
| `carries_passengers` | Passenger Carrying Indicator | boolean | yes | — | True when the service may carry revenue passengers, which determines whether terminal resources must be allocated. |
| `carries_cargo` | Cargo Carrying Indicator | boolean | yes | — | True when the service may carry cargo or mail as its primary payload. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `SVC-001` | ERROR | `not is_scheduled or carries_passengers or carries_cargo` | A scheduled service must carry passengers, cargo or both. Non-revenue types such as positioning, test and training flights legitimately carry neither. |

### Slot Coordination Level

The IATA Worldwide Airport Slot Guidelines designation of how airport capacity is allocated, ranging from no intervention to full coordination. It determines whether an airline must hold a slot to operate.

**Canonical name:** `slot_coordination_level`  
**Physical table:** `ref_slot_coordination_level`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IATA Worldwide Airport Slot Guidelines (IATA / ACI / WWACG)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Level Code | string | yes | — | Coordination level, 1, 2 or 3. |
| `name` | Level Name | string | yes | — | Name of the coordination level. |
| `description` | Description | text | yes | — | What the level requires of airlines and of the airport. |

### Surface Composition

Material composition of a movement area surface, taken from the AIXM 5.1 SurfaceCompositionType code list. Determines maintenance regime, friction expectations and permissible aircraft loading.

**Canonical name:** `surface_composition`  
**Physical table:** `ref_surface_composition`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Composition Code | string | yes | — | AIXM code value, for example ASPH or CONC. |
| `name` | Composition Name | string | yes | — | Human-readable name of the surface material. |
| `is_paved` | Paved Indicator | boolean | yes | — | True when the surface is a hard, prepared pavement. |

### Time Zone

A named region sharing a rule set for offset from UTC, taken from the IANA Time Zone Database. Schedules are stored in UTC and rendered to local time through this entity, so daylight saving transitions never have to be encoded by hand.

**Canonical name:** `time_zone`  
**Physical table:** `ref_time_zone`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IANA Time Zone Database (IANA)  
**Natural key:** `tz_name`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `tz_name` | IANA Time Zone Name | string | yes | IANA-TZ | Canonical IANA identifier in Area/Location form, for example Europe/Amsterdam. format `^[A-Za-z_]+/[A-Za-z_+\-0-9/]+$` |
| `utc_offset_standard_minutes` | Standard UTC Offset | integer | yes | — | Offset from UTC in minutes when standard time is in force. |
| `observes_dst` | Observes Daylight Saving | boolean | yes | — | True when the zone shifts its offset seasonally. |

### Traffic Type

Classification of a movement by the border-control regime that applies to its passengers. It is the attribute that decides which piers, gates and passenger flows a flight may use, so it is safety- and compliance-relevant rather than merely statistical.

**Canonical name:** `traffic_type`  
**Physical table:** `ref_traffic_type`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Traffic Type Code | string | yes | — | Code for the traffic type, for example DOMESTIC or INTERNATIONAL. |
| `name` | Traffic Type Name | string | yes | — | Name of the traffic type. |
| `requires_border_control` | Border Control Required | boolean | yes | — | True when passengers must pass a border control post, which constrains the gates and piers usable by the flight. |
| `requires_customs` | Customs Control Required | boolean | yes | — | True when passengers and baggage are subject to customs control on arrival. |

### Unit of Measure

A unit in which a physical quantity is expressed, identified by its UN/CEFACT Recommendation 20 common code. Mandating this list prevents the metre/foot and kilogram/pound ambiguities that are a recurring source of operational error.

**Canonical name:** `unit_of_measure`  
**Physical table:** `ref_unit_of_measure`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** UN/CEFACT Recommendation 20 Codes for Units of Measure Used in International Trade (UNECE)  
**Natural key:** `common_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `common_code` | UN/CEFACT Common Code | string | yes | UNECE-REC20 | Code assigned in UN/CEFACT Recommendation 20, for example MTR for metre and FOT for foot. |
| `symbol` | Unit Symbol | string | yes | — | Conventional printed symbol for the unit, for example m or ft. |
| `name` | Unit Name | string | yes | — | English name of the unit. |
| `quantity_kind` | Quantity Kind | code | yes | — | Kind of physical quantity the unit measures. Two values may only be compared or summed when their quantity kinds match. one of `LENGTH`, `MASS`, `AREA`, `VOLUME`, `TIME`, `SPEED`, `ANGLE`, `COUNT`, `PRESSURE`, `TEMPERATURE` |
| `si_factor` | Factor to SI Base Unit | decimal | no | — | Multiplier converting a value in this unit to the SI base unit of its quantity kind. Enables automatic normalisation on publication. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `UOM-001` | ERROR | `si_factor is None or si_factor > 0` | A conversion factor must be strictly positive. |

### Wake Turbulence Category

Classification of an aircraft by the strength of the wake vortex it generates, which fixes the separation that must be applied to following traffic and therefore the achievable runway throughput.

**Canonical name:** `wake_turbulence_category`  
**Physical table:** `ref_wake_turbulence_category`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** ICAO Doc 4444 Procedures for Air Navigation Services - Air Traffic Management (ICAO)  
**Natural key:** `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `code` | Category Code | string | yes | — | Single-letter category code as filed in the ATC flight plan. |
| `name` | Category Name | string | yes | — | Name of the category. |
| `description` | Description | text | yes | — | Mass band and separation implication of the category. |

## Aerodrome Infrastructure

The physical and operational estate of the aerodrome: movement area, terminals and passenger-processing resources, modelled on AIXM 5.1 and the ACRIS semantic model.

**Accountable steward:** Airport Operations Data Steward  
**Entities:** 19

### Aerodrome

The airport itself as a certificated aerodrome: the defined area of land and buildings intended for the arrival, departure and surface movement of aircraft. This is the root of the infrastructure hierarchy and the anchor for every physical resource the airport masters.

**Canonical name:** `aerodrome`  
**Physical table:** `mst_aerodrome`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `icao_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `icao_code` | ICAO Location Indicator | string | yes | ICAO-DOC-7910 | Four-letter location indicator assigned to this aerodrome by ICAO. format `^[A-Z]{4}$` |
| `iata_code` | IATA Location Identifier | string | yes | IATA-RES-763 | Three-character IATA location identifier for this aerodrome. format `^[A-Z]{3}$` |
| `name` | Aerodrome Name | string | yes | — | Official published name of the aerodrome as it appears in the State AIP. |
| `country` | Country | code &rarr; `country` | yes | — | State in which the aerodrome is located and which issues its certificate. |
| `time_zone` | Time Zone | code &rarr; `time_zone` | yes | — | IANA time zone in which local operating times are expressed. |
| `arp_latitude` | Aerodrome Reference Point Latitude | latitude | yes | ICAO-ANNEX-14 | Latitude of the aerodrome reference point in decimal degrees, WGS-84. The ARP is the designated geographical location of the aerodrome, near the geometric centre of the movement area. |
| `arp_longitude` | Aerodrome Reference Point Longitude | longitude | yes | ICAO-ANNEX-14 | Longitude of the aerodrome reference point in decimal degrees, WGS-84. |
| `elevation_m` | Aerodrome Elevation | decimal [MTR] | yes | ICAO-ANNEX-14 | Elevation of the highest point of the landing area above mean sea level, in metres. |
| `magnetic_variation_deg` | Magnetic Variation | decimal [DD] | no | — | Angular difference between true and magnetic north at the aerodrome, positive east. Required to reconcile true bearings held here with the magnetic designators painted on the runway. |
| `reference_temperature_c` | Aerodrome Reference Temperature | decimal [CEL] | no | ICAO-ANNEX-14 | Mean daily maximum temperature of the hottest month of the year, in degrees Celsius. An input to declared runway distance adequacy. |
| `aerodrome_reference_code` | Aerodrome Reference Code | code &rarr; `aerodrome_reference_code` | yes | — | Highest Annex 14 reference code the aerodrome as a whole is designed and certificated to accept. |
| `slot_coordination_level` | Slot Coordination Level | code &rarr; `slot_coordination_level` | yes | — | IATA Worldwide Airport Slot Guidelines coordination level in force. |
| `operator_organization` | Aerodrome Operator | ref &rarr; `organization` | no | — | Legal entity holding the aerodrome certificate and operating the airport. |
| `certificate_reference` | Aerodrome Certificate Reference | string | no | ICAO-ANNEX-14 | Reference of the aerodrome certificate issued by the State civil aviation authority. |
| `certificate_expiry_date` | Certificate Expiry Date | date | no | — | Date on which the aerodrome certificate lapses unless renewed. |
| `aip_effective_date` | AIP Effective Date | date | no | ICAO-ANNEX-15 | AIRAC effective date of the Aeronautical Information Publication entry this record reflects. Aligning valid_from with the AIRAC cycle keeps the MDM and the AIP in step. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `AER-001` | ERROR | `-90 <= arp_latitude <= 90 and -180 <= arp_longitude <= 180` | The aerodrome reference point must be a valid WGS-84 coordinate. |
| `AER-002` | ERROR | `certificate_expiry_date is None or certificate_expiry_date > valid_from` | An aerodrome may not be published as active with an already-expired certificate. |
| `AER-003` | WARNING | `magnetic_variation_deg is not None` | Magnetic variation is needed to validate runway designators against true bearings. |

### Aircraft Stand

A designated area on an apron intended to be used for parking a single aircraft. The stand is the scarcest and most contended physical resource an airport masters, and its compatibility attributes drive every allocation decision.

**Canonical name:** `aircraft_stand`  
**Physical table:** `mst_aircraft_stand`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `apron`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `apron` | Apron | ref &rarr; `apron` | yes | — | Apron on which the stand is located. |
| `designator` | Stand Designator | string | yes | — | Designator of the stand as painted and as used in allocation messages, for example B12. |
| `stand_type` | Stand Type | code | yes | — | CONTACT where passengers board through a fixed passenger boarding bridge from a pier, REMOTE where passengers are transported to the aircraft. The distinction drives both passenger experience and turnaround duration. one of `CONTACT`, `REMOTE` |
| `max_aerodrome_reference_code` | Maximum Aerodrome Reference Code | code &rarr; `aerodrome_reference_code` | yes | — | Highest Annex 14 reference code the stand can accept when used at full size. |
| `max_wingspan_m` | Maximum Wingspan | decimal [MTR] | yes | — | Greatest aircraft wingspan the stand accepts in metres, after allowing for the wingtip clearances required by Annex 14. |
| `max_length_m` | Maximum Aircraft Length | decimal [MTR] | yes | — | Greatest aircraft overall length the stand accepts in metres. |
| `is_mars` | MARS Indicator | boolean | yes | — | True when the stand is part of a Multi Aircraft Ramp System, able to host either one large aircraft or two smaller ones. MARS stands must never be allocated in both modes at once, which is why the sibling relationship is mastered explicitly. |
| `mars_sibling_designators` | MARS Sibling Designators | string | no | — | Comma-separated designators of the sub-stands or parent stand that share this stand's physical footprint and are therefore mutually exclusive with it. |
| `boarding_bridge_count` | Passenger Boarding Bridge Count | integer | yes | — | Number of fixed passenger boarding bridges serving the stand. Two or more permits dual-door boarding and shortens turnaround. |
| `has_fixed_electrical_ground_power` | Fixed Electrical Ground Power | boolean | yes | — | True when 400 Hz fixed electrical ground power is available, removing the need for the auxiliary power unit. |
| `has_preconditioned_air` | Preconditioned Air | boolean | yes | — | True when preconditioned air is supplied to the aircraft on stand. |
| `has_fuel_hydrant` | Fuel Hydrant | boolean | yes | — | True when the stand is served by the underground fuel hydrant system rather than by bowser. |
| `requires_pushback` | Pushback Required | boolean | yes | — | True when an aircraft cannot depart the stand under its own power and a tug must be planned into the turnaround. |
| `docking_guidance_system` | Docking Guidance System | code | no | — | Type of visual docking guidance provided to the arriving crew. one of `NONE`, `MARSHALLER`, `AGNIS`, `VDGS`, `A_VDGS` |
| `traffic_capability` | Traffic Capability | code | yes | — | Border-control regimes the stand may serve, determined by the piers and gates it can be paired with. one of `DOMESTIC`, `INTERNATIONAL`, `SWING`, `ALL` |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the stand is available for allocation. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `STD-001` | ERROR | `stand_type != 'CONTACT' or boarding_bridge_count >= 1` | A contact stand must have at least one passenger boarding bridge, otherwise it is a remote stand. |
| `STD-002` | ERROR | `stand_type != 'REMOTE' or boarding_bridge_count == 0` | A remote stand cannot have a passenger boarding bridge. |
| `STD-003` | ERROR | `not is_mars or mars_sibling_designators` | A MARS stand must name the stands it is mutually exclusive with, or the allocation engine cannot prevent a double booking. |
| `STD-004` | WARNING | `max_wingspan_m <= max_length_m * 1.35` | A stand accepting a wingspan far greater than its length is unusual and should be confirmed against the stand drawing. |
| `STD-005` | INFO | `has_fixed_electrical_ground_power and has_preconditioned_air` | Stands lacking fixed power and preconditioned air force auxiliary power unit running, which carries an emissions and noise penalty. |

### Apron

A defined area intended to accommodate aircraft for the loading and unloading of passengers, mail or cargo, and for fuelling, parking or maintenance. Aprons group the aircraft stands.

**Canonical name:** `apron`  
**Physical table:** `mst_apron`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `aerodrome`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome on which the apron lies. |
| `designator` | Apron Designator | string | yes | — | Designator of the apron, for example APRON_NORTH. |
| `name` | Apron Name | string | no | — | Published name of the apron. |
| `surface_composition` | Surface Composition | code &rarr; `surface_composition` | yes | — | Material of the apron pavement. |
| `usage` | Apron Usage | code | yes | — | Primary intended use of the apron, which governs which stand types and service vehicles it must support. one of `PASSENGER`, `CARGO`, `MAINTENANCE`, `GENERAL_AVIATION`, `REMOTE_PARKING`, `DE_ICING`, `MIXED` |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the apron is available for use. |

### Baggage Make-Up Unit

The airside position at which departing hold baggage is sorted and loaded into containers or carts for a flight. Allocated per flight in parallel with the stand, so its count is a hard constraint on peak departures.

**Canonical name:** `baggage_make_up_unit`  
**Physical table:** `mst_baggage_make_up_unit`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `terminal`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `terminal` | Terminal | ref &rarr; `terminal` | yes | — | Terminal whose baggage hall contains the unit. |
| `designator` | Make-Up Unit Designator | string | yes | — | Designator of the make-up position. |
| `unit_type` | Unit Type | code | yes | — | Physical form of the make-up position, which determines how many carts or containers can be worked at once. one of `CAROUSEL`, `LATERAL`, `CHUTE`, `PIER` |
| `container_positions` | Container Positions | integer | no | — | Number of unit load devices or carts that can be positioned simultaneously. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the make-up unit is available for allocation. |

### Baggage Reclaim Unit

The carousel or belt on which arriving hold baggage is presented to passengers. Its presentation length caps how many bags can be displayed at once and therefore how many flights can be delivered concurrently.

**Canonical name:** `baggage_reclaim_unit`  
**Physical table:** `mst_baggage_reclaim_unit`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `terminal`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `terminal` | Terminal | ref &rarr; `terminal` | yes | — | Terminal in which the reclaim unit is located. |
| `designator` | Reclaim Unit Designator | string | yes | — | Designator of the reclaim unit as published to passengers, for example 5. |
| `unit_type` | Unit Type | code | yes | — | Physical form of the reclaim unit. one of `FLAT_CAROUSEL`, `INCLINED_CAROUSEL`, `LINEAR_BELT`, `OVERSIZE` |
| `presentation_length_m` | Presentation Length | decimal [MTR] | no | — | Length of belt available to passengers in metres, the figure that actually determines simultaneous bag capacity. |
| `traffic_capability` | Traffic Capability | code | yes | — | Border-control regimes the reclaim unit may serve, since customs-controlled baggage must be segregated. one of `DOMESTIC`, `INTERNATIONAL`, `SWING`, `ALL` |
| `handles_oversize` | Oversize Baggage Indicator | boolean | yes | — | True when the unit accepts out-of-gauge items such as sports equipment. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the reclaim unit is available for allocation. |

### Boarding Gate

The controlled point, with its associated hold room, at which passengers are boarded onto a departing flight. Distinct from the aircraft stand: several gates may serve one stand and one gate may serve several stands.

**Canonical name:** `boarding_gate`  
**Physical table:** `mst_boarding_gate`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `pier`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `pier` | Pier | ref &rarr; `pier` | yes | — | Pier in which the gate is located. |
| `designator` | Gate Designator | string | yes | — | Designator of the gate as published to passengers, for example A14. |
| `hold_room_capacity_pax` | Hold Room Capacity | integer | no | — | Number of seated and standing passengers the hold room accommodates. Must cover the largest aircraft the paired stands accept. |
| `traffic_capability` | Traffic Capability | code | yes | — | Border-control regimes the gate may serve. one of `DOMESTIC`, `INTERNATIONAL`, `SWING`, `ALL` |
| `is_bussing_gate` | Bussing Gate Indicator | boolean | yes | — | True when the gate dispatches passengers by bus to a remote stand rather than through a boarding bridge. |
| `has_secondary_security_screening` | Secondary Security Screening | boolean | yes | — | True when the gate is equipped for additional screening required by some destination States. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the gate is available for allocation. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `GAT-001` | WARNING | `hold_room_capacity_pax is None or hold_room_capacity_pax >= 40` | A hold room below forty passengers cannot serve any commercial aircraft type and is likely a data error. |

### Border Control Post

A location at which the State border authority checks travel documents on entry to or exit from the State. Its position fixes which piers may serve which traffic types, so it constrains the whole terminal layout.

**Canonical name:** `border_control_post`  
**Physical table:** `mst_border_control_post`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** ICAO Doc 9303 Machine Readable Travel Documents (ICAO)  
**Natural key:** `terminal`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `terminal` | Terminal | ref &rarr; `terminal` | yes | — | Terminal in which the post is located. |
| `designator` | Post Designator | string | yes | — | Designator of the border control post. |
| `direction` | Direction | code | yes | — | Whether the post controls entry, exit, or is reversible between the two. one of `ARRIVAL`, `DEPARTURE`, `BIDIRECTIONAL` |
| `manned_booth_count` | Manned Booth Count | integer | yes | — | Number of booths staffed by border officers. |
| `egate_count` | Automated Gate Count | integer | yes | — | Number of automated border control gates reading machine readable travel documents per ICAO Doc 9303. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the post is available for use. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `BCP-001` | ERROR | `manned_booth_count + egate_count > 0` | A border control post must have at least one processing position. |

### Car Park

A landside area for parking road vehicles, whether for passengers, staff or rental operators. Mastered because parking is a principal non-aeronautical revenue stream and must reconcile to the commercial systems.

**Canonical name:** `car_park`  
**Physical table:** `mst_car_park`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `aerodrome`, `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome the car park serves. |
| `code` | Car Park Code | string | yes | — | Code of the car park as published to customers, for example P1. |
| `name` | Car Park Name | string | yes | — | Published name of the car park. |
| `park_type` | Car Park Type | code | yes | — | Customer segment and tariff family the car park serves. MOTORCYCLE is a distinct family because its tariff, space geometry and access route share nothing with car parking. one of `SHORT_STAY`, `LONG_STAY`, `PREMIUM`, `STAFF`, `RENTAL`, `DROP_OFF`, `COACH`, `MOTORCYCLE` |
| `space_count` | Space Count | integer | yes | — | Total number of parking spaces. |
| `accessible_space_count` | Accessible Space Count | integer | no | — | Number of spaces reserved for persons with reduced mobility. |
| `ev_charging_space_count` | Electric Vehicle Charging Spaces | integer | no | — | Number of spaces equipped with electric vehicle charging. |
| `walking_time_to_terminal_minutes` | Walking Time to Terminal | integer | no | — | Typical walking time in minutes to the nearest terminal entrance, or zero where a shuttle is required. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the car park is open. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `CPK-001` | ERROR | `accessible_space_count is None or accessible_space_count <= space_count` | Accessible spaces are a subset of total spaces. |
| `CPK-002` | WARNING | `accessible_space_count is None or space_count == 0 or accessible_space_count / space_count >= 0.02` | Fewer than two percent accessible spaces is likely to fall short of accessibility obligations. |

### Check-In Desk

A landside position at which passengers are accepted for a flight and hold baggage is taken. Allocated to airlines in contiguous groups, which is why the group is mastered alongside the individual desk.

**Canonical name:** `check_in_desk`  
**Physical table:** `mst_check_in_desk`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `terminal`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `terminal` | Terminal | ref &rarr; `terminal` | yes | — | Terminal in which the desk is located. |
| `designator` | Desk Designator | string | yes | — | Designator of the desk as published, for example 214. |
| `desk_group` | Desk Group | string | no | — | Island or row to which the desk belongs. Desks are allocated by group because airlines require contiguous positions. |
| `desk_type` | Desk Type | code | yes | — | Function of the desk, which determines which passengers and baggage it can accept. one of `STANDARD`, `SELF_SERVICE_BAG_DROP`, `OVERSIZE_BAGGAGE`, `PREMIUM`, `TRANSFER`, `TICKETING` |
| `has_baggage_belt` | Baggage Belt Indicator | boolean | yes | — | True when the desk is connected to the hold baggage system. A desk without a belt cannot accept hold baggage. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the desk is available for allocation. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `CKD-001` | ERROR | `desk_type not in ('STANDARD', 'SELF_SERVICE_BAG_DROP', 'OVERSIZE_BAGGAGE') or has_baggage_belt` | A desk type that accepts hold baggage must be connected to the hold baggage system. |

### De-Icing Pad

A remote area on which aircraft are de-iced and anti-iced, with glycol containment. Remote de-icing preserves holdover time by treating the aircraft close to the runway, so pad count and position are decisive for winter capacity.

**Canonical name:** `de_icing_pad`  
**Physical table:** `mst_de_icing_pad`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `aerodrome`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome on which the pad is located. |
| `designator` | Pad Designator | string | yes | — | Designator of the de-icing pad. |
| `position_count` | Aircraft Positions | integer | yes | — | Number of aircraft that can be treated simultaneously on the pad. |
| `max_aerodrome_reference_code` | Maximum Aerodrome Reference Code | code &rarr; `aerodrome_reference_code` | yes | — | Largest Annex 14 reference code the pad accepts. |
| `has_glycol_recovery` | Glycol Recovery Indicator | boolean | yes | — | True when spent de-icing fluid is captured for recovery rather than discharged, which is normally an environmental permit condition. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the pad is available for use. |

### Gate to Stand Association

The permitted pairing of a boarding gate with an aircraft stand. Resolving this many-to-many relationship explicitly, rather than assuming gate and stand share a number, is what lets the allocation engine reason about swing operations and bussing.

**Canonical name:** `gate_stand_association`  
**Physical table:** `mst_gate_stand_association`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `boarding_gate`, `aircraft_stand`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `boarding_gate` | Boarding Gate | ref &rarr; `boarding_gate` | yes | — | Gate in the pairing. |
| `aircraft_stand` | Aircraft Stand | ref &rarr; `aircraft_stand` | yes | — | Stand in the pairing. |
| `is_preferred` | Preferred Pairing | boolean | yes | — | True when this is the default pairing the allocation engine should choose absent other constraints. |
| `walking_time_minutes` | Walking Time | integer | no | — | Typical time in minutes for a passenger to walk from the gate to the aircraft, or to reach the bus. Feeds minimum connect time calculation. |
| `restriction_note` | Restriction | text | no | — | Any conditional limitation on using this pairing, for example only when the adjacent stand is unoccupied. |

### Lounge

A seated hospitality area airside, operated by an airline, an alliance or an independent operator, to which access is controlled.

**Canonical name:** `lounge`  
**Physical table:** `mst_lounge`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `pier`, `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `pier` | Pier | ref &rarr; `pier` | yes | — | Pier in which the lounge is located. |
| `code` | Lounge Code | string | yes | — | Code identifying the lounge. |
| `name` | Lounge Name | string | yes | — | Published name of the lounge. |
| `operator_organization` | Operator | ref &rarr; `organization` | no | — | Organisation that operates the lounge. |
| `seating_capacity` | Seating Capacity | integer | no | — | Number of seated positions in the lounge. |
| `traffic_capability` | Traffic Capability | code | yes | — | Border-control regimes whose passengers can reach the lounge without crossing a control. one of `DOMESTIC`, `INTERNATIONAL`, `SWING`, `ALL` |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the lounge is open. |

### Pier

A structure extending from a terminal that provides boarding gates and their associated hold rooms. Also called a concourse. The pier is the level at which segregation between border-control regimes is normally enforced.

**Canonical name:** `pier`  
**Physical table:** `mst_pier`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `terminal`, `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `terminal` | Terminal | ref &rarr; `terminal` | yes | — | Terminal to which the pier is attached. |
| `code` | Pier Code | string | yes | — | Designator of the pier, for example A or B. |
| `name` | Pier Name | string | no | — | Full name of the pier where one is published. |
| `traffic_capability` | Traffic Capability | code | yes | — | Border-control regimes this pier may serve. one of `DOMESTIC`, `INTERNATIONAL`, `SWING`, `ALL` |
| `level_count` | Number of Levels | integer | no | — | Number of occupied building levels. Two or more levels normally implies segregated arriving and departing flows. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the pier is available for use. |

### Runway

A defined rectangular area on the aerodrome prepared for the landing and take-off of aircraft. Modelled as the physical strip; the two usable directions are held separately because their declared distances and approach aids differ.

**Canonical name:** `runway`  
**Physical table:** `mst_runway`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `aerodrome`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome on which the runway lies. |
| `designator` | Runway Designator | string | yes | ICAO-ANNEX-14 | Paired designator of the physical runway combining both directions, for example 09L/27R. format `^[0-9]{2}[LRC]?/[0-9]{2}[LRC]?$` |
| `length_m` | Runway Length | decimal [MTR] | yes | — | Physical length of the paved runway in metres. Distinct from the declared distances, which account for displaced thresholds, stopways and clearways. |
| `width_m` | Runway Width | decimal [MTR] | yes | ICAO-ANNEX-14 | Physical width of the paved runway in metres. Annex 14 sets a minimum width per reference code. |
| `surface_composition` | Surface Composition | code &rarr; `surface_composition` | yes | — | Material of the runway pavement. |
| `pcn` | Pavement Classification Number | string | no | ICAO-ANNEX-14 | Full PCN string expressing bearing strength, pavement type, subgrade category, tyre pressure limit and evaluation method, for example 80/F/A/W/T. Compared against an aircraft's ACN to decide whether an operation is permitted. |
| `aerodrome_reference_code` | Aerodrome Reference Code | code &rarr; `aerodrome_reference_code` | yes | — | Highest Annex 14 reference code the runway is designed to accept. |
| `has_rapid_exit_taxiway` | Rapid Exit Taxiway Indicator | boolean | yes | — | True when at least one rapid exit taxiway serves the runway, materially raising achievable arrival throughput. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the runway is available for use. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `RWY-001` | ERROR | `length_m >= 500 and width_m >= 15` | Runway dimensions below these values are implausible for a commercial aerodrome and indicate a unit or data entry error. |
| `RWY-002` | WARNING | `pcn is not None` | Pavement classification is required before an aircraft compatibility assessment can be made. |

### Runway Direction

One of the two usable directions of a runway, carrying its own threshold, bearing, approach aids and declared distances. Flight planning and performance calculations reference this entity, not the physical runway.

**Canonical name:** `runway_direction`  
**Physical table:** `mst_runway_direction`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `runway`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `runway` | Runway | ref &rarr; `runway` | yes | — | Physical runway of which this is one direction. |
| `designator` | Direction Designator | string | yes | ICAO-ANNEX-14 | Designator of this direction, being the magnetic bearing rounded to the nearest ten degrees and divided by ten, with L, C or R where parallel runways exist. format `^[0-9]{2}[LRC]?$` |
| `true_bearing_deg` | True Bearing | decimal [DD] | yes | — | True bearing of the runway centre line in degrees. |
| `threshold_latitude` | Threshold Latitude | latitude | no | — | Latitude of the landing threshold in decimal degrees, WGS-84. |
| `threshold_longitude` | Threshold Longitude | longitude | no | — | Longitude of the landing threshold in decimal degrees, WGS-84. |
| `displaced_threshold_m` | Displaced Threshold | decimal [MTR] | no | — | Distance in metres by which the landing threshold is displaced from the runway extremity, normally to protect an obstacle-limitation surface. |
| `tora_m` | Take-Off Run Available | decimal [MTR] | yes | ICAO-ANNEX-14 | Length of runway declared available and suitable for the ground run of an aeroplane taking off, in metres. |
| `toda_m` | Take-Off Distance Available | decimal [MTR] | yes | ICAO-ANNEX-14 | Take-off run available plus the length of any clearway, in metres. |
| `asda_m` | Accelerate-Stop Distance Available | decimal [MTR] | yes | ICAO-ANNEX-14 | Take-off run available plus the length of any stopway, in metres. |
| `lda_m` | Landing Distance Available | decimal [MTR] | yes | ICAO-ANNEX-14 | Length of runway declared available and suitable for the ground run of a landing aeroplane, in metres. |
| `approach_category` | Precision Approach Category | code | yes | ICAO-ANNEX-14 | Highest category of instrument approach available to this direction, which fixes the minimum visibility and decision height at which the direction remains usable. one of `NONE`, `NPA`, `CAT_I`, `CAT_II`, `CAT_IIIA`, `CAT_IIIB`, `CAT_IIIC` |
| `has_approach_lighting` | Approach Lighting Indicator | boolean | yes | — | True when an approach lighting system serves this direction. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the direction is available for use. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `RWD-001` | ERROR | `toda_m >= tora_m` | Take-off distance available includes the take-off run available plus any clearway, so it can never be shorter. |
| `RWD-002` | ERROR | `asda_m >= tora_m` | Accelerate-stop distance available includes the take-off run available plus any stopway, so it can never be shorter. |
| `RWD-003` | ERROR | `lda_m <= tora_m` | Landing distance available cannot exceed the take-off run available on the same direction. |
| `RWD-004` | WARNING | `abs(((true_bearing_deg / 10.0) - int(designator[:2])) % 36) <= 2 or abs(((true_bearing_deg / 10.0) - int(designator[:2])) % 36) >= 34` | The direction designator should agree with the bearing to within about twenty degrees once magnetic variation is allowed for. A larger gap usually means the designator was not updated after a magnetic model revision. |
| `RWD-005` | WARNING | `approach_category == 'NONE' or has_approach_lighting` | An instrument approach without approach lighting will attract far higher visibility minima. |

### Security Checkpoint

A controlled location at which persons and cabin baggage are screened before entering a security restricted area. Its declared throughput is the principal determinant of terminal queue times at peak.

**Canonical name:** `security_checkpoint`  
**Physical table:** `mst_security_checkpoint`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `terminal`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `terminal` | Terminal | ref &rarr; `terminal` | yes | — | Terminal in which the checkpoint is located. |
| `designator` | Checkpoint Designator | string | yes | — | Designator of the checkpoint. |
| `checkpoint_type` | Checkpoint Type | code | yes | — | Population the checkpoint serves. Staff and crew checkpoints are subject to different screening rules and cannot absorb passenger demand. one of `PASSENGER_STANDARD`, `PASSENGER_PRIORITY`, `TRANSFER`, `STAFF`, `CREW` |
| `lane_count` | Lane Count | integer | yes | — | Number of screening lanes at the checkpoint. |
| `throughput_pax_per_hour` | Declared Throughput | integer | no | — | Passengers per hour the checkpoint is declared able to process with all lanes open, used in capacity planning. |
| `has_ct_scanner` | Computed Tomography Screening | boolean | yes | — | True when the checkpoint uses computed tomography cabin baggage screening, which removes the liquids and electronics divestment requirement. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the checkpoint is available for use. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `SEC-001` | WARNING | `throughput_pax_per_hour is None or lane_count == 0 or 100 <= throughput_pax_per_hour / lane_count <= 400` | Declared throughput per lane outside roughly one hundred to four hundred passengers an hour is implausible and should be re-derived. |

### Stand to Aircraft Type Compatibility

An explicit ruling that a given aircraft type may or may not use a given stand, together with any condition attached. The dimensional attributes on stand and aircraft type give a first-pass answer; this entity records the airport's authoritative determination, including the exceptions that dimensions alone cannot express.

**Canonical name:** `stand_aircraft_compatibility`  
**Physical table:** `mst_stand_aircraft_compatibility`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** ICAO Annex 14 Aerodromes, Volume I Aerodrome Design and Operations (ICAO)  
**Natural key:** `aircraft_stand`, `aircraft_type`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aircraft_stand` | Aircraft Stand | ref &rarr; `aircraft_stand` | yes | — | Stand to which the ruling applies. |
| `aircraft_type` | Aircraft Type | code &rarr; `aircraft_type` | yes | — | Aircraft type to which the ruling applies. |
| `is_permitted` | Permitted Indicator | boolean | yes | — | True when the type may use the stand. An explicit false overrides any favourable dimensional comparison. |
| `condition` | Condition | code | yes | — | Operational condition under which the permission holds. Conditions carry a real cost, so they must be visible to the allocation engine rather than buried in a note. one of `NONE`, `ADJACENT_STAND_CLOSED`, `TOWED_ENTRY_ONLY`, `TOWED_EXIT_ONLY`, `DAYLIGHT_ONLY`, `MARSHALLER_REQUIRED`, `NO_BOARDING_BRIDGE` |
| `condition_note` | Condition Note | text | no | — | Free text elaboration of the condition. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `SAC-001` | ERROR | `is_permitted or condition == 'NONE'` | A prohibition cannot carry an operating condition. |

### Taxiway

A defined path on the aerodrome established for the taxiing of aircraft, connecting one part of the aerodrome to another. Its width and clearances cap the reference code of aircraft that may route over it.

**Canonical name:** `taxiway`  
**Physical table:** `mst_taxiway`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** Aeronautical Information Exchange Model 5.1 (EUROCONTROL / FAA)  
**Natural key:** `aerodrome`, `designator`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome on which the taxiway lies. |
| `designator` | Taxiway Designator | string | yes | — | Designator of the taxiway, for example A or N3. |
| `width_m` | Taxiway Width | decimal [MTR] | yes | ICAO-ANNEX-14 | Width of the taxiway pavement in metres. |
| `surface_composition` | Surface Composition | code &rarr; `surface_composition` | yes | — | Material of the taxiway pavement. |
| `max_code_letter` | Maximum Code Letter | string | yes | ICAO-ANNEX-14 | Highest Annex 14 code letter the taxiway may accept, given its width and wingtip clearances. format `^[A-F]$` |
| `is_rapid_exit` | Rapid Exit Indicator | boolean | yes | — | True when the taxiway is a rapid exit taxiway designed to let landing aircraft vacate at higher speed. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the taxiway is available for use. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `TWY-001` | ERROR | `(max_code_letter in ('A','B') and width_m >= 10.5) or (max_code_letter == 'C' and width_m >= 15) or (max_code_letter in ('D','E') and width_m >= 23) or (max_code_letter == 'F' and width_m >= 25)` | Taxiway width must meet the ICAO Annex 14 minimum for its declared code letter. |

### Terminal

A building in which passengers are processed between the landside and the airside of the aerodrome. The terminal is the top of the passenger-facility hierarchy and the unit at which most capacity is declared.

**Canonical name:** `terminal`  
**Physical table:** `mst_terminal`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `aerodrome`, `code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome on which the terminal stands. |
| `code` | Terminal Code | string | yes | — | Short designator by which the terminal is published to passengers and to airline systems, for example T1. |
| `name` | Terminal Name | string | yes | — | Full name of the terminal. |
| `traffic_capability` | Traffic Capability | code | yes | — | Border-control regimes the terminal is configured to handle. DOMESTIC traffic stays within the State and crosses no border control; INTERNATIONAL traffic crosses one. SWING means the terminal can be reconfigured between regimes within an operating day, which requires segregated circulation to be provable. one of `DOMESTIC`, `INTERNATIONAL`, `SWING`, `ALL` |
| `design_capacity_pax_year` | Design Annual Passenger Capacity | integer | no | — | Annual passenger throughput the terminal was designed to accommodate at the agreed level of service. |
| `design_capacity_pax_peak_hour` | Design Peak Hour Passenger Capacity | integer | no | — | Passengers per typical peak hour the terminal was designed to accommodate. The binding constraint in practice, far more than the annual figure. |
| `gross_floor_area_m2` | Gross Floor Area | decimal [MTK] | no | — | Gross internal floor area of the terminal in square metres. |
| `opening_date` | Opening Date | date | no | — | Date on which the terminal entered or is planned to enter service. |
| `is_operational` | Operational Indicator | boolean | yes | — | True when the terminal is available for use. False during construction or closure while the record is still published. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `TRM-001` | WARNING | `design_capacity_pax_peak_hour is None or design_capacity_pax_year is None or design_capacity_pax_peak_hour * 2000 <= design_capacity_pax_year * 3` | Peak hour and annual design capacities should be of a plausible relative magnitude. |

## Business Partner

Legal and operating parties the airport deals with, and their operating presence at the aerodrome.

**Accountable steward:** Commercial Data Steward  
**Entities:** 3

### Airline Operation

An airline's operating presence at this aerodrome, holding the defaults that drive automatic resource allocation: home terminal, preferred pier, contracted ground handler and check-in area. Separating this from the Airline reference record keeps a global code list clean of local arrangements.

**Canonical name:** `airline_operation`  
**Physical table:** `mst_airline_operation`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `aerodrome`, `airline`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome at which the airline operates. |
| `airline` | Airline | code &rarr; `airline` | yes | — | Airline whose presence this record describes. |
| `organization` | Contracting Organization | ref &rarr; `organization` | no | — | Legal party that contracts with the airport on behalf of the airline, which may be a group entity rather than the operating carrier. |
| `home_terminal` | Home Terminal | ref &rarr; `terminal` | yes | — | Terminal from which the airline ordinarily operates. The default for stand, gate and desk allocation. |
| `preferred_pier` | Preferred Pier | ref &rarr; `pier` | no | — | Pier the airline prefers, honoured by the allocation engine where capacity allows. |
| `default_ground_handler` | Default Ground Handler | ref &rarr; `organization` | no | — | Organisation contracted to provide ramp and passenger handling for the airline at this aerodrome. |
| `check_in_desk_group` | Check-In Desk Group | string | no | — | Desk group ordinarily allocated to the airline. |
| `alliance` | Alliance | code | no | — | Global alliance membership, which drives lounge access and preferred adjacency in terminal planning. one of `NONE`, `STAR_ALLIANCE`, `ONEWORLD`, `SKYTEAM` |
| `minimum_connect_time_domestic_minutes` | Minimum Connect Time Domestic | integer | no | — | Shortest connection in minutes the airline will sell between two domestic flights at this aerodrome. |
| `minimum_connect_time_international_minutes` | Minimum Connect Time International | integer | no | — | Shortest connection in minutes the airline will sell where a border control is crossed. |
| `first_operation_date` | First Operation Date | date | no | — | Date on which the airline first operated, or is scheduled to first operate, at this aerodrome. |
| `is_based_carrier` | Based Carrier Indicator | boolean | yes | — | True when the airline bases aircraft overnight at the aerodrome, which implies demand for remote parking and maintenance access. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `ALO-001` | WARNING | `minimum_connect_time_international_minutes is None or minimum_connect_time_domestic_minutes is None or minimum_connect_time_international_minutes >= minimum_connect_time_domestic_minutes` | An international connection crosses a border control and should not be shorter than the domestic equivalent. |

### Ground Handling Licence

Authorisation for an organisation to supply a specific ground handling service at this aerodrome for a stated period. Access to the airside market is normally limited by law, so the licence set is legally significant, not merely informational.

**Canonical name:** `handling_licence`  
**Physical table:** `mst_handling_licence`  
**Class:** master  
**Change control:** GOVERNED  
**Standard:** IATA Airport Handling Manual 810 Standard Ground Handling Agreement, Annex A (IATA)  
**Natural key:** `aerodrome`, `organization`, `handling_service`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `aerodrome` | Aerodrome | ref &rarr; `aerodrome` | yes | — | Aerodrome at which the licence is valid. |
| `organization` | Licensed Organization | ref &rarr; `organization` | yes | — | Organisation holding the licence. |
| `handling_service` | Handling Service | code &rarr; `handling_service` | yes | — | Service the licence covers, identified by its SGHA Annex A section. |
| `licence_reference` | Licence Reference | string | no | — | Reference of the licence document issued by the airport or the regulator. |
| `licence_start_date` | Licence Start Date | date | yes | — | First date on which the licence permits the service to be supplied. |
| `licence_end_date` | Licence End Date | date | yes | — | Last date on which the licence permits the service to be supplied. |
| `is_self_handling` | Self-Handling Indicator | boolean | yes | — | True when the licence permits the organisation to handle only its own aircraft, rather than to supply third parties. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `LIC-001` | ERROR | `licence_end_date > licence_start_date` | A licence must end after it begins. |

### Organization

A legal party with which the airport has an operational or commercial relationship. Mastered once and referenced everywhere, so that an airline that is also a handler and a concession tenant is one record with three roles rather than three records.

**Canonical name:** `organization`  
**Physical table:** `mst_organization`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `organization_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `organization_code` | Organization Code | string | yes | — | Internal stable code for the organisation. Assigned by the MDM because no external register covers every party type the airport deals with. |
| `legal_name` | Legal Name | string | yes | — | Registered legal name of the entity as it appears on contracts and invoices. |
| `trading_name` | Trading Name | string | no | — | Name under which the organisation trades, where it differs from the legal name. |
| `organization_roles` | Organization Roles | string | yes | — | Comma-separated roles the organisation plays at this aerodrome, drawn from AIRLINE, GROUND_HANDLER, FUEL_SUPPLIER, CARGO_AGENT, CONCESSIONAIRE, AUTHORITY, ANSP, MAINTENANCE, CATERING, SECURITY, AIRPORT_OPERATOR. A party may hold several. |
| `airline` | Airline Reference | code &rarr; `airline` | no | — | Airline reference record where the organisation is an aircraft operating agency. Links the commercial party to its ICAO designator. |
| `country_of_registration` | Country of Registration | code &rarr; `country` | yes | — | Country in which the organisation is legally registered. |
| `legal_entity_identifier` | Legal Entity Identifier | string | no | ISO-17442 | Twenty-character ISO 17442 Legal Entity Identifier where the party holds one. The only globally unique legal-party identifier, so it is the preferred match key when consolidating supplier records. format `^[A-Z0-9]{18}[0-9]{2}$` |
| `tax_identifier` | Tax Identifier | string | no | — | VAT or equivalent tax registration number in the country of registration. |
| `billing_currency` | Billing Currency | code &rarr; `currency` | no | — | Currency in which the organisation is invoiced. |
| `primary_contact_email` | Primary Contact Email | string | no | — | Operational contact mailbox for the organisation. format `^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$` |
| `primary_contact_phone` | Primary Contact Phone | string | no | ITU-E.164 | Operational contact telephone number in ITU E.164 international form. format `^\+[0-9][0-9 \-]{5,}$` |
| `is_active` | Active Indicator | boolean | yes | — | True when the organisation currently has a live relationship with the airport. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `ORG-001` | ERROR | `'AIRLINE' not in organization_roles or airline is not None` | An organisation acting as an airline must be linked to its airline reference record, otherwise flights cannot be attributed to a billable party. |
| `ORG-002` | WARNING | `legal_entity_identifier is not None` | A Legal Entity Identifier materially improves duplicate detection across finance and operations systems. |
| `ORG-003` | WARNING | `primary_contact_email is not None or primary_contact_phone is not None` | At least one operational contact route must be held for disruption management. |

## Operational Reference

Rules and catalogues that govern how resources are allocated and services are delivered.

**Accountable steward:** Airport Operations Data Steward  
**Entities:** 3

### Ground Handling Service

A service in the catalogue of Annex A to the IATA Standard Ground Handling Agreement. Using the SGHA sections verbatim means a licence, a contract and an invoice line all name the same thing.

**Canonical name:** `handling_service`  
**Physical table:** `ref_handling_service`  
**Class:** reference  
**Change control:** SYNDICATED  
**Standard:** IATA Airport Handling Manual 810 Standard Ground Handling Agreement, Annex A (IATA)  
**Natural key:** `section_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `section_code` | SGHA Section Code | string | yes | IATA-AHM-810 | Section or sub-section number in SGHA Annex A, for example 3 for Passenger Services or 5.1 for Ramp Unit Load Device handling. format `^[0-9]{1,2}(\.[0-9]{1,2})?$` |
| `name` | Service Name | string | yes | — | Name of the service as given in Annex A. |
| `description` | Description | text | no | — | Scope of the service. |
| `is_airside` | Airside Indicator | boolean | yes | — | True when supplying the service requires airside access, and therefore an airside permit and licence. |
| `is_safety_critical` | Safety Critical Indicator | boolean | yes | — | True when the service directly affects flight safety, such as loading, de-icing or fuelling. Drives audit frequency and competence evidence requirements. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `HSV-001` | ERROR | `all(part.isdigit() for part in section_code.split('.'))` | An SGHA section code is a section number, optionally followed by a dot and a sub-section number. |

### Operating Hours

The hours during which a mastered resource is available, expressed per day of week in the aerodrome's local time. Held generically so that a checkpoint, a border post, a lounge and a car park all express availability the same way, which is what makes a single capacity view possible.

**Canonical name:** `operating_hours`  
**Physical table:** `mst_operating_hours`  
**Class:** master  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `resource_entity`, `resource_mdm_id`, `day_of_week`, `sequence_no`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `resource_entity` | Resource Entity Name | string | yes | — | Name of the entity type whose resource these hours describe, for example security_checkpoint. |
| `resource_mdm_id` | Resource Identifier | string | yes | — | MDM identifier of the resource these hours describe. |
| `day_of_week` | Day of Week | integer | yes | ISO-8601 | Day of week per ISO 8601, where 1 is Monday and 7 is Sunday. |
| `sequence_no` | Interval Sequence | integer | yes | — | Ordinal of the interval within the day, allowing split operating periods such as a morning and an evening bank. |
| `open_time` | Opening Time | time | yes | — | Local opening time in HH:MM. format `^([01][0-9]|2[0-3]):[0-5][0-9]$` |
| `close_time` | Closing Time | time | yes | — | Local closing time in HH:MM. A value earlier than the opening time means the interval runs past midnight into the following day. format `^([01][0-9]|2[0-3]):[0-5][0-9]$` |
| `is_24_hour` | Continuous Operation Indicator | boolean | yes | — | True when the resource operates continuously on that day, in which case the times are informational. |

**Quality rules**

| Rule | Severity | Assertion | Rationale |
| --- | --- | --- | --- |
| `OPH-001` | ERROR | `is_24_hour or open_time != close_time` | An interval of zero length is not a valid operating period. |

### Source System

An application that contributes data to, or consumes data from, the MDM. Registering sources explicitly is what makes survivorship deterministic: a trust rank here decides which value wins when two systems disagree.

**Canonical name:** `source_system`  
**Physical table:** `ref_source_system`  
**Class:** reference  
**Change control:** STEWARDED  
**Standard:** ACI Airport Community Recommended Information Services - Semantic Model (ACI World)  
**Natural key:** `system_code`

| Attribute | Term | Type | Mandatory | Standard | Definition |
| --- | --- | --- | --- | --- | --- |
| `system_code` | System Code | string | yes | — | Short code identifying the system, for example AODB or AIP. |
| `name` | System Name | string | yes | — | Full name of the system. |
| `role` | Integration Role | code | yes | — | Whether the system supplies data, receives data, or both. one of `CONTRIBUTOR`, `CONSUMER`, `BIDIRECTIONAL` |
| `trust_rank` | Trust Rank | integer | yes | — | Survivorship precedence, where 1 is the most authoritative. When two contributors supply different values for the same attribute, the lower rank wins. |
| `owner_organization` | Owning Organization | ref &rarr; `organization` | no | — | Organisation accountable for the system. |
| `is_active` | Active Indicator | boolean | yes | — | True when the integration is live. |

## Governance attributes

Bitemporal and stewardship columns applied uniformly to every reference and master entity. Business time answers 'what was true at the airport on date D'. System time answers 'what did the MDM believe on timestamp T'. Together they make every published extract reproducible and auditable, which is what ICAO Annex 15 data-integrity obligations require.

| Attribute | Type | Mandatory | Definition |
| --- | --- | --- | --- |
| `mdm_id` | string | yes | Immutable surrogate identifier of the real-world thing. Never reused, never carries business meaning, stable across all versions and all source systems. |
| `version_no` | integer | yes | Monotonically increasing version counter for the mdm_id. Version 1 is the record as first mastered. |
| `valid_from` | date | yes | Business effective date on which this version's attribute values become true in the real world. For aeronautical data this is normally an AIRAC effective date. |
| `valid_to` | date | yes | Business date on which this version ceases to be true, exclusive. Open-ended versions carry 9999-12-31. |
| `recorded_from` | timestamp | yes | System time at which this version was recorded in the MDM. Set by the platform, never by a source. |
| `recorded_to` | timestamp | yes | System time at which this version was superseded or logically deleted, exclusive. Open rows carry 9999-12-31T23:59:59Z. |
| `is_current` | boolean | yes | Convenience flag, true when recorded_to is open. Maintained by the platform to keep the common query path cheap. |
| `lifecycle_state` | code | yes | Governance state of the record: DRAFT, PENDING_APPROVAL, ACTIVE, DEPRECATED or RETIRED. |
| `source_system` | string | yes | System of record that contributed the surviving values for this version, or MDM when the value was authored by a steward. |
| `steward` | string | yes | Accountable data steward role for this record, resolved from the entity's stewardship assignment at write time. |
| `change_request` | string | no | Identifier of the governed change request that authorised this version. Mandatory for entities whose change_control is GOVERNED. |
| `created_by` | string | yes | Principal that created this version. |
| `created_at` | timestamp | yes | UTC instant at which this version was created. |

## Lifecycle states

| State | Meaning |
| --- | --- |
| `DRAFT` | Authored but not yet submitted. Never published to consumers. |
| `PENDING_APPROVAL` | Submitted on a change request and awaiting steward or authority approval. Never published to consumers. |
| `ACTIVE` | Approved and published. The only state consumers may treat as authoritative. |
| `DEPRECATED` | Still published for backward compatibility but must not be used for new references. A successor is normally recorded. |
| `RETIRED` | Withdrawn from publication. Retained for historical queries against past business dates only. |

## Change control levels

| Level | Meaning |
| --- | --- |
| `GOVERNED` | Change requires an approved change request and, where the attribute is safety-relevant, sign-off by the accountable authority. Applies to aerodrome infrastructure and externally published identifiers. |
| `STEWARDED` | Change requires a named data steward to author or approve it, but no formal change request. |
| `SYNDICATED` | Values are replicated from an external standards body. The MDM never authors them; it only accepts, versions and distributes them. |
