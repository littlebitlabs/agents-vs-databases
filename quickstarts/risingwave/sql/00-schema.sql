DROP MATERIALIZED VIEW IF EXISTS mv_hours_by_department;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS leave_request;
DROP TABLE IF EXISTS hike;
DROP TABLE IF EXISTS salary;
DROP TABLE IF EXISTS audit_note;
DROP TABLE IF EXISTS employee;
DROP TABLE IF EXISTS department;
DROP TABLE IF EXISTS holiday;

CREATE TABLE department (
    id          INT PRIMARY KEY,
    name        VARCHAR NOT NULL,
    cost_centre VARCHAR NOT NULL,
    head_email  VARCHAR,
    created_at  TIMESTAMP NOT NULL
);

CREATE TABLE employee (
    id            INT PRIMARY KEY,
    full_name     VARCHAR NOT NULL,
    email         VARCHAR NOT NULL,
    department_id INT NOT NULL,
    manager_id    INT,
    title         VARCHAR NOT NULL,
    hired_on      DATE NOT NULL,
    left_on       DATE,
    phone         VARCHAR,
    is_active     BOOLEAN NOT NULL
);

CREATE TABLE salary (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    amount       NUMERIC NOT NULL,
    currency     VARCHAR NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE hike (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    pct          NUMERIC NOT NULL,
    reason       VARCHAR NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE holiday (
    id       INT PRIMARY KEY,
    name     VARCHAR NOT NULL,
    region   VARCHAR NOT NULL,
    observed DATE NOT NULL
);

CREATE TABLE leave_request (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    kind        VARCHAR NOT NULL,
    status      VARCHAR NOT NULL,
    start_on    DATE NOT NULL,
    end_on      DATE NOT NULL,
    days        INT NOT NULL,
    note        VARCHAR
);

CREATE TABLE attendance (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    on_date     DATE NOT NULL,
    hours       NUMERIC NOT NULL,
    source      VARCHAR NOT NULL
);

CREATE TABLE audit_note (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    author      VARCHAR NOT NULL,
    body        VARCHAR NOT NULL,
    written_at  TIMESTAMP NOT NULL
);
