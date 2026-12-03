CREATE DATABASE IF NOT EXISTS acme_sr;
USE acme_sr;
DROP MATERIALIZED VIEW IF EXISTS attendance_monthly;

DROP TABLE IF EXISTS department FORCE;
CREATE TABLE department (
    id INT NOT NULL,
    name VARCHAR(240) NOT NULL,
    cost_centre VARCHAR(48) NOT NULL,
    head_email VARCHAR(480),
    created_at DATETIME NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);

DROP TABLE IF EXISTS employee FORCE;
CREATE TABLE employee (
    id INT NOT NULL,
    full_name VARCHAR(480) NOT NULL,
    email VARCHAR(640) NOT NULL,
    department_id INT NOT NULL,
    manager_id INT,
    title VARCHAR(320) NOT NULL,
    hired_on DATE NOT NULL,
    left_on DATE,
    phone VARCHAR(128),
    is_active BOOLEAN NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);

DROP TABLE IF EXISTS salary FORCE;
CREATE TABLE salary (
    id INT NOT NULL,
    employee_id INT NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    currency VARCHAR(12) NOT NULL,
    effective_on DATE NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);

DROP TABLE IF EXISTS hike FORCE;
CREATE TABLE hike (
    id INT NOT NULL,
    employee_id INT NOT NULL,
    pct DECIMAL(12,2) NOT NULL,
    reason VARCHAR(160) NOT NULL,
    effective_on DATE NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);

DROP TABLE IF EXISTS holiday FORCE;
CREATE TABLE holiday (
    id INT NOT NULL,
    name VARCHAR(240) NOT NULL,
    region VARCHAR(16) NOT NULL,
    observed DATE NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);

DROP TABLE IF EXISTS leave_request FORCE;
CREATE TABLE leave_request (
    id INT NOT NULL,
    employee_id INT NOT NULL,
    kind VARCHAR(64) NOT NULL,
    status VARCHAR(40) NOT NULL,
    start_on DATE NOT NULL,
    end_on DATE NOT NULL,
    days INT NOT NULL,
    note VARCHAR(800)
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);

DROP TABLE IF EXISTS attendance FORCE;
CREATE TABLE attendance (
    id INT NOT NULL,
    employee_id INT NOT NULL,
    on_date DATE NOT NULL,
    hours DECIMAL(12,2) NOT NULL,
    source VARCHAR(48) NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);

DROP TABLE IF EXISTS audit_note FORCE;
CREATE TABLE audit_note (
    id INT NOT NULL,
    employee_id INT NOT NULL,
    author VARCHAR(480) NOT NULL,
    body STRING NOT NULL,
    written_at DATETIME NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);
