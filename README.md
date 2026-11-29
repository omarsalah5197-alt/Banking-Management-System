# Banking Management System

A web-based Banking Management System built with **Python, Flask, and MySQL**. The application allows customers to manage their bank accounts and perform basic banking transactions through a simple and user-friendly interface.

## Project Overview

The Banking Management System is designed to simulate essential banking operations. It provides secure user authentication, account management, transaction processing, and an administrative dashboard.

The system uses Flask for backend development and MySQL for storing user, account, and transaction data.

## Features

### Customer Features
- User registration and login.
- Secure password hashing.
- Customer dashboard.
- View bank account details and balances.
- Deposit money.
- Withdraw money.
- Transfer money between accounts.
- View transaction history.
- Secure logout.

### Administrator Features
- Dedicated Admin Dashboard.
- View registered users.
- View bank accounts.
- Monitor total account balances.
- View recent transactions.
- Search and review banking records.

### Security Features
- Password hashing using Werkzeug.
- Session-based authentication.
- Role-based access control.
- CSRF protection.
- Protected routes.
- Environment-based configuration for sensitive settings.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| MySQL | Database management |
| HTML5 | Page structure |
| CSS3 | User interface and styling |
| Jinja2 | Dynamic HTML templates |
| Werkzeug | Password hashing |
| Flask-WTF | CSRF protection |
| python-dotenv | Environment configuration |
| mysql-connector-python | MySQL connection |

## Project Structure

```text
Banking-Management-System/
│
├── app.py
├── config.py
├── database.py
├── requirements.txt
├── README.md
├── LICENSE
│
├── static/
│   └── css/
│       └── style.css
│
└── templates/
    ├── admin.html
    ├── base.html
    ├── dashboard.html
    ├── deposit.html
    ├── history.html
    ├── login.html
    ├── register.html
    ├── transfer.html
    └── withdraw.html
```

## Database

The application uses MySQL with a database named:

`banking_system`

The main database tables are:

- **users:** Stores user information and authentication data.
- **accounts:** Stores bank account numbers, balances, currencies, and account statuses.
- **transactions:** Stores deposits, withdrawals, and transfers.

The database must be created and configured before running the application.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/omarsalah5197-alt/Banking-Management-System.git
```

### 2. Navigate to the Project Folder

```bash
cd Banking-Management-System
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root directory.

Add your local configuration:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=YOUR_MYSQL_PASSWORD
DB_NAME=banking_system
DB_PORT=3306

FLASK_SECRET_KEY=YOUR_SECRET_KEY
```

Replace the example values with your own local configuration. Never upload your `.env` file to GitHub.

### 6. Configure MySQL

- Open MySQL Workbench.
- Create a database named `banking_system`.
- Create the required tables: `users`, `accounts`, and `transactions`.
- Ensure that the table structures match the SQL queries and relationships used in `app.py`.

### 7. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Main Banking Operations

| Operation | Description |
|---|---|
| Deposit | Adds money to a bank account. |
| Withdraw | Removes money from a bank account. |
| Transfer | Moves money between bank accounts. |
| Transaction History | Displays previous banking transactions. |

## Project Purpose

This project was developed as a practical application of backend web development and database management concepts.

It demonstrates the integration of Python, Flask, MySQL, authentication, and transaction processing in a complete web application.

## Author

**Omar Salah**

GitHub: https://github.com/omarsalah5197-alt

---

**Banking Management System — Secure and Simple Banking Operations.**