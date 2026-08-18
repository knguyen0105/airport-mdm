# Standards Register

<!-- Generated from model/*.json by `python -m mdm.cli docs`. Edit the model, not this file. -->

The airport does not invent a definition where a recognised body has published one. Each standard below is cited by at least one entity or attribute in the canonical model, and the citation is checked when the model loads, so an unregistered reference cannot creep in.

## ISO-3166-1

**ISO 3166-1 Codes for the representation of names of countries and their subdivisions**  
Authority: ISO

Country identification on all addresses, nationalities and route endpoints.

Cited by 4 model element(s): `country`, `country.iso_alpha_2`, `country.iso_alpha_3`, `country.iso_numeric`

## ISO-4217

**ISO 4217 Currency codes**  
Authority: ISO

Monetary amounts in tariffs, charges and concession agreements.

Cited by 4 model element(s): `currency`, `currency.iso_code`, `currency.minor_unit`, `currency.numeric_code`

## ISO-639-1

**ISO 639-1 Codes for the representation of names of languages**  
Authority: ISO

Language of passenger-facing content and announcements.

Cited by 2 model element(s): `language`, `language.iso_code`

## ISO-8601

**ISO 8601 Date and time format**  
Authority: ISO

All date, time and duration values, stored in UTC.

Cited by 1 model element(s): `operating_hours.day_of_week`

## IANA-TZ

**IANA Time Zone Database**  
Authority: IANA

Local time derivation for schedules and operating hours.

Cited by 2 model element(s): `time_zone`, `time_zone.tz_name`

## UNECE-REC20

**UN/CEFACT Recommendation 20 Codes for Units of Measure Used in International Trade**  
Authority: UNECE

Units for all physical quantities (length, mass, area, volume).

Cited by 2 model element(s): `unit_of_measure`, `unit_of_measure.common_code`

## ISO-17442

**ISO 17442 Legal Entity Identifier (LEI)**  
Authority: ISO / GLEIF

Globally unique identification of legal parties, used as the preferred match key when consolidating supplier and airline records.

Cited by 1 model element(s): `organization.legal_entity_identifier`

## ITU-E.164

**ITU-T Recommendation E.164 The international public telecommunication numbering plan**  
Authority: ITU-T

Format of every telephone number held against a business partner.

Cited by 1 model element(s): `organization.primary_contact_phone`

## ICAO-DOC-7910

**ICAO Doc 7910 Location Indicators**  
Authority: ICAO

Four-letter location indicator for the aerodrome and all route endpoints.

Cited by 3 model element(s): `aerodrome.icao_code`, `airport`, `airport.icao_code`

## ICAO-DOC-8585

**ICAO Doc 8585 Designators for Aircraft Operating Agencies, Aeronautical Authorities and Services**  
Authority: ICAO

Three-letter airline designator and radio telephony call sign.

Cited by 2 model element(s): `airline.call_sign`, `airline.icao_designator`

## ICAO-DOC-8643

**ICAO Doc 8643 Aircraft Type Designators**  
Authority: ICAO

Aircraft type designation used in the ATC flight plan.

Cited by 2 model element(s): `aircraft_type`, `aircraft_type.icao_type_designator`

## ICAO-DOC-4444

**ICAO Doc 4444 Procedures for Air Navigation Services - Air Traffic Management**  
Authority: ICAO

Wake turbulence categories and separation minima.

Cited by 2 model element(s): `aircraft_type.wake_turbulence_category`, `wake_turbulence_category`

## ICAO-ANNEX-14

**ICAO Annex 14 Aerodromes, Volume I Aerodrome Design and Operations**  
Authority: ICAO

Aerodrome reference code, runway and taxiway design characteristics, declared distances.

Cited by 23 model element(s): `aerodrome.arp_latitude`, `aerodrome.arp_longitude`, `aerodrome.certificate_reference`, `aerodrome.elevation_m`, `aerodrome.reference_temperature_c`, `aerodrome_reference_code`, `aerodrome_reference_code.code_letter`, `aerodrome_reference_code.code_number`, `aircraft_type.aerodrome_reference_code`, `aircraft_type.outer_main_gear_span_m`, `aircraft_type.wingspan_m`, `runway.designator` …

## ICAO-ANNEX-15

**ICAO Annex 15 Aeronautical Information Services**  
Authority: ICAO

Obligation to publish accurate, timely aerodrome data; AIRAC effective dating.

Cited by 1 model element(s): `aerodrome.aip_effective_date`

## AIXM-5.1

**Aeronautical Information Exchange Model 5.1**  
Authority: EUROCONTROL / FAA

Structure and vocabulary for physical aerodrome infrastructure entities.

Cited by 8 model element(s): `aerodrome`, `aircraft_stand`, `apron`, `de_icing_pad`, `runway`, `runway_direction`, `surface_composition`, `taxiway`

## IATA-RES-763

**IATA Resolution 763 Location Identifiers**  
Authority: IATA

Three-character location identifier for the aerodrome and city.

Cited by 3 model element(s): `aerodrome.iata_code`, `airport.iata_city_code`, `airport.iata_code`

## IATA-RES-762

**IATA Resolution 762 Airline Designators**  
Authority: IATA

Two-character airline designator used in commercial schedules and ticketing.

Cited by 3 model element(s): `airline`, `airline.accounting_prefix`, `airline.iata_designator`

## IATA-SSIM

**IATA Standard Schedules Information Manual**  
Authority: IATA

Service type codes, seasons, schedule data element formats.

Cited by 4 model element(s): `aircraft_type.iata_type_code`, `season.code`, `service_type`, `service_type.code`

## IATA-AHM-730

**IATA Airport Handling Manual 730 Codes to be Used in Aircraft Movement and Diversion Messages**  
Authority: IATA

Standard two-character delay codes.

Cited by 2 model element(s): `delay_code`, `delay_code.code`

## IATA-AHM-810

**IATA Airport Handling Manual 810 Standard Ground Handling Agreement, Annex A**  
Authority: IATA

Catalogue of ground handling service sections and sub-sections.

Cited by 3 model element(s): `handling_licence`, `handling_service`, `handling_service.section_code`

## IATA-RP-1745

**IATA Recommended Practice 1745 Baggage Information Messages**  
Authority: IATA

Baggage status codes carried in BSM/BPM messages.

Cited by 1 model element(s): `baggage_status_code`

## IATA-WSG

**IATA Worldwide Airport Slot Guidelines**  
Authority: IATA / ACI / WWACG

Slot coordination level, scheduling seasons, capacity declaration.

Cited by 3 model element(s): `season`, `season.start_date`, `slot_coordination_level`

## ACRIS

**ACI Airport Community Recommended Information Services - Semantic Model**  
Authority: ACI World

Canonical naming and structure for airport resources, flights and movements.

Cited by 16 model element(s): `airline_operation`, `baggage_make_up_unit`, `baggage_reclaim_unit`, `boarding_gate`, `car_park`, `check_in_desk`, `gate_stand_association`, `lounge`, `movement_type`, `operating_hours`, `organization`, `pier` …

## ICAO-DOC-9303

**ICAO Doc 9303 Machine Readable Travel Documents**  
Authority: ICAO

Border control post capability and document reading requirements.

Cited by 1 model element(s): `border_control_post`

