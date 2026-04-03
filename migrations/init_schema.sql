CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    country VARCHAR(100),
    age INT,
    height DOUBLE PRECISION,
    weight DOUBLE PRECISION,
    profile_image TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS house_predictions (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    image_url TEXT,
    address TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    area_sqft DOUBLE PRECISION,
    rooms INT,
    predicted_price DOUBLE PRECISION,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS health_profiles (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    issues TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS health_chat (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    message TEXT,
    response TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS finance_profiles (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    job VARCHAR(100),
    income DOUBLE PRECISION,
    savings DOUBLE PRECISION,
    expenses DOUBLE PRECISION,
    financial_condition TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS finance_ideas (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    idea TEXT,
    prediction TEXT,
    roi DOUBLE PRECISION,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
