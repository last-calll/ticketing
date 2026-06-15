-- Mock Database Dump for Logistics Ticketing System
-- Target: PostgreSQL 16+

CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Schema Initialization
CREATE SCHEMA IF NOT EXISTS ticketing;
CREATE SCHEMA IF NOT EXISTS vault;
CREATE SCHEMA IF NOT EXISTS ai;

-- 2. Custom Types & Enums
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'staff_role_enum' AND typnamespace = 'ticketing'::regnamespace) THEN
        CREATE TYPE ticketing.staff_role_enum AS ENUM ('OPERATOR', 'MANAGER');
    END IF;
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- 3. Lookup Tables (Ticketing Schema)
CREATE TABLE IF NOT EXISTS ticketing.ticket_statuses (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255) NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ticketing.priority_levels (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    label VARCHAR(50) NOT NULL,
    sort_order INTEGER NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS ticketing.languages (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code CHAR(3) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ticketing.ticket_categories (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255) NULL
);

CREATE TABLE IF NOT EXISTS ticketing.resolution_types (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255) NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ticketing.history_event_types (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255) NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Lookup Tables (AI Schema)
CREATE TABLE IF NOT EXISTS ai.document_categories (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Core Actors & Assets
CREATE TABLE IF NOT EXISTS ticketing.vehicles (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    license_plate VARCHAR(20) NOT NULL UNIQUE,
    make_model VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ticketing.staff (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role ticketing.staff_role_enum NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ticketing.drivers (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    telegram_chat_id VARCHAR(50) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. PII Vaults (Isolated Schema)
CREATE TABLE IF NOT EXISTS vault.staff_pii (
    staff_id INTEGER PRIMARY KEY REFERENCES ticketing.staff(id),
    username VARCHAR(50) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS vault.drivers_pii (
    driver_id INTEGER PRIMARY KEY REFERENCES ticketing.drivers(id),
    full_name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Transactional Entities
CREATE TABLE IF NOT EXISTS ticketing.tickets (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES ticketing.vehicles(id),
    driver_id INTEGER NOT NULL REFERENCES ticketing.drivers(id),
    operator_id INTEGER NULL REFERENCES ticketing.staff(id),
    ticket_category_id INTEGER NOT NULL REFERENCES ticketing.ticket_categories(id),
    priority_level_id INTEGER NOT NULL REFERENCES ticketing.priority_levels(id),
    status_id INTEGER NOT NULL REFERENCES ticketing.ticket_statuses(id),
    resolution_type_id INTEGER NULL REFERENCES ticketing.resolution_types(id),
    original_message_lang_id INTEGER NOT NULL REFERENCES ticketing.languages(id),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    original_message TEXT NOT NULL,
    ai_suggestion TEXT NULL,
    resolution_notes TEXT NULL,
    source VARCHAR(50) NOT NULL DEFAULT 'WEB',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ NULL,
    deleted_at TIMESTAMPTZ NULL
);

CREATE TABLE IF NOT EXISTS ticketing.ticket_history (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id INTEGER NOT NULL REFERENCES ticketing.tickets(id),
    staff_id INTEGER NULL REFERENCES ticketing.staff(id),
    event_type_id INTEGER NOT NULL REFERENCES ticketing.history_event_types(id),
    event_payload JSONB NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ NULL
);

CREATE TABLE IF NOT EXISTS ticketing.comments (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id INTEGER NOT NULL REFERENCES ticketing.tickets(id),
    staff_id INTEGER NOT NULL REFERENCES ticketing.staff(id),
    body TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ NULL
);

CREATE TABLE IF NOT EXISTS ticketing.attachments (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id INTEGER NOT NULL REFERENCES ticketing.tickets(id),
    uploaded_by_staff_id INTEGER NULL REFERENCES ticketing.staff(id),
    uploaded_by_driver_id INTEGER NULL REFERENCES ticketing.drivers(id),
    s3_object_key VARCHAR(255) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ NULL
);

CREATE TABLE IF NOT EXISTS ai.rag_documents (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    s3_object_key VARCHAR(255) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    uploaded_by_staff_id INTEGER NULL REFERENCES ticketing.staff(id),
    document_category_id INTEGER NULL REFERENCES ai.document_categories(id),
    document_embedding vector,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Initial Mock Data
INSERT INTO ticketing.ticket_statuses (id, name, description) OVERRIDING SYSTEM VALUE VALUES
(1, 'Created', 'Newly created ticket'),
(2, 'Pending Info', 'Awaiting more information from driver'),
(3, 'In progress', 'Triage in progress'),
(4, 'Blocked', 'Issue blocked by external dependencies'),
(5, 'In Review', 'Supervisor reviewing the issue'),
(6, 'Resolved', 'Issue finalized and archived')
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description, updated_at = NOW();

INSERT INTO ticketing.priority_levels (id, code, label, sort_order) OVERRIDING SYSTEM VALUE VALUES
(1, 'LOW', 'Low', 10),
(2, 'MEDIUM', 'Medium', 20),
(3, 'HIGH', 'High', 30),
(4, 'URGENT', 'Urgent', 40)
ON CONFLICT (id) DO UPDATE SET code = EXCLUDED.code, label = EXCLUDED.label, sort_order = EXCLUDED.sort_order;

INSERT INTO ticketing.languages (id, code, name) OVERRIDING SYSTEM VALUE VALUES
(1, 'eng', 'English'),
(2, 'rus', 'Russian'),
(3, 'deu', 'German'),
(4, 'lit', 'Lithuanian')
ON CONFLICT (id) DO UPDATE SET code = EXCLUDED.code, name = EXCLUDED.name, updated_at = NOW();

INSERT INTO ticketing.ticket_categories (id, name, description) OVERRIDING SYSTEM VALUE VALUES
(1, 'Technical', 'Mechanical issues with the vehicle'),
(2, 'Customs', 'Paperwork and border crossing issues'),
(3, 'Route Change', 'Pathing or navigation problems'),
(4, 'Other', 'Miscellaneous issues')
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description;

INSERT INTO ticketing.resolution_types (id, name, description) OVERRIDING SYSTEM VALUE VALUES
(1, 'Fixed', 'The problem was repaired'),
(2, 'Replaced', 'Faulty part was replaced'),
(3, 'False Alarm', 'No issue found'),
(4, 'Workaround Provided', 'A temporary solution was provided'),
(5, 'Driver Error', 'Issue resolved by explaining correct procedure to driver'),
(6, 'Cancelled', 'The ticket was cancelled')
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description, updated_at = NOW();

INSERT INTO ticketing.history_event_types (id, name, description) OVERRIDING SYSTEM VALUE VALUES
(1, 'TICKET_CREATED', 'Initial ticket creation'),
(2, 'STATUS_CHANGED', 'Workflow state transition'),
(3, 'COMMENT_ADDED', 'Staff added a worklog entry'),
(4, 'ASSIGNED', 'Staff member assigned to ticket'),
(5, 'COMMENT_DELETED', 'Staff deleted a worklog entry'),
(6, 'TICKET_MODIFIED', 'General ticket details modified')
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description, updated_at = NOW();

INSERT INTO ai.document_categories (id, name, description) OVERRIDING SYSTEM VALUE VALUES
(1, 'Manual', 'Technical repair manuals'),
(2, 'Regulation', 'Legal and customs regulations')
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description, updated_at = NOW();

INSERT INTO ticketing.vehicles (id, license_plate, make_model) OVERRIDING SYSTEM VALUE VALUES
(1, 'ABC 123', 'MAN TGX'),
(2, 'DEF 456', 'Mercedes Actros'),
(3, 'GHI 789', 'Scania R500')
ON CONFLICT (id) DO UPDATE SET license_plate = EXCLUDED.license_plate, make_model = EXCLUDED.make_model, updated_at = NOW();

INSERT INTO ticketing.staff (id, role) OVERRIDING SYSTEM VALUE VALUES
(1, 'MANAGER'),
(2, 'OPERATOR'),
(3, 'OPERATOR')
ON CONFLICT (id) DO UPDATE SET role = EXCLUDED.role, updated_at = NOW();

INSERT INTO vault.staff_pii (staff_id, username, hashed_password, full_name) VALUES
(1, 'emily_mgr', 'pbkdf2:sha256:260000$mock_hash_1', 'Emily Richardson'),
(2, 'james_op', 'pbkdf2:sha256:260000$mock_hash_2', 'James Thompson'),
(3, 'david_op', 'pbkdf2:sha256:260000$mock_hash_3', 'David Cooper')
ON CONFLICT (staff_id) DO UPDATE SET username = EXCLUDED.username, hashed_password = EXCLUDED.hashed_password, full_name = EXCLUDED.full_name, updated_at = NOW();

INSERT INTO ticketing.drivers (id, telegram_chat_id) OVERRIDING SYSTEM VALUE VALUES
(1, '1234567890'),
(2, '0987654321'),
(3, '1122334455')
ON CONFLICT (id) DO UPDATE SET telegram_chat_id = EXCLUDED.telegram_chat_id, updated_at = NOW();

INSERT INTO vault.drivers_pii (driver_id, full_name, phone_number) VALUES
(1, 'John Doe', '+441234567'),
(2, 'Jonas Jonaitis', '+37012345678'),
(3, 'Ivan Ivanenko', '+380123456789')
ON CONFLICT (driver_id) DO UPDATE SET full_name = EXCLUDED.full_name, phone_number = EXCLUDED.phone_number, updated_at = NOW();

INSERT INTO ticketing.tickets (id, vehicle_id, driver_id, operator_id, ticket_category_id, priority_level_id, status_id, original_message_lang_id, title, description, original_message) OVERRIDING SYSTEM VALUE VALUES
(1, 1, 1, 2, 1, 4, 3, 1, 'Engine overheating', 'Engine overheating on highway M1', 'Engine overheating on highway M1'),
(2, 2, 2, NULL, 2, 2, 1, 4, 'Problem with documents', 'Problem with documents at the border', 'Problema su dokumentais pasienyje')
ON CONFLICT (id) DO UPDATE SET title = EXCLUDED.title, description = EXCLUDED.description, original_message = EXCLUDED.original_message;

INSERT INTO ticketing.ticket_history (id, ticket_id, staff_id, event_type_id, event_payload) OVERRIDING SYSTEM VALUE VALUES
(1, 1, NULL, 1, '{"vehicle_id": 1, "driver_id": 1, "ticket_category_id": 1, "priority_level_id": 4, "status_id": 1, "ai_suggestion": null, "source": "TELEGRAM"}'),
(2, 1, 2, 2, '{"old_status_id": 1, "new_status_id": 3}'),
(3, 2, NULL, 1, '{"vehicle_id": 2, "driver_id": 2, "ticket_category_id": 2, "priority_level_id": 2, "status_id": 1, "ai_suggestion": null, "source": "TELEGRAM"}'),
(4, 1, 2, 4, '{"field": "operator_id", "old_staff_id": null, "new_staff_id": 2}')
ON CONFLICT (id) DO UPDATE SET event_payload = EXCLUDED.event_payload, staff_id = EXCLUDED.staff_id, event_type_id = EXCLUDED.event_type_id;

INSERT INTO ticketing.comments (id, ticket_id, staff_id, body) OVERRIDING SYSTEM VALUE VALUES
(1, 1, 2, 'Contacted the nearest service station. Waiting for a tow truck.'),
(2, 1, 3, 'Tow truck is on the way. ETA 30 mins.')
ON CONFLICT (id) DO UPDATE SET body = EXCLUDED.body;

-- Reset Identity Sequences
SELECT setval(pg_get_serial_sequence('ticketing.ticket_statuses', 'id'), coalesce(max(id), 1)) FROM ticketing.ticket_statuses;
SELECT setval(pg_get_serial_sequence('ticketing.priority_levels', 'id'), coalesce(max(id), 1)) FROM ticketing.priority_levels;
SELECT setval(pg_get_serial_sequence('ticketing.languages', 'id'), coalesce(max(id), 1)) FROM ticketing.languages;
SELECT setval(pg_get_serial_sequence('ticketing.ticket_categories', 'id'), coalesce(max(id), 1)) FROM ticketing.ticket_categories;
SELECT setval(pg_get_serial_sequence('ticketing.resolution_types', 'id'), coalesce(max(id), 1)) FROM ticketing.resolution_types;
SELECT setval(pg_get_serial_sequence('ticketing.history_event_types', 'id'), coalesce(max(id), 1)) FROM ticketing.history_event_types;
SELECT setval(pg_get_serial_sequence('ai.document_categories', 'id'), coalesce(max(id), 1)) FROM ai.document_categories;
SELECT setval(pg_get_serial_sequence('ticketing.vehicles', 'id'), coalesce(max(id), 1)) FROM ticketing.vehicles;
SELECT setval(pg_get_serial_sequence('ticketing.staff', 'id'), coalesce(max(id), 1)) FROM ticketing.staff;
SELECT setval(pg_get_serial_sequence('ticketing.drivers', 'id'), coalesce(max(id), 1)) FROM ticketing.drivers;
SELECT setval(pg_get_serial_sequence('ticketing.tickets', 'id'), coalesce(max(id), 1)) FROM ticketing.tickets;
SELECT setval(pg_get_serial_sequence('ticketing.ticket_history', 'id'), coalesce(max(id), 1)) FROM ticketing.ticket_history;
SELECT setval(pg_get_serial_sequence('ticketing.comments', 'id'), coalesce(max(id), 1)) FROM ticketing.comments;
SELECT setval(pg_get_serial_sequence('ticketing.attachments', 'id'), coalesce(max(id), 1)) FROM ticketing.attachments;
SELECT setval(pg_get_serial_sequence('ai.rag_documents', 'id'), coalesce(max(id), 1)) FROM ai.rag_documents;
