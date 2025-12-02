USE LENDING;

-- 1. USERS TABLE (required by borrowers, loan_status_history, underwriting_notes)

CREATE TABLE USERS (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM(
        'borrower',
        'case_manager',
        'underwriter',
        'risk_manager',
        'legal_manager',
        'valuer',
        'collections',
        'support'
    ) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. BORROWERS
CREATE TABLE borrowers (
    borrower_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,

    date_of_birth DATE,
    marital_status VARCHAR(50),
    num_dependents INT,
    ssn_last4 VARCHAR(4),
    address VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(50),
    zip VARCHAR(20),

    credit_score INT,
    annual_income DECIMAL(14,2),
    other_income DECIMAL(14,2),
    total_monthly_debt DECIMAL(14,2),
    dti_ratio DECIMAL(5,2),

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. LOANS
CREATE TABLE loans (
    loan_id INT AUTO_INCREMENT PRIMARY KEY,
    borrower_id INT NOT NULL,

    loan_type VARCHAR(100),
    loan_purpose VARCHAR(50),
    loan_amount DECIMAL(14,2) NOT NULL,
    interest_rate DECIMAL(5,4),
    rate_type VARCHAR(50),
    requested_term_months INT,
    down_payment_amount DECIMAL(14,2),
    down_payment_percent DECIMAL(5,2),
    ltv_ratio DECIMAL(5,2),
    cltv_ratio DECIMAL(5,2),

    application_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Pending','Under Review','Approved','Rejected','Closed')
           DEFAULT 'Pending',
    approval_date DATE NULL,
    closing_date DATE NULL,

    remarks TEXT,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (borrower_id) REFERENCES borrowers(borrower_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. CO-BORROWERS
CREATE TABLE co_borrowers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT NOT NULL,
    name VARCHAR(150),
    ssn_last4 VARCHAR(4),
    annual_income DECIMAL(14,2),
    credit_score INT,
    FOREIGN KEY (loan_id) REFERENCES loans(loan_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. PROPERTY INFO
CREATE TABLE property_info (
    property_id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT NOT NULL,
    address VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(50),
    zip VARCHAR(20),
    country VARCHAR(50),
    occupancy_type VARCHAR(50),
    property_value DECIMAL(14,2),
    appraisal_value DECIMAL(14,2),
    FOREIGN KEY (loan_id) REFERENCES loans(loan_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. EMPLOYMENT INFO
CREATE TABLE employment_info (
    employment_id INT AUTO_INCREMENT PRIMARY KEY,
    borrower_id INT NOT NULL,
    employer_name VARCHAR(200),
    employer_address VARCHAR(255),
    employment_type VARCHAR(100),
    employment_status VARCHAR(50),
    annual_salary DECIMAL(14,2),
    FOREIGN KEY (borrower_id) REFERENCES borrowers(borrower_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 7. LOAN STATUS HISTORY
CREATE TABLE loan_status_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT NOT NULL,
    status VARCHAR(50),
    changed_by INT,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,

    FOREIGN KEY (loan_id) REFERENCES loans(loan_id) ON DELETE CASCADE,
    FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 8. LOAN DOCUMENTS
CREATE TABLE loan_documents (
    doc_id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT NOT NULL,
    borrower_id INT NOT NULL,
    doc_type VARCHAR(100),
    file_name VARCHAR(255),
    file_path VARCHAR(500),
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (loan_id) REFERENCES loans(loan_id),
    FOREIGN KEY (borrower_id) REFERENCES borrowers(borrower_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 9. LOAN PAYMENTS
CREATE TABLE loan_payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT NOT NULL,
    amount DECIMAL(14,2),
    due_date DATE,
    paid_date DATE,
    principal DECIMAL(14,2),
    interest DECIMAL(14,2),
    status ENUM('Due','Paid','Late') DEFAULT 'Due',
    FOREIGN KEY (loan_id) REFERENCES loans(loan_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 10. UNDERWRITING NOTES
CREATE TABLE underwriting_notes (
    note_id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT NOT NULL,
    underwriter_id INT NOT NULL,
    note TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (loan_id) REFERENCES loans(loan_id),
    FOREIGN KEY (underwriter_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
