# Banking Management System

A web-based Banking Management System built using Python Flask and MySQL. The system allows customers to manage their bank accounts and perform basic banking transactions through a simple web interface.

## 1. Project Overview

The Banking Management System provides two user roles:

- **Customer:** Can access personal accounts and perform banking operations.
- **Admin:** Can access the administration dashboard and monitor system information.

## 2. Main Features

### Customer Features
- User registration and login.
- Secure password hashing.
- View bank accounts and balances.
- Deposit money.
- Withdraw money.
- Transfer money between accounts.
- View transaction history.
- Logout securely.

### Admin Features
- Access the admin dashboard.
- View total users.
- View total accounts.
- View total balance.
- View total transactions.
- Search and review users.
- Review recent transactions.

## 3. Technologies Used

- Python
- Flask
- MySQL
- MySQL Connector
- HTML5
- CSS3
- Flask-WTF
- Werkzeug Security

## 4. Project Structure

```text
Banking-Management-System/
│
├── database/
│   └── schema.sql
│
├── static/
│   └── css/
│       └── style.css
│
├── templates/
│   ├── admin.html
│   ├── dashboard.html
│   ├── deposit.html
│   ├── history.html
│   ├── login.html
│   ├── register.html
│   ├── transfer.html
│   └── withdraw.html
│
├── app.py
├── config.py
├── database.py
├── requirements.txt
├── README.md
├── LICENSE
└── .gitignore
```

## 5. Database

The project uses MySQL with a database named:

`banking_system`

The database contains three main tables:

| Table | Description |
|---|---|
| users | Stores user information and roles |
| accounts | Stores bank accounts and balances |
| transactions | Stores banking transaction records |

The database schema is provided in:

`database/schema.sql`

## 6. Installation and Setup

### Requirements

- Python 3
- MySQL Server
- MySQL Workbench
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/omarsalah5197-alt/Banking-Management-System.git
cd Banking-Management-System
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure MySQL

Create a MySQL database named:

```sql
CREATE DATABASE banking_system;
```

To create the tables, execute the SQL statements in:

`database/schema.sql`

### Step 5: Configure Environment Variables

Create a `.env` file in the project root directory.

Add your local database configuration:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=banking_system
DB_PORT=3306
FLASK_SECRET_KEY=your_own_secret_key
```

Replace the example values with your own local configuration. Never upload your `.env` file to GitHub.

### Step 6: Run the Application

```bash
python app.py
```

Open your browser and visit:

`http://127.0.0.1:5000`

## 7. Security

The project includes:

- Password hashing.
- Session-based authentication.
- Role-based access control.
- CSRF protection.
- Environment-based configuration.
- Database constraints for transaction amounts and account balances.

## 8. Project Purpose

This project was developed as a practical application of database management, backend development, authentication, and web application development concepts.

## 9. Author

**Omar Salah**

GitHub: https://github.com/omarsalah5197-alt