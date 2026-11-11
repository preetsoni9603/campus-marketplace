CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    auth0_id VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255),
    role VARCHAR(10) CHECK (role IN ('buyer', 'seller')),
    created_at TIMESTAMP DEFAULT NOW()
);
