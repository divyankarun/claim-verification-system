-- Schema for Local Insurance Claim Verification Bot

CREATE TYPE insurance_type_enum AS ENUM ('third_party', 'own_damage', 'comprehensive');
CREATE TYPE verify_status_enum AS ENUM ('approve', 'reject', 'escalate', 'pending');

CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone_number VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE vehicles (
    id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(id) ON DELETE CASCADE,
    registration_no VARCHAR(50) UNIQUE NOT NULL,
    make VARCHAR(100),
    model VARCHAR(100),
    year INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE policies (
    id SERIAL PRIMARY KEY,
    vehicle_id INT REFERENCES vehicles(id) ON DELETE CASCADE,
    policy_number VARCHAR(100) UNIQUE NOT NULL,
    insurance_type insurance_type_enum NOT NULL,
    start_date DATE NOT NULL,
    expiry_date DATE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE claims (
    id SERIAL PRIMARY KEY,
    policy_id INT REFERENCES policies(id) ON DELETE CASCADE,
    damage_description TEXT NOT NULL,
    vehicle_photo_path TEXT NOT NULL,
    
    -- LangGraph Verified Outputs
    detected_plate_text VARCHAR(50),
    plate_verified BOOLEAN DEFAULT FALSE,
    plate_match_score FLOAT DEFAULT 0.0,
    
    extracted_damage TEXT,
    forgery_score FLOAT DEFAULT 0.0,
    fraud_score FLOAT DEFAULT 0.0,
    
    status verify_status_enum DEFAULT 'pending',
    reasoning TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
