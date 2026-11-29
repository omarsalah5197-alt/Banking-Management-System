
CREATE DATABASE IF NOT EXISTS banking_system
CHARACTER SET utf8mb4
COLLATE utf8mb4_0900_ai_ci;

USE banking_system;

-- =========================
-- 1. USERS TABLE
-- =========================

CREATE TABLE IF NOT EXISTS users (
    user_id INT NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('CUSTOMER', 'ADMIN') DEFAULT 'CUSTOMER',
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (user_id),
    UNIQUE KEY email (email)
) ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_ai_ci;


-- =========================
-- 2. ACCOUNTS TABLE
-- =========================

CREATE TABLE IF NOT EXISTS accounts (
    account_id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    account_number VARCHAR(20) NOT NULL,
    balance DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    status ENUM('ACTIVE', 'FROZEN') DEFAULT 'ACTIVE',
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    currency VARCHAR(3) NOT NULL DEFAULT 'EGP',

    PRIMARY KEY (account_id),
    UNIQUE KEY account_number (account_number),
    KEY fk_account_user (user_id),

    CONSTRAINT fk_account_user
        FOREIGN KEY (user_id)
        REFERENCES users (user_id),

    CONSTRAINT chk_balance
        CHECK (balance >= 0)
) ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_ai_ci;


-- =========================
-- 3. TRANSACTIONS TABLE
-- =========================

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    from_account_id INT DEFAULT NULL,
    to_account_id INT DEFAULT NULL,
    amount DECIMAL(15,2) NOT NULL,
    transaction_type ENUM('DEPOSIT', 'WITHDRAW', 'TRANSFER') NOT NULL,
    status ENUM('SUCCESS', 'FAILED') NOT NULL,
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (transaction_id),
    KEY user_id (user_id),
    KEY from_account_id (from_account_id),
    KEY to_account_id (to_account_id),

    CONSTRAINT transactions_ibfk_1
        FOREIGN KEY (user_id)
        REFERENCES users (user_id),

    CONSTRAINT transactions_ibfk_2
        FOREIGN KEY (from_account_id)
        REFERENCES accounts (account_id),

    CONSTRAINT transactions_ibfk_3
        FOREIGN KEY (to_account_id)
        REFERENCES accounts (account_id),

    CONSTRAINT chk_transaction_amount
        CHECK (amount > 0)
) ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_ai_ci;
