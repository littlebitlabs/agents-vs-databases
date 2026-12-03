CREATE DATABASE IF NOT EXISTS acme DEFAULT CHARACTER SET utf8mb4;
USE acme;

DROP TABLE IF EXISTS attendance, leave_request, hike, salary, audit_note,
    employee, department, holiday;

CREATE TABLE department (
    id          INT PRIMARY KEY,
    name        VARCHAR(60) NOT NULL,
    cost_centre VARCHAR(12) NOT NULL,
    head_email  VARCHAR(120),
    created_at  DATETIME NOT NULL
);

CREATE TABLE employee (
    id            INT PRIMARY KEY,
    full_name     VARCHAR(120) NOT NULL,
    email         VARCHAR(160) NOT NULL,
    department_id INT NOT NULL,
    manager_id    INT,
    title         VARCHAR(80) NOT NULL,
    hired_on      DATE NOT NULL,
    left_on       DATE,
    phone         VARCHAR(32),
    is_active     BOOLEAN NOT NULL,
    KEY idx_employee_department (department_id),
    KEY idx_employee_manager (manager_id)
);

CREATE TABLE salary (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    amount       DECIMAL(12,2) NOT NULL,
    currency     VARCHAR(3) NOT NULL,
    effective_on DATE NOT NULL,
    KEY idx_salary_employee (employee_id, effective_on)
);

CREATE TABLE hike (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    pct          DECIMAL(12,2) NOT NULL,
    reason       VARCHAR(40) NOT NULL,
    effective_on DATE NOT NULL,
    KEY idx_hike_employee (employee_id, effective_on)
);

CREATE TABLE holiday (
    id       INT PRIMARY KEY,
    name     VARCHAR(60) NOT NULL,
    region   VARCHAR(4) NOT NULL,
    observed DATE NOT NULL,
    KEY idx_holiday_observed (region, observed)
);

CREATE TABLE leave_request (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    kind        VARCHAR(16) NOT NULL,
    status      VARCHAR(10) NOT NULL,
    start_on    DATE NOT NULL,
    end_on      DATE NOT NULL,
    days        INT NOT NULL,
    note        VARCHAR(200),
    KEY idx_leave_employee (employee_id, start_on),
    KEY idx_leave_status (status)
);

CREATE TABLE attendance (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    on_date     DATE NOT NULL,
    hours       DECIMAL(12,2) NOT NULL,
    source      VARCHAR(12) NOT NULL,
    KEY idx_attendance_employee (employee_id, on_date)
);

CREATE TABLE audit_note (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    author      VARCHAR(120) NOT NULL,
    body        TEXT NOT NULL,
    written_at  DATETIME NOT NULL
);
