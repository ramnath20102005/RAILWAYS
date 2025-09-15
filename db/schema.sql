-- Train master table
CREATE TABLE trains (
    id SERIAL PRIMARY KEY,
    train_no VARCHAR(20) UNIQUE NOT NULL,  -- add UNIQUE
    train_name VARCHAR(200),
    source_station VARCHAR(10),
    destination_station VARCHAR(10)
);

-- Station master table
CREATE TABLE stations (
    id SERIAL PRIMARY KEY,
    station_code VARCHAR(10) UNIQUE NOT NULL,
    station_name VARCHAR(200)
);

-- Schedule table (normalized)
CREATE TABLE schedules (
    id SERIAL PRIMARY KEY,
    train_id INT REFERENCES trains(id),
    seq INT,
    station_id INT REFERENCES stations(id),
    arrival_time TIME,
    departure_time TIME,
    distance INT
);
