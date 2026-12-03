-- Run in a colocated database (load-acme.sh creates it: CREATE DATABASE acme WITH COLOCATION = true).
SET client_min_messages = warning;

DROP TABLE IF EXISTS attendance, leave_request, hike, salary, audit_note,
    employee, department, holiday;

CREATE TABLE department (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(60) NOT NULL,
    cost_centre VARCHAR(12) NOT NULL,
    head_email  VARCHAR(120),
    created_at  TIMESTAMP NOT NULL
);

CREATE TABLE employee (
    id            SERIAL PRIMARY KEY,
    full_name     VARCHAR(120) NOT NULL,
    email         VARCHAR(160) NOT NULL,
    department_id INTEGER NOT NULL,
    manager_id    INTEGER,
    title         VARCHAR(80) NOT NULL,
    hired_on      DATE NOT NULL,
    left_on       DATE,
    phone         VARCHAR(32),
    is_active     BOOLEAN NOT NULL
);

CREATE TABLE salary (
    id           SERIAL PRIMARY KEY,
    employee_id  INTEGER NOT NULL,
    amount       NUMERIC(12,2) NOT NULL,
    currency     VARCHAR(3) NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE hike (
    id           SERIAL PRIMARY KEY,
    employee_id  INTEGER NOT NULL,
    pct          NUMERIC(12,2) NOT NULL,
    reason       VARCHAR(40) NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE holiday (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(60) NOT NULL,
    region   VARCHAR(4) NOT NULL,
    observed DATE NOT NULL
);

CREATE TABLE leave_request (
    id          SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    kind        VARCHAR(16) NOT NULL,
    status      VARCHAR(10) NOT NULL,
    start_on    DATE NOT NULL,
    end_on      DATE NOT NULL,
    days        INTEGER NOT NULL,
    note        VARCHAR(200)
);

-- The volume table opts out of colocation and is hash-sharded on id.
CREATE TABLE attendance (
    id          SERIAL,
    employee_id INTEGER NOT NULL,
    on_date     DATE NOT NULL,
    hours       NUMERIC(12,2) NOT NULL,
    source      VARCHAR(12) NOT NULL,
    PRIMARY KEY (id HASH)
) WITH (COLOCATION = false) SPLIT INTO 3 TABLETS;

CREATE TABLE audit_note (
    id          SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    author      VARCHAR(120) NOT NULL,
    body        TEXT NOT NULL,
    written_at  TIMESTAMP NOT NULL
);

CREATE INDEX idx_employee_department ON employee (department_id);
CREATE INDEX idx_employee_manager    ON employee (manager_id);
CREATE INDEX idx_salary_employee     ON salary (employee_id, effective_on);
CREATE INDEX idx_hike_employee       ON hike (employee_id, effective_on);
CREATE INDEX idx_leave_employee      ON leave_request (employee_id, start_on);
CREATE INDEX idx_leave_status        ON leave_request (status);
CREATE INDEX idx_holiday_observed    ON holiday (region, observed);
-- Range index on its own single tablet: one employee's days sit next to each other.
CREATE INDEX idx_attendance_employee ON attendance (employee_id ASC, on_date ASC);
