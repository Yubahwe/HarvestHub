USE harvesthub;
GO

-- Drop tables if they exist (for clean reinstall)
IF OBJECT_ID('crops', 'U') IS NOT NULL DROP TABLE crops;
IF OBJECT_ID('users', 'U') IS NOT NULL DROP TABLE users;
GO

-- Users table
CREATE TABLE users (
    user_id INT PRIMARY KEY IDENTITY(1,1),
    name NVARCHAR(100) NOT NULL,
    phone NVARCHAR(20) UNIQUE NOT NULL,
    password_hash NVARCHAR(255) NOT NULL,
    user_type NVARCHAR(20) NOT NULL CHECK (user_type IN ('farmer', 'buyer', 'agent', 'admin')),
    location NVARCHAR(100),
    language NVARCHAR(20) DEFAULT 'Kinyarwanda',
    created_at DATETIME DEFAULT GETDATE()
);
GO

-- Crops table
CREATE TABLE crops (
    crop_id INT PRIMARY KEY IDENTITY(1,1),
    farmer_id INT NOT NULL,
    crop_name NVARCHAR(100) NOT NULL,
    quantity DECIMAL(10, 2) NOT NULL,
    unit NVARCHAR(20) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    location NVARCHAR(100) NOT NULL,
    status NVARCHAR(20) DEFAULT 'available' CHECK (status IN ('available', 'sold', 'expired')),
    date_posted DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (farmer_id) REFERENCES users(user_id)
);
GO