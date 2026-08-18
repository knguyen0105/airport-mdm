-- Generated from the canonical model. Do not edit by hand;
-- change model/*.json and regenerate with:  python -m mdm.cli ddl
-- Model Airport Canonical Reference Data Model v1.0.0

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- MDM platform tables
-- ---------------------------------------------------------------------------

-- Governed change requests.  An entity whose change_control is GOVERNED cannot
-- reach lifecycle_state ACTIVE except through an APPROVED request.
CREATE TABLE IF NOT EXISTS mdm_change_request (
    cr_id           TEXT PRIMARY KEY,
    title           TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    rationale       TEXT    NOT NULL,
    state           TEXT    NOT NULL CHECK (state IN
                        ('DRAFT','SUBMITTED','APPROVED','REJECTED','APPLIED')),
    requested_by    TEXT    NOT NULL,
    requested_at    TEXT    NOT NULL,
    decided_by      TEXT,
    decided_at      TEXT,
    decision_note   TEXT,
    applied_at      TEXT
);

-- Crosswalk from a contributing system's local key to the MDM identifier.
-- This is what makes the MDM id adoptable without forcing every source to
-- renumber its own records.
CREATE TABLE IF NOT EXISTS mdm_xref (
    entity_name     TEXT    NOT NULL,
    mdm_id          TEXT    NOT NULL,
    source_system   TEXT    NOT NULL,
    source_key      TEXT    NOT NULL,
    confidence      REAL    NOT NULL DEFAULT 1.0
                        CHECK (confidence > 0 AND confidence <= 1),
    match_method    TEXT    NOT NULL DEFAULT 'DETERMINISTIC'
                        CHECK (match_method IN
                            ('DETERMINISTIC','PROBABILISTIC','MANUAL')),
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (entity_name, source_system, source_key)
);
CREATE INDEX IF NOT EXISTS ix_xref_mdm_id ON mdm_xref (entity_name, mdm_id);

-- Findings raised by the data quality engine, one row per rule violation per run.
CREATE TABLE IF NOT EXISTS mdm_dq_finding (
    finding_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          TEXT    NOT NULL,
    run_at          TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    mdm_id          TEXT,
    natural_key     TEXT,
    rule_id         TEXT    NOT NULL,
    severity        TEXT    NOT NULL CHECK (severity IN ('ERROR','WARNING','INFO')),
    message         TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_dq_run ON mdm_dq_finding (run_id, severity);
CREATE INDEX IF NOT EXISTS ix_dq_entity ON mdm_dq_finding (entity_name, rule_id);

-- Append-only journal.  Rows are never updated or deleted.
CREATE TABLE IF NOT EXISTS mdm_audit (
    audit_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at     TEXT    NOT NULL,
    actor           TEXT    NOT NULL,
    action          TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    mdm_id          TEXT,
    version_no      INTEGER,
    change_request  TEXT,
    detail          TEXT
);
CREATE INDEX IF NOT EXISTS ix_audit_entity ON mdm_audit (entity_name, mdm_id);

-- Published extracts, so a consumer can prove which snapshot it received.
CREATE TABLE IF NOT EXISTS mdm_publication (
    publication_id  TEXT PRIMARY KEY,
    published_at    TEXT    NOT NULL,
    business_date   TEXT    NOT NULL,
    entity_name     TEXT    NOT NULL,
    record_count    INTEGER NOT NULL,
    content_hash    TEXT    NOT NULL,
    published_by    TEXT    NOT NULL
);

-- ---------------------------------------------------------------------------
-- Canonical entities
-- ---------------------------------------------------------------------------

-- Aerodrome Reference Code (GLOBAL_REFERENCE) -- conforms to ICAO-ANNEX-14
-- The ICAO Annex 14 code, made of a code number for reference field length and a code letter for wingspan and main gear span. It is the common currency in which aircraft requirements and infrastructure capability are both expressed, so compatibility becomes a comparison rather than a judgement.
CREATE TABLE IF NOT EXISTS ref_aerodrome_reference_code (
    code            TEXT    NOT NULL,
    code_number     INTEGER NOT NULL,
    code_letter     TEXT    NOT NULL,
    wingspan_min_m  REAL    NOT NULL,
    wingspan_max_m  REAL    NOT NULL,
    reference_field_length_min_m REAL    NOT NULL,
    example_aircraft TEXT,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_aerodrome_reference_code_nk
    ON ref_aerodrome_reference_code (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_aerodrome_reference_code_current
    ON ref_aerodrome_reference_code (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_aerodrome_reference_code_id
    ON ref_aerodrome_reference_code (mdm_id, version_no);

-- Baggage Status Code (GLOBAL_REFERENCE) -- conforms to IATA-RP-1745
-- A milestone in a bag's journey, normalised from the baggage handling events exchanged in IATA Recommended Practice 1745 messages. The airport's baggage handling system and the airline departure control systems must agree on this vocabulary for reconciliation to work; the codes below are the airport's normalised set, mapped to the message-level values on ingest.
CREATE TABLE IF NOT EXISTS ref_baggage_status_code (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    is_terminal_status INTEGER NOT NULL DEFAULT 0 CHECK (is_terminal_status IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_baggage_status_code_nk
    ON ref_baggage_status_code (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_baggage_status_code_current
    ON ref_baggage_status_code (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_baggage_status_code_id
    ON ref_baggage_status_code (mdm_id, version_no);

-- Currency (GLOBAL_REFERENCE) -- conforms to ISO-4217
-- A monetary unit listed in ISO 4217. Every monetary amount held anywhere in the airport estate must reference one.
CREATE TABLE IF NOT EXISTS ref_currency (
    iso_code        TEXT    NOT NULL,
    numeric_code    TEXT,
    name            TEXT    NOT NULL,
    minor_unit      INTEGER NOT NULL,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_currency_nk
    ON ref_currency (iso_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_currency_current
    ON ref_currency (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_currency_id
    ON ref_currency (mdm_id, version_no);

-- Delay Code (GLOBAL_REFERENCE) -- conforms to IATA-AHM-730
-- Standard code attributing the cause of a departure delay, per IATA AHM 730. Because delay cost is allocated between the airport, the airline and the handler on the basis of this code, its definitions are contractually significant.
CREATE TABLE IF NOT EXISTS ref_delay_code (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    category        TEXT    NOT NULL CHECK (category IN ('AIRLINE','AIRPORT','GROUND_HANDLING','ATFM','WEATHER','GOVERNMENT','REACTIONARY','MISCELLANEOUS')),
    responsible_party TEXT,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_delay_code_nk
    ON ref_delay_code (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_delay_code_current
    ON ref_delay_code (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_delay_code_id
    ON ref_delay_code (mdm_id, version_no);

-- Ground Handling Service (OPERATIONAL_REF) -- conforms to IATA-AHM-810
-- A service in the catalogue of Annex A to the IATA Standard Ground Handling Agreement. Using the SGHA sections verbatim means a licence, a contract and an invoice line all name the same thing.
CREATE TABLE IF NOT EXISTS ref_handling_service (
    section_code    TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    description     TEXT,
    is_airside      INTEGER NOT NULL DEFAULT 1 CHECK (is_airside IN (0,1)),
    is_safety_critical INTEGER NOT NULL DEFAULT 0 CHECK (is_safety_critical IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_handling_service_nk
    ON ref_handling_service (section_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_handling_service_current
    ON ref_handling_service (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_handling_service_id
    ON ref_handling_service (mdm_id, version_no);

-- Language (GLOBAL_REFERENCE) -- conforms to ISO-639-1
-- A human language identified per ISO 639-1, used to tag passenger-facing content, announcements and signage.
CREATE TABLE IF NOT EXISTS ref_language (
    iso_code        TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    native_name     TEXT,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_language_nk
    ON ref_language (iso_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_language_current
    ON ref_language (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_language_id
    ON ref_language (mdm_id, version_no);

-- Movement Type (GLOBAL_REFERENCE) -- conforms to ACRIS
-- Direction of an aircraft movement relative to this aerodrome, per the ACRIS semantic model. Every operational event, resource allocation and charge attaches to exactly one movement.
CREATE TABLE IF NOT EXISTS ref_movement_type (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    description     TEXT    NOT NULL,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_movement_type_nk
    ON ref_movement_type (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_movement_type_current
    ON ref_movement_type (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_movement_type_id
    ON ref_movement_type (mdm_id, version_no);

-- Operating Hours (OPERATIONAL_REF) -- conforms to ACRIS
-- The hours during which a mastered resource is available, expressed per day of week in the aerodrome's local time. Held generically so that a checkpoint, a border post, a lounge and a car park all express availability the same way, which is what makes a single capacity view possible.
CREATE TABLE IF NOT EXISTS mst_operating_hours (
    resource_entity TEXT    NOT NULL,
    resource_mdm_id TEXT    NOT NULL,
    day_of_week     INTEGER NOT NULL,
    sequence_no     INTEGER NOT NULL DEFAULT 1,
    open_time       TEXT    NOT NULL,
    close_time      TEXT    NOT NULL,
    is_24_hour      INTEGER NOT NULL DEFAULT 0 CHECK (is_24_hour IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_operating_hours_nk
    ON mst_operating_hours (resource_entity, resource_mdm_id, day_of_week, sequence_no, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_operating_hours_current
    ON mst_operating_hours (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_operating_hours_id
    ON mst_operating_hours (mdm_id, version_no);

-- Scheduling Season (GLOBAL_REFERENCE) -- conforms to IATA-WSG
-- A scheduling period defined by IATA, either Northern Summer or Northern Winter. Slots, capacity declarations and published schedules are all bounded by a season, so it is the natural validity window for much operational reference data.
CREATE TABLE IF NOT EXISTS ref_season (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    start_date      TEXT    NOT NULL,
    end_date        TEXT    NOT NULL,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_season_nk
    ON ref_season (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_season_current
    ON ref_season (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_season_id
    ON ref_season (mdm_id, version_no);

-- Service Type (GLOBAL_REFERENCE) -- conforms to IATA-SSIM
-- Single-character code classifying the commercial and operational nature of a flight, as defined in IATA SSIM Appendix C. Drives whether a movement is billed, counted in scheduled traffic statistics and offered passenger facilities.
CREATE TABLE IF NOT EXISTS ref_service_type (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    is_scheduled    INTEGER NOT NULL DEFAULT 1 CHECK (is_scheduled IN (0,1)),
    carries_passengers INTEGER NOT NULL DEFAULT 1 CHECK (carries_passengers IN (0,1)),
    carries_cargo   INTEGER NOT NULL DEFAULT 0 CHECK (carries_cargo IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_service_type_nk
    ON ref_service_type (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_service_type_current
    ON ref_service_type (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_service_type_id
    ON ref_service_type (mdm_id, version_no);

-- Slot Coordination Level (GLOBAL_REFERENCE) -- conforms to IATA-WSG
-- The IATA Worldwide Airport Slot Guidelines designation of how airport capacity is allocated, ranging from no intervention to full coordination. It determines whether an airline must hold a slot to operate.
CREATE TABLE IF NOT EXISTS ref_slot_coordination_level (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    description     TEXT    NOT NULL,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_slot_coordination_level_nk
    ON ref_slot_coordination_level (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_slot_coordination_level_current
    ON ref_slot_coordination_level (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_slot_coordination_level_id
    ON ref_slot_coordination_level (mdm_id, version_no);

-- Surface Composition (GLOBAL_REFERENCE) -- conforms to AIXM-5.1
-- Material composition of a movement area surface, taken from the AIXM 5.1 SurfaceCompositionType code list. Determines maintenance regime, friction expectations and permissible aircraft loading.
CREATE TABLE IF NOT EXISTS ref_surface_composition (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    is_paved        INTEGER NOT NULL DEFAULT 1 CHECK (is_paved IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_surface_composition_nk
    ON ref_surface_composition (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_surface_composition_current
    ON ref_surface_composition (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_surface_composition_id
    ON ref_surface_composition (mdm_id, version_no);

-- Time Zone (GLOBAL_REFERENCE) -- conforms to IANA-TZ
-- A named region sharing a rule set for offset from UTC, taken from the IANA Time Zone Database. Schedules are stored in UTC and rendered to local time through this entity, so daylight saving transitions never have to be encoded by hand.
CREATE TABLE IF NOT EXISTS ref_time_zone (
    tz_name         TEXT    NOT NULL,
    utc_offset_standard_minutes INTEGER NOT NULL,
    observes_dst    INTEGER NOT NULL DEFAULT 0 CHECK (observes_dst IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_time_zone_nk
    ON ref_time_zone (tz_name, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_time_zone_current
    ON ref_time_zone (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_time_zone_id
    ON ref_time_zone (mdm_id, version_no);

-- Traffic Type (GLOBAL_REFERENCE) -- conforms to ACRIS
-- Classification of a movement by the border-control regime that applies to its passengers. It is the attribute that decides which piers, gates and passenger flows a flight may use, so it is safety- and compliance-relevant rather than merely statistical.
CREATE TABLE IF NOT EXISTS ref_traffic_type (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    requires_border_control INTEGER NOT NULL CHECK (requires_border_control IN (0,1)),
    requires_customs INTEGER NOT NULL CHECK (requires_customs IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_traffic_type_nk
    ON ref_traffic_type (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_traffic_type_current
    ON ref_traffic_type (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_traffic_type_id
    ON ref_traffic_type (mdm_id, version_no);

-- Unit of Measure (GLOBAL_REFERENCE) -- conforms to UNECE-REC20
-- A unit in which a physical quantity is expressed, identified by its UN/CEFACT Recommendation 20 common code. Mandating this list prevents the metre/foot and kilogram/pound ambiguities that are a recurring source of operational error.
CREATE TABLE IF NOT EXISTS ref_unit_of_measure (
    common_code     TEXT    NOT NULL,
    symbol          TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    quantity_kind   TEXT    NOT NULL CHECK (quantity_kind IN ('LENGTH','MASS','AREA','VOLUME','TIME','SPEED','ANGLE','COUNT','PRESSURE','TEMPERATURE')),
    si_factor       REAL,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_unit_of_measure_nk
    ON ref_unit_of_measure (common_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_unit_of_measure_current
    ON ref_unit_of_measure (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_unit_of_measure_id
    ON ref_unit_of_measure (mdm_id, version_no);

-- Wake Turbulence Category (GLOBAL_REFERENCE) -- conforms to ICAO-DOC-4444
-- Classification of an aircraft by the strength of the wake vortex it generates, which fixes the separation that must be applied to following traffic and therefore the achievable runway throughput.
CREATE TABLE IF NOT EXISTS ref_wake_turbulence_category (
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    description     TEXT    NOT NULL,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_wake_turbulence_category_nk
    ON ref_wake_turbulence_category (code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_wake_turbulence_category_current
    ON ref_wake_turbulence_category (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_wake_turbulence_category_id
    ON ref_wake_turbulence_category (mdm_id, version_no);

-- Aircraft Type (GLOBAL_REFERENCE) -- conforms to ICAO-DOC-8643
-- A model of aircraft, characterised by the physical and performance attributes that determine which infrastructure at the aerodrome can accept it.
CREATE TABLE IF NOT EXISTS ref_aircraft_type (
    icao_type_designator TEXT    NOT NULL,
    iata_type_code  TEXT,
    manufacturer    TEXT    NOT NULL,
    model_name      TEXT    NOT NULL,
    wake_turbulence_category TEXT    NOT NULL,
    aerodrome_reference_code TEXT    NOT NULL,
    wingspan_m      REAL    NOT NULL,
    length_m        REAL    NOT NULL,
    outer_main_gear_span_m REAL,
    mtow_kg         REAL,
    typical_seats   INTEGER,
    engine_type     TEXT    CHECK (engine_type IS NULL OR engine_type IN ('JET','TURBOPROP','PISTON','ELECTRIC')),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_aircraft_type_nk
    ON ref_aircraft_type (icao_type_designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_aircraft_type_current
    ON ref_aircraft_type (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_aircraft_type_id
    ON ref_aircraft_type (mdm_id, version_no);

-- Country (GLOBAL_REFERENCE) -- conforms to ISO-3166-1
-- A geopolitical entity listed in ISO 3166-1. Used wherever a nationality, a jurisdiction, an address or a route endpoint must be identified unambiguously.
CREATE TABLE IF NOT EXISTS ref_country (
    iso_alpha_2     TEXT    NOT NULL,
    iso_alpha_3     TEXT    NOT NULL,
    iso_numeric     TEXT,
    short_name      TEXT    NOT NULL,
    official_name   TEXT,
    default_currency TEXT,
    is_visa_exempt  INTEGER NOT NULL DEFAULT 0 CHECK (is_visa_exempt IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_country_nk
    ON ref_country (iso_alpha_2, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_country_current
    ON ref_country (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_country_id
    ON ref_country (mdm_id, version_no);

-- Airline (GLOBAL_REFERENCE) -- conforms to IATA-RES-762
-- An aircraft operating agency. Held as reference data keyed on its ICAO designator; its commercial relationship with this airport is held separately as an Airline Operation.
CREATE TABLE IF NOT EXISTS ref_airline (
    icao_designator TEXT    NOT NULL,
    iata_designator TEXT,
    name            TEXT    NOT NULL,
    call_sign       TEXT,
    country         TEXT,
    accounting_prefix TEXT,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_airline_nk
    ON ref_airline (icao_designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_airline_current
    ON ref_airline (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_airline_id
    ON ref_airline (mdm_id, version_no);

-- Airport (GLOBAL_REFERENCE) -- conforms to ICAO-DOC-7910
-- Any aerodrome worldwide that may appear as an origin, destination or alternate on a flight handled at this airport. Distinct from the Aerodrome entity, which describes this airport's own estate in full detail.
CREATE TABLE IF NOT EXISTS ref_airport (
    icao_code       TEXT    NOT NULL,
    iata_code       TEXT,
    name            TEXT    NOT NULL,
    city_name       TEXT,
    iata_city_code  TEXT,
    country         TEXT    NOT NULL,
    time_zone       TEXT,
    latitude        REAL,
    longitude       REAL,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_airport_nk
    ON ref_airport (icao_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_airport_current
    ON ref_airport (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_airport_id
    ON ref_airport (mdm_id, version_no);
CREATE UNIQUE INDEX IF NOT EXISTS ux_airport_iata_code
    ON ref_airport (iata_code, valid_from)
    WHERE is_current = 1 AND iata_code IS NOT NULL;

-- Organization (BUSINESS_PARTNER) -- conforms to ACRIS
-- A legal party with which the airport has an operational or commercial relationship. Mastered once and referenced everywhere, so that an airline that is also a handler and a concession tenant is one record with three roles rather than three records.
CREATE TABLE IF NOT EXISTS mst_organization (
    organization_code TEXT    NOT NULL,
    legal_name      TEXT    NOT NULL,
    trading_name    TEXT,
    organization_roles TEXT    NOT NULL,
    airline         TEXT,
    country_of_registration TEXT    NOT NULL,
    legal_entity_identifier TEXT,
    tax_identifier  TEXT,
    billing_currency TEXT,
    primary_contact_email TEXT,
    primary_contact_phone TEXT,
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_organization_nk
    ON mst_organization (organization_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_organization_current
    ON mst_organization (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_organization_id
    ON mst_organization (mdm_id, version_no);

-- Aerodrome (AERODROME_INFRA) -- conforms to AIXM-5.1
-- The airport itself as a certificated aerodrome: the defined area of land and buildings intended for the arrival, departure and surface movement of aircraft. This is the root of the infrastructure hierarchy and the anchor for every physical resource the airport masters.
CREATE TABLE IF NOT EXISTS mst_aerodrome (
    icao_code       TEXT    NOT NULL,
    iata_code       TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    country         TEXT    NOT NULL,
    time_zone       TEXT    NOT NULL,
    arp_latitude    REAL    NOT NULL,
    arp_longitude   REAL    NOT NULL,
    elevation_m     REAL    NOT NULL,
    magnetic_variation_deg REAL,
    reference_temperature_c REAL,
    aerodrome_reference_code TEXT    NOT NULL,
    slot_coordination_level TEXT    NOT NULL,
    operator_organization TEXT,
    certificate_reference TEXT,
    certificate_expiry_date TEXT,
    aip_effective_date TEXT,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_aerodrome_nk
    ON mst_aerodrome (icao_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_aerodrome_current
    ON mst_aerodrome (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_aerodrome_id
    ON mst_aerodrome (mdm_id, version_no);

-- Source System (OPERATIONAL_REF) -- conforms to ACRIS
-- An application that contributes data to, or consumes data from, the MDM. Registering sources explicitly is what makes survivorship deterministic: a trust rank here decides which value wins when two systems disagree.
CREATE TABLE IF NOT EXISTS ref_source_system (
    system_code     TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    role            TEXT    NOT NULL CHECK (role IN ('CONTRIBUTOR','CONSUMER','BIDIRECTIONAL')),
    trust_rank      INTEGER NOT NULL,
    owner_organization TEXT,
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_source_system_nk
    ON ref_source_system (system_code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_source_system_current
    ON ref_source_system (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_source_system_id
    ON ref_source_system (mdm_id, version_no);

-- Apron (AERODROME_INFRA) -- conforms to AIXM-5.1
-- A defined area intended to accommodate aircraft for the loading and unloading of passengers, mail or cargo, and for fuelling, parking or maintenance. Aprons group the aircraft stands.
CREATE TABLE IF NOT EXISTS mst_apron (
    aerodrome       TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    name            TEXT,
    surface_composition TEXT    NOT NULL,
    usage           TEXT    NOT NULL CHECK (usage IN ('PASSENGER','CARGO','MAINTENANCE','GENERAL_AVIATION','REMOTE_PARKING','DE_ICING','MIXED')),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_apron_nk
    ON mst_apron (aerodrome, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_apron_current
    ON mst_apron (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_apron_id
    ON mst_apron (mdm_id, version_no);

-- Car Park (AERODROME_INFRA) -- conforms to ACRIS
-- A landside area for parking road vehicles, whether for passengers, staff or rental operators. Mastered because parking is a principal non-aeronautical revenue stream and must reconcile to the commercial systems.
CREATE TABLE IF NOT EXISTS mst_car_park (
    aerodrome       TEXT    NOT NULL,
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    park_type       TEXT    NOT NULL CHECK (park_type IN ('SHORT_STAY','LONG_STAY','PREMIUM','STAFF','RENTAL','DROP_OFF','COACH','MOTORCYCLE')),
    space_count     INTEGER NOT NULL,
    accessible_space_count INTEGER,
    ev_charging_space_count INTEGER DEFAULT 0,
    walking_time_to_terminal_minutes INTEGER,
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_car_park_nk
    ON mst_car_park (aerodrome, code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_car_park_current
    ON mst_car_park (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_car_park_id
    ON mst_car_park (mdm_id, version_no);

-- De-Icing Pad (AERODROME_INFRA) -- conforms to AIXM-5.1
-- A remote area on which aircraft are de-iced and anti-iced, with glycol containment. Remote de-icing preserves holdover time by treating the aircraft close to the runway, so pad count and position are decisive for winter capacity.
CREATE TABLE IF NOT EXISTS mst_de_icing_pad (
    aerodrome       TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    position_count  INTEGER NOT NULL,
    max_aerodrome_reference_code TEXT    NOT NULL,
    has_glycol_recovery INTEGER NOT NULL DEFAULT 1 CHECK (has_glycol_recovery IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_de_icing_pad_nk
    ON mst_de_icing_pad (aerodrome, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_de_icing_pad_current
    ON mst_de_icing_pad (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_de_icing_pad_id
    ON mst_de_icing_pad (mdm_id, version_no);

-- Ground Handling Licence (BUSINESS_PARTNER) -- conforms to IATA-AHM-810
-- Authorisation for an organisation to supply a specific ground handling service at this aerodrome for a stated period. Access to the airside market is normally limited by law, so the licence set is legally significant, not merely informational.
CREATE TABLE IF NOT EXISTS mst_handling_licence (
    aerodrome       TEXT    NOT NULL,
    organization    TEXT    NOT NULL,
    handling_service TEXT    NOT NULL,
    licence_reference TEXT,
    licence_start_date TEXT    NOT NULL,
    licence_end_date TEXT    NOT NULL,
    is_self_handling INTEGER NOT NULL DEFAULT 0 CHECK (is_self_handling IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_handling_licence_nk
    ON mst_handling_licence (aerodrome, organization, handling_service, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_handling_licence_current
    ON mst_handling_licence (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_handling_licence_id
    ON mst_handling_licence (mdm_id, version_no);

-- Runway (AERODROME_INFRA) -- conforms to AIXM-5.1
-- A defined rectangular area on the aerodrome prepared for the landing and take-off of aircraft. Modelled as the physical strip; the two usable directions are held separately because their declared distances and approach aids differ.
CREATE TABLE IF NOT EXISTS mst_runway (
    aerodrome       TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    length_m        REAL    NOT NULL,
    width_m         REAL    NOT NULL,
    surface_composition TEXT    NOT NULL,
    pcn             TEXT,
    aerodrome_reference_code TEXT    NOT NULL,
    has_rapid_exit_taxiway INTEGER NOT NULL DEFAULT 0 CHECK (has_rapid_exit_taxiway IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_runway_nk
    ON mst_runway (aerodrome, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_runway_current
    ON mst_runway (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_runway_id
    ON mst_runway (mdm_id, version_no);

-- Taxiway (AERODROME_INFRA) -- conforms to AIXM-5.1
-- A defined path on the aerodrome established for the taxiing of aircraft, connecting one part of the aerodrome to another. Its width and clearances cap the reference code of aircraft that may route over it.
CREATE TABLE IF NOT EXISTS mst_taxiway (
    aerodrome       TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    width_m         REAL    NOT NULL,
    surface_composition TEXT    NOT NULL,
    max_code_letter TEXT    NOT NULL,
    is_rapid_exit   INTEGER NOT NULL DEFAULT 0 CHECK (is_rapid_exit IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_taxiway_nk
    ON mst_taxiway (aerodrome, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_taxiway_current
    ON mst_taxiway (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_taxiway_id
    ON mst_taxiway (mdm_id, version_no);

-- Terminal (AERODROME_INFRA) -- conforms to ACRIS
-- A building in which passengers are processed between the landside and the airside of the aerodrome. The terminal is the top of the passenger-facility hierarchy and the unit at which most capacity is declared.
CREATE TABLE IF NOT EXISTS mst_terminal (
    aerodrome       TEXT    NOT NULL,
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    traffic_capability TEXT    NOT NULL CHECK (traffic_capability IN ('DOMESTIC','INTERNATIONAL','SWING','ALL')),
    design_capacity_pax_year INTEGER,
    design_capacity_pax_peak_hour INTEGER,
    gross_floor_area_m2 REAL,
    opening_date    TEXT,
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_terminal_nk
    ON mst_terminal (aerodrome, code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_terminal_current
    ON mst_terminal (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_terminal_id
    ON mst_terminal (mdm_id, version_no);

-- Aircraft Stand (AERODROME_INFRA) -- conforms to AIXM-5.1
-- A designated area on an apron intended to be used for parking a single aircraft. The stand is the scarcest and most contended physical resource an airport masters, and its compatibility attributes drive every allocation decision.
CREATE TABLE IF NOT EXISTS mst_aircraft_stand (
    apron           TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    stand_type      TEXT    NOT NULL CHECK (stand_type IN ('CONTACT','REMOTE')),
    max_aerodrome_reference_code TEXT    NOT NULL,
    max_wingspan_m  REAL    NOT NULL,
    max_length_m    REAL    NOT NULL,
    is_mars         INTEGER NOT NULL DEFAULT 0 CHECK (is_mars IN (0,1)),
    mars_sibling_designators TEXT,
    boarding_bridge_count INTEGER NOT NULL DEFAULT 0,
    has_fixed_electrical_ground_power INTEGER NOT NULL DEFAULT 0 CHECK (has_fixed_electrical_ground_power IN (0,1)),
    has_preconditioned_air INTEGER NOT NULL DEFAULT 0 CHECK (has_preconditioned_air IN (0,1)),
    has_fuel_hydrant INTEGER NOT NULL DEFAULT 0 CHECK (has_fuel_hydrant IN (0,1)),
    requires_pushback INTEGER NOT NULL DEFAULT 1 CHECK (requires_pushback IN (0,1)),
    docking_guidance_system TEXT    CHECK (docking_guidance_system IS NULL OR docking_guidance_system IN ('NONE','MARSHALLER','AGNIS','VDGS','A_VDGS')),
    traffic_capability TEXT    NOT NULL CHECK (traffic_capability IN ('DOMESTIC','INTERNATIONAL','SWING','ALL')),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_aircraft_stand_nk
    ON mst_aircraft_stand (apron, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_aircraft_stand_current
    ON mst_aircraft_stand (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_aircraft_stand_id
    ON mst_aircraft_stand (mdm_id, version_no);

-- Baggage Make-Up Unit (AERODROME_INFRA) -- conforms to ACRIS
-- The airside position at which departing hold baggage is sorted and loaded into containers or carts for a flight. Allocated per flight in parallel with the stand, so its count is a hard constraint on peak departures.
CREATE TABLE IF NOT EXISTS mst_baggage_make_up_unit (
    terminal        TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    unit_type       TEXT    NOT NULL CHECK (unit_type IN ('CAROUSEL','LATERAL','CHUTE','PIER')),
    container_positions INTEGER,
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_baggage_make_up_unit_nk
    ON mst_baggage_make_up_unit (terminal, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_baggage_make_up_unit_current
    ON mst_baggage_make_up_unit (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_baggage_make_up_unit_id
    ON mst_baggage_make_up_unit (mdm_id, version_no);

-- Baggage Reclaim Unit (AERODROME_INFRA) -- conforms to ACRIS
-- The carousel or belt on which arriving hold baggage is presented to passengers. Its presentation length caps how many bags can be displayed at once and therefore how many flights can be delivered concurrently.
CREATE TABLE IF NOT EXISTS mst_baggage_reclaim_unit (
    terminal        TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    unit_type       TEXT    NOT NULL CHECK (unit_type IN ('FLAT_CAROUSEL','INCLINED_CAROUSEL','LINEAR_BELT','OVERSIZE')),
    presentation_length_m REAL,
    traffic_capability TEXT    NOT NULL CHECK (traffic_capability IN ('DOMESTIC','INTERNATIONAL','SWING','ALL')),
    handles_oversize INTEGER NOT NULL DEFAULT 0 CHECK (handles_oversize IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_baggage_reclaim_unit_nk
    ON mst_baggage_reclaim_unit (terminal, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_baggage_reclaim_unit_current
    ON mst_baggage_reclaim_unit (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_baggage_reclaim_unit_id
    ON mst_baggage_reclaim_unit (mdm_id, version_no);

-- Border Control Post (AERODROME_INFRA) -- conforms to ICAO-DOC-9303
-- A location at which the State border authority checks travel documents on entry to or exit from the State. Its position fixes which piers may serve which traffic types, so it constrains the whole terminal layout.
CREATE TABLE IF NOT EXISTS mst_border_control_post (
    terminal        TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    direction       TEXT    NOT NULL CHECK (direction IN ('ARRIVAL','DEPARTURE','BIDIRECTIONAL')),
    manned_booth_count INTEGER NOT NULL,
    egate_count     INTEGER NOT NULL DEFAULT 0,
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_border_control_post_nk
    ON mst_border_control_post (terminal, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_border_control_post_current
    ON mst_border_control_post (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_border_control_post_id
    ON mst_border_control_post (mdm_id, version_no);

-- Check-In Desk (AERODROME_INFRA) -- conforms to ACRIS
-- A landside position at which passengers are accepted for a flight and hold baggage is taken. Allocated to airlines in contiguous groups, which is why the group is mastered alongside the individual desk.
CREATE TABLE IF NOT EXISTS mst_check_in_desk (
    terminal        TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    desk_group      TEXT,
    desk_type       TEXT    NOT NULL CHECK (desk_type IN ('STANDARD','SELF_SERVICE_BAG_DROP','OVERSIZE_BAGGAGE','PREMIUM','TRANSFER','TICKETING')),
    has_baggage_belt INTEGER NOT NULL DEFAULT 1 CHECK (has_baggage_belt IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_check_in_desk_nk
    ON mst_check_in_desk (terminal, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_check_in_desk_current
    ON mst_check_in_desk (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_check_in_desk_id
    ON mst_check_in_desk (mdm_id, version_no);

-- Pier (AERODROME_INFRA) -- conforms to ACRIS
-- A structure extending from a terminal that provides boarding gates and their associated hold rooms. Also called a concourse. The pier is the level at which segregation between border-control regimes is normally enforced.
CREATE TABLE IF NOT EXISTS mst_pier (
    terminal        TEXT    NOT NULL,
    code            TEXT    NOT NULL,
    name            TEXT,
    traffic_capability TEXT    NOT NULL CHECK (traffic_capability IN ('DOMESTIC','INTERNATIONAL','SWING','ALL')),
    level_count     INTEGER,
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_pier_nk
    ON mst_pier (terminal, code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_pier_current
    ON mst_pier (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_pier_id
    ON mst_pier (mdm_id, version_no);

-- Runway Direction (AERODROME_INFRA) -- conforms to AIXM-5.1
-- One of the two usable directions of a runway, carrying its own threshold, bearing, approach aids and declared distances. Flight planning and performance calculations reference this entity, not the physical runway.
CREATE TABLE IF NOT EXISTS mst_runway_direction (
    runway          TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    true_bearing_deg REAL    NOT NULL,
    threshold_latitude REAL,
    threshold_longitude REAL,
    displaced_threshold_m REAL,
    tora_m          REAL    NOT NULL,
    toda_m          REAL    NOT NULL,
    asda_m          REAL    NOT NULL,
    lda_m           REAL    NOT NULL,
    approach_category TEXT    NOT NULL CHECK (approach_category IN ('NONE','NPA','CAT_I','CAT_II','CAT_IIIA','CAT_IIIB','CAT_IIIC')),
    has_approach_lighting INTEGER NOT NULL DEFAULT 0 CHECK (has_approach_lighting IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_runway_direction_nk
    ON mst_runway_direction (runway, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_runway_direction_current
    ON mst_runway_direction (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_runway_direction_id
    ON mst_runway_direction (mdm_id, version_no);

-- Security Checkpoint (AERODROME_INFRA) -- conforms to ACRIS
-- A controlled location at which persons and cabin baggage are screened before entering a security restricted area. Its declared throughput is the principal determinant of terminal queue times at peak.
CREATE TABLE IF NOT EXISTS mst_security_checkpoint (
    terminal        TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    checkpoint_type TEXT    NOT NULL CHECK (checkpoint_type IN ('PASSENGER_STANDARD','PASSENGER_PRIORITY','TRANSFER','STAFF','CREW')),
    lane_count      INTEGER NOT NULL,
    throughput_pax_per_hour INTEGER,
    has_ct_scanner  INTEGER NOT NULL DEFAULT 0 CHECK (has_ct_scanner IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_security_checkpoint_nk
    ON mst_security_checkpoint (terminal, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_security_checkpoint_current
    ON mst_security_checkpoint (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_security_checkpoint_id
    ON mst_security_checkpoint (mdm_id, version_no);

-- Airline Operation (BUSINESS_PARTNER) -- conforms to ACRIS
-- An airline's operating presence at this aerodrome, holding the defaults that drive automatic resource allocation: home terminal, preferred pier, contracted ground handler and check-in area. Separating this from the Airline reference record keeps a global code list clean of local arrangements.
CREATE TABLE IF NOT EXISTS mst_airline_operation (
    aerodrome       TEXT    NOT NULL,
    airline         TEXT    NOT NULL,
    organization    TEXT,
    home_terminal   TEXT    NOT NULL,
    preferred_pier  TEXT,
    default_ground_handler TEXT,
    check_in_desk_group TEXT,
    alliance        TEXT    CHECK (alliance IS NULL OR alliance IN ('NONE','STAR_ALLIANCE','ONEWORLD','SKYTEAM')),
    minimum_connect_time_domestic_minutes INTEGER,
    minimum_connect_time_international_minutes INTEGER,
    first_operation_date TEXT,
    is_based_carrier INTEGER NOT NULL DEFAULT 0 CHECK (is_based_carrier IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_airline_operation_nk
    ON mst_airline_operation (aerodrome, airline, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_airline_operation_current
    ON mst_airline_operation (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_airline_operation_id
    ON mst_airline_operation (mdm_id, version_no);

-- Boarding Gate (AERODROME_INFRA) -- conforms to ACRIS
-- The controlled point, with its associated hold room, at which passengers are boarded onto a departing flight. Distinct from the aircraft stand: several gates may serve one stand and one gate may serve several stands.
CREATE TABLE IF NOT EXISTS mst_boarding_gate (
    pier            TEXT    NOT NULL,
    designator      TEXT    NOT NULL,
    hold_room_capacity_pax INTEGER,
    traffic_capability TEXT    NOT NULL CHECK (traffic_capability IN ('DOMESTIC','INTERNATIONAL','SWING','ALL')),
    is_bussing_gate INTEGER NOT NULL DEFAULT 0 CHECK (is_bussing_gate IN (0,1)),
    has_secondary_security_screening INTEGER NOT NULL DEFAULT 0 CHECK (has_secondary_security_screening IN (0,1)),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_boarding_gate_nk
    ON mst_boarding_gate (pier, designator, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_boarding_gate_current
    ON mst_boarding_gate (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_boarding_gate_id
    ON mst_boarding_gate (mdm_id, version_no);

-- Lounge (AERODROME_INFRA) -- conforms to ACRIS
-- A seated hospitality area airside, operated by an airline, an alliance or an independent operator, to which access is controlled.
CREATE TABLE IF NOT EXISTS mst_lounge (
    pier            TEXT    NOT NULL,
    code            TEXT    NOT NULL,
    name            TEXT    NOT NULL,
    operator_organization TEXT,
    seating_capacity INTEGER,
    traffic_capability TEXT    NOT NULL CHECK (traffic_capability IN ('DOMESTIC','INTERNATIONAL','SWING','ALL')),
    is_operational  INTEGER NOT NULL DEFAULT 1 CHECK (is_operational IN (0,1)),
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_lounge_nk
    ON mst_lounge (pier, code, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_lounge_current
    ON mst_lounge (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_lounge_id
    ON mst_lounge (mdm_id, version_no);

-- Stand to Aircraft Type Compatibility (AERODROME_INFRA) -- conforms to ICAO-ANNEX-14
-- An explicit ruling that a given aircraft type may or may not use a given stand, together with any condition attached. The dimensional attributes on stand and aircraft type give a first-pass answer; this entity records the airport's authoritative determination, including the exceptions that dimensions alone cannot express.
CREATE TABLE IF NOT EXISTS mst_stand_aircraft_compatibility (
    aircraft_stand  TEXT    NOT NULL,
    aircraft_type   TEXT    NOT NULL,
    is_permitted    INTEGER NOT NULL DEFAULT 1 CHECK (is_permitted IN (0,1)),
    condition       TEXT    NOT NULL DEFAULT 'NONE' CHECK (condition IN ('NONE','ADJACENT_STAND_CLOSED','TOWED_ENTRY_ONLY','TOWED_EXIT_ONLY','DAYLIGHT_ONLY','MARSHALLER_REQUIRED','NO_BOARDING_BRIDGE')),
    condition_note  TEXT,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_stand_aircraft_compatibility_nk
    ON mst_stand_aircraft_compatibility (aircraft_stand, aircraft_type, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_stand_aircraft_compatibility_current
    ON mst_stand_aircraft_compatibility (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_stand_aircraft_compatibility_id
    ON mst_stand_aircraft_compatibility (mdm_id, version_no);

-- Gate to Stand Association (AERODROME_INFRA) -- conforms to ACRIS
-- The permitted pairing of a boarding gate with an aircraft stand. Resolving this many-to-many relationship explicitly, rather than assuming gate and stand share a number, is what lets the allocation engine reason about swing operations and bussing.
CREATE TABLE IF NOT EXISTS mst_gate_stand_association (
    boarding_gate   TEXT    NOT NULL,
    aircraft_stand  TEXT    NOT NULL,
    is_preferred    INTEGER NOT NULL DEFAULT 0 CHECK (is_preferred IN (0,1)),
    walking_time_minutes INTEGER,
    restriction_note TEXT,
    mdm_id          TEXT    NOT NULL,
    version_no      INTEGER NOT NULL,
    valid_from      TEXT    NOT NULL,
    valid_to        TEXT    NOT NULL DEFAULT '9999-12-31',
    recorded_from   TEXT    NOT NULL,
    recorded_to     TEXT    NOT NULL DEFAULT '9999-12-31T23:59:59Z',
    is_current      INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
    lifecycle_state TEXT    NOT NULL CHECK (lifecycle_state IN ('DRAFT','PENDING_APPROVAL','ACTIVE','DEPRECATED','RETIRED')),
    source_system   TEXT    NOT NULL,
    steward         TEXT    NOT NULL,
    change_request  TEXT,
    created_by      TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    PRIMARY KEY (mdm_id, version_no, recorded_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_gate_stand_association_nk
    ON mst_gate_stand_association (boarding_gate, aircraft_stand, valid_from)
    WHERE is_current = 1;
CREATE INDEX IF NOT EXISTS ix_gate_stand_association_current
    ON mst_gate_stand_association (is_current, valid_from, valid_to);
CREATE INDEX IF NOT EXISTS ix_gate_stand_association_id
    ON mst_gate_stand_association (mdm_id, version_no);

-- ---------------------------------------------------------------------------
-- Current-state views
-- ---------------------------------------------------------------------------

CREATE VIEW IF NOT EXISTS v_aerodrome_reference_code AS
SELECT mdm_id, version_no, code, code_number, code_letter, wingspan_min_m, wingspan_max_m, reference_field_length_min_m, example_aircraft,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_aerodrome_reference_code
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_baggage_status_code AS
SELECT mdm_id, version_no, code, name, is_terminal_status,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_baggage_status_code
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_currency AS
SELECT mdm_id, version_no, iso_code, numeric_code, name, minor_unit,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_currency
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_delay_code AS
SELECT mdm_id, version_no, code, name, category, responsible_party,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_delay_code
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_handling_service AS
SELECT mdm_id, version_no, section_code, name, description, is_airside, is_safety_critical,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_handling_service
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_language AS
SELECT mdm_id, version_no, iso_code, name, native_name,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_language
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_movement_type AS
SELECT mdm_id, version_no, code, name, description,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_movement_type
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_operating_hours AS
SELECT mdm_id, version_no, resource_entity, resource_mdm_id, day_of_week, sequence_no, open_time, close_time, is_24_hour,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_operating_hours
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_season AS
SELECT mdm_id, version_no, code, name, start_date, end_date,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_season
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_service_type AS
SELECT mdm_id, version_no, code, name, is_scheduled, carries_passengers, carries_cargo,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_service_type
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_slot_coordination_level AS
SELECT mdm_id, version_no, code, name, description,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_slot_coordination_level
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_surface_composition AS
SELECT mdm_id, version_no, code, name, is_paved,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_surface_composition
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_time_zone AS
SELECT mdm_id, version_no, tz_name, utc_offset_standard_minutes, observes_dst,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_time_zone
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_traffic_type AS
SELECT mdm_id, version_no, code, name, requires_border_control, requires_customs,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_traffic_type
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_unit_of_measure AS
SELECT mdm_id, version_no, common_code, symbol, name, quantity_kind, si_factor,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_unit_of_measure
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_wake_turbulence_category AS
SELECT mdm_id, version_no, code, name, description,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_wake_turbulence_category
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_aircraft_type AS
SELECT mdm_id, version_no, icao_type_designator, iata_type_code, manufacturer, model_name, wake_turbulence_category, aerodrome_reference_code, wingspan_m, length_m, outer_main_gear_span_m, mtow_kg, typical_seats, engine_type,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_aircraft_type
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_country AS
SELECT mdm_id, version_no, iso_alpha_2, iso_alpha_3, iso_numeric, short_name, official_name, default_currency, is_visa_exempt,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_country
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_airline AS
SELECT mdm_id, version_no, icao_designator, iata_designator, name, call_sign, country, accounting_prefix,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_airline
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_airport AS
SELECT mdm_id, version_no, icao_code, iata_code, name, city_name, iata_city_code, country, time_zone, latitude, longitude,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_airport
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_organization AS
SELECT mdm_id, version_no, organization_code, legal_name, trading_name, organization_roles, airline, country_of_registration, legal_entity_identifier, tax_identifier, billing_currency, primary_contact_email, primary_contact_phone, is_active,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_organization
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_aerodrome AS
SELECT mdm_id, version_no, icao_code, iata_code, name, country, time_zone, arp_latitude, arp_longitude, elevation_m, magnetic_variation_deg, reference_temperature_c, aerodrome_reference_code, slot_coordination_level, operator_organization, certificate_reference, certificate_expiry_date, aip_effective_date,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_aerodrome
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_source_system AS
SELECT mdm_id, version_no, system_code, name, role, trust_rank, owner_organization, is_active,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM ref_source_system
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_apron AS
SELECT mdm_id, version_no, aerodrome, designator, name, surface_composition, usage, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_apron
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_car_park AS
SELECT mdm_id, version_no, aerodrome, code, name, park_type, space_count, accessible_space_count, ev_charging_space_count, walking_time_to_terminal_minutes, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_car_park
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_de_icing_pad AS
SELECT mdm_id, version_no, aerodrome, designator, position_count, max_aerodrome_reference_code, has_glycol_recovery, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_de_icing_pad
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_handling_licence AS
SELECT mdm_id, version_no, aerodrome, organization, handling_service, licence_reference, licence_start_date, licence_end_date, is_self_handling,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_handling_licence
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_runway AS
SELECT mdm_id, version_no, aerodrome, designator, length_m, width_m, surface_composition, pcn, aerodrome_reference_code, has_rapid_exit_taxiway, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_runway
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_taxiway AS
SELECT mdm_id, version_no, aerodrome, designator, width_m, surface_composition, max_code_letter, is_rapid_exit, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_taxiway
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_terminal AS
SELECT mdm_id, version_no, aerodrome, code, name, traffic_capability, design_capacity_pax_year, design_capacity_pax_peak_hour, gross_floor_area_m2, opening_date, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_terminal
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_aircraft_stand AS
SELECT mdm_id, version_no, apron, designator, stand_type, max_aerodrome_reference_code, max_wingspan_m, max_length_m, is_mars, mars_sibling_designators, boarding_bridge_count, has_fixed_electrical_ground_power, has_preconditioned_air, has_fuel_hydrant, requires_pushback, docking_guidance_system, traffic_capability, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_aircraft_stand
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_baggage_make_up_unit AS
SELECT mdm_id, version_no, terminal, designator, unit_type, container_positions, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_baggage_make_up_unit
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_baggage_reclaim_unit AS
SELECT mdm_id, version_no, terminal, designator, unit_type, presentation_length_m, traffic_capability, handles_oversize, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_baggage_reclaim_unit
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_border_control_post AS
SELECT mdm_id, version_no, terminal, designator, direction, manned_booth_count, egate_count, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_border_control_post
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_check_in_desk AS
SELECT mdm_id, version_no, terminal, designator, desk_group, desk_type, has_baggage_belt, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_check_in_desk
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_pier AS
SELECT mdm_id, version_no, terminal, code, name, traffic_capability, level_count, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_pier
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_runway_direction AS
SELECT mdm_id, version_no, runway, designator, true_bearing_deg, threshold_latitude, threshold_longitude, displaced_threshold_m, tora_m, toda_m, asda_m, lda_m, approach_category, has_approach_lighting, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_runway_direction
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_security_checkpoint AS
SELECT mdm_id, version_no, terminal, designator, checkpoint_type, lane_count, throughput_pax_per_hour, has_ct_scanner, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_security_checkpoint
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_airline_operation AS
SELECT mdm_id, version_no, aerodrome, airline, organization, home_terminal, preferred_pier, default_ground_handler, check_in_desk_group, alliance, minimum_connect_time_domestic_minutes, minimum_connect_time_international_minutes, first_operation_date, is_based_carrier,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_airline_operation
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_boarding_gate AS
SELECT mdm_id, version_no, pier, designator, hold_room_capacity_pax, traffic_capability, is_bussing_gate, has_secondary_security_screening, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_boarding_gate
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_lounge AS
SELECT mdm_id, version_no, pier, code, name, operator_organization, seating_capacity, traffic_capability, is_operational,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_lounge
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_stand_aircraft_compatibility AS
SELECT mdm_id, version_no, aircraft_stand, aircraft_type, is_permitted, condition, condition_note,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_stand_aircraft_compatibility
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');

CREATE VIEW IF NOT EXISTS v_gate_stand_association AS
SELECT mdm_id, version_no, boarding_gate, aircraft_stand, is_preferred, walking_time_minutes, restriction_note,
       valid_from, valid_to, lifecycle_state, source_system, steward
  FROM mst_gate_stand_association
 WHERE is_current = 1
   AND lifecycle_state IN ('ACTIVE','DEPRECATED')
   AND valid_from <= date('now') AND valid_to > date('now');
