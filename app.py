
import os
import secrets
from decimal import Decimal, InvalidOperation
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)

from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_connection


# =====================================
# CONFIGURATION
# =====================================

load_dotenv()

app = Flask(__name__)

SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "FLASK_SECRET_KEY is missing. Add it to your .env file."
    )

app.config["SECRET_KEY"] = SECRET_KEY
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Enable HTTPS-only cookies when deployed with HTTPS.
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("FLASK_HTTPS", "false").lower() == "true"
)

csrf = CSRFProtect(app)


# =====================================
# DATABASE HELPERS
# =====================================

def close_database(cursor, db):
    if cursor:
        try:
            cursor.close()
        except Exception:
            app.logger.exception("Cursor close failed")

    if db:
        try:
            db.close()
        except Exception:
            app.logger.exception("Database close failed")


def rollback_database(db):
    if db:
        try:
            db.rollback()
        except Exception:
            app.logger.exception("Database rollback failed")


def account_is_active(account):
    return account is not None and account["status"] == "ACTIVE"


def get_user_account(cursor, account_id, user_id):
    cursor.execute(
        """
        SELECT
            account_id,
            account_number,
            balance,
            currency,
            status
        FROM accounts
        WHERE account_id = %s
          AND user_id = %s
        FOR UPDATE
        """,
        (account_id, user_id)
    )

    return cursor.fetchone()


# =====================================
# VALIDATION HELPERS
# =====================================

def get_amount(value):
    try:
        amount = Decimal(value)

        if not amount.is_finite() or amount <= 0:
            return None

        if amount != amount.quantize(Decimal("0.01")):
            return None

        if amount > Decimal("9999999999999.99"):
            return None

        return amount

    except (InvalidOperation, ValueError, TypeError):
        return None


def valid_account_id(value):
    return (
        isinstance(value, str)
        and value.isdigit()
        and len(value) <= 10
    )


def generate_account_number(cursor):
    """
    Generate a random 16-digit account number.
    The database UNIQUE constraint remains the final protection
    against duplicate account numbers.
    """

    for _ in range(10):
        account_number = str(
            secrets.randbelow(10 ** 16)
        ).zfill(16)

        cursor.execute(
            """
            SELECT account_id
            FROM accounts
            WHERE account_number = %s
            """,
            (account_number,)
        )

        if cursor.fetchone() is None:
            return account_number

    raise RuntimeError("Could not generate a unique account number.")


# =====================================
# AUTHORIZATION DECORATORS
# =====================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper



def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        db = get_connection()

        if not db:
            flash("Database connection failed.")
            return redirect(url_for("dashboard"))

        cursor = None

        try:
            cursor = db.cursor(dictionary=True)

            cursor.execute(
                "SELECT role FROM users WHERE user_id = %s",
                (session["user_id"],)
            )

            user = cursor.fetchone()

            if not user:
                session.clear()
                return redirect(url_for("login"))

            if user["role"] != "ADMIN":
                session["role"] = user["role"]
                flash("Access denied. Admin only.")
                return redirect(url_for("dashboard"))

            session["role"] = user["role"]

            return function(*args, **kwargs)

        except Exception:
            app.logger.exception("Admin authorization failed")
            flash("Unable to verify admin permissions.")
            return redirect(url_for("dashboard"))

        finally:
            close_database(cursor, db)

    return wrapper


# =====================================
# HOME
# =====================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# =====================================
# REGISTER
# =====================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if len(name) > 100 or len(email) > 150:
            flash("Name or email is too long.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters.")
            return redirect(url_for("register"))

        db = get_connection()

        if not db:
            flash("Database connection failed.")
            return redirect(url_for("register"))

        cursor = None

        try:
            cursor = db.cursor()

            # Start the transaction before the first query.
            db.start_transaction()

            cursor.execute(
                "SELECT user_id FROM users WHERE email = %s",
                (email,)
            )

            if cursor.fetchone():
                db.rollback()
                flash("Email already exists.")
                return redirect(url_for("register"))

            password_hash = generate_password_hash(password)

            cursor.execute(
                """
                INSERT INTO users
                    (full_name, email, password_hash)
                VALUES (%s, %s, %s)
                """,
                (name, email, password_hash)
            )

            user_id = cursor.lastrowid

            account_number = generate_account_number(cursor)

            cursor.execute(
                """
                INSERT INTO accounts
                    (user_id, account_number, balance, status, currency)
                VALUES (%s, %s, 0.00, 'ACTIVE', 'EGP')
                """,
                (user_id, account_number)
            )

            db.commit()

            flash("Account created successfully!")
            return redirect(url_for("login"))

        except Exception:
            rollback_database(db)
            app.logger.exception("Registration failed")

            flash("Registration failed. Please try again.")

        finally:
            close_database(cursor, db)

    return render_template("register.html")


# =====================================
# LOGIN
# =====================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.")
            return redirect(url_for("login"))

        db = get_connection()

        if not db:
            flash("Database connection failed.")
            return redirect(url_for("login"))

        cursor = None

        try:
            cursor = db.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT
                    user_id,
                    full_name,
                    email,
                    password_hash,
                    role
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password_hash"], password
            ):

                session.clear()

                session["user_id"] = user["user_id"]
                session["user_name"] = user["full_name"]
                session["role"] = user["role"]

                return redirect(url_for("dashboard"))

            flash("Invalid email or password.")

        except Exception:
            app.logger.exception("Login failed")
            flash("Login failed. Please try again.")

        finally:
            close_database(cursor, db)

    return render_template("login.html")


# =====================================
# DASHBOARD
# =====================================

@app.route("/dashboard")
@login_required
def dashboard():

    db = get_connection()

    if not db:
        flash("Database connection failed.")
        return redirect(url_for("login"))

    cursor = None

    try:
        cursor = db.cursor(dictionary=True)

        user_id = session["user_id"]

        cursor.execute(
            """
            SELECT
                account_id,
                account_number,
                balance,
                currency,
                status
            FROM accounts
            WHERE user_id = %s
            ORDER BY account_id
            """,
            (user_id,)
        )

        accounts = cursor.fetchall()

        cursor.execute(
            """
            SELECT DISTINCT
                t.transaction_id,
                t.transaction_type,
                t.amount,
                t.status,
                t.created_at
            FROM transactions t
            WHERE
                t.user_id = %s
                OR EXISTS (
                    SELECT 1
                    FROM accounts a
                    WHERE a.user_id = %s
                    AND (
                        a.account_id = t.from_account_id
                        OR a.account_id = t.to_account_id
                    )
                )
            ORDER BY
                t.created_at DESC,
                t.transaction_id DESC
            LIMIT 10
            """,
            (user_id, user_id)
        )

        transactions = cursor.fetchall()

        return render_template(
            "dashboard.html",
            accounts=accounts,
            transactions=transactions,
            user_name=session.get("user_name", "")
        )

    except Exception:
        app.logger.exception("Dashboard loading failed")
        flash("Unable to load dashboard.")
        return redirect(url_for("login"))

    finally:
        close_database(cursor, db)


# =====================================
# DEPOSIT
# =====================================

@app.route("/deposit", methods=["GET", "POST"])
@login_required
def deposit():

    db = get_connection()

    if not db:
        flash("Database connection failed.")
        return redirect(url_for("dashboard"))

    cursor = None

    try:
        cursor = db.cursor(dictionary=True)
        user_id = session["user_id"]

        if request.method == "POST":

            account_id = request.form.get("account_id", "")
            amount = get_amount(request.form.get("amount", ""))

            if not valid_account_id(account_id) or amount is None:
                flash("Please enter a valid amount and account.")
                return redirect(url_for("deposit"))

            db.start_transaction()

            account = get_user_account(
                cursor, account_id, user_id
            )

            if not account_is_active(account):
                db.rollback()
                flash("Account not found or inactive.")
                return redirect(url_for("deposit"))

            cursor.execute(
                """
                UPDATE accounts
                SET balance = balance + %s
                WHERE account_id = %s
                """,
                (amount, account_id)
            )

            cursor.execute(
                """
                INSERT INTO transactions
                (
                    user_id,
                    from_account_id,
                    to_account_id,
                    amount,
                    transaction_type,
                    status
                )
                VALUES (%s, NULL, %s, %s, 'DEPOSIT', 'SUCCESS')
                """,
                (user_id, account_id, amount)
            )

            db.commit()

            flash("Deposit completed successfully!")
            return redirect(url_for("dashboard"))

        cursor.execute(
            """
            SELECT
                account_id,
                account_number,
                balance,
                currency
            FROM accounts
            WHERE user_id = %s
              AND status = 'ACTIVE'
            ORDER BY account_id
            """,
            (user_id,)
        )

        accounts = cursor.fetchall()

        return render_template(
            "deposit.html",
            accounts=accounts
        )

    except Exception:
        rollback_database(db)
        app.logger.exception("Deposit failed")

        flash("Deposit failed. Please try again.")
        return redirect(url_for("dashboard"))

    finally:
        close_database(cursor, db)


# =====================================
# WITHDRAW
# =====================================

@app.route("/withdraw", methods=["GET", "POST"])
@login_required
def withdraw():

    db = get_connection()

    if not db:
        flash("Database connection failed.")
        return redirect(url_for("dashboard"))

    cursor = None

    try:
        cursor = db.cursor(dictionary=True)
        user_id = session["user_id"]

        if request.method == "POST":

            account_id = request.form.get("account_id", "")
            amount = get_amount(request.form.get("amount", ""))

            if not valid_account_id(account_id) or amount is None:
                flash("Please enter a valid amount and account.")
                return redirect(url_for("withdraw"))

            db.start_transaction()

            account = get_user_account(
                cursor, account_id, user_id
            )

            if not account_is_active(account):
                db.rollback()
                flash("Account not found or inactive.")
                return redirect(url_for("withdraw"))

            if Decimal(str(account["balance"])) < amount:
                db.rollback()
                flash("Insufficient balance.")
                return redirect(url_for("withdraw"))

            cursor.execute(
                """
                UPDATE accounts
                SET balance = balance - %s
                WHERE account_id = %s
                """,
                (amount, account_id)
            )

            cursor.execute(
                """
                INSERT INTO transactions
                (
                    user_id,
                    from_account_id,
                    to_account_id,
                    amount,
                    transaction_type,
                    status
                )
                VALUES (%s, %s, NULL, %s, 'WITHDRAW', 'SUCCESS')
                """,
                (user_id, account_id, amount)
            )

            db.commit()

            flash("Withdrawal completed successfully!")
            return redirect(url_for("dashboard"))

        cursor.execute(
            """
            SELECT
                account_id,
                account_number,
                balance,
                currency
            FROM accounts
            WHERE user_id = %s
              AND status = 'ACTIVE'
            ORDER BY account_id
            """,
            (user_id,)
        )

        accounts = cursor.fetchall()

        return render_template(
            "withdraw.html",
            accounts=accounts
        )

    except Exception:
        rollback_database(db)
        app.logger.exception("Withdrawal failed")

        flash("Withdrawal failed. Please try again.")
        return redirect(url_for("dashboard"))

    finally:
        close_database(cursor, db)


# =====================================
# TRANSFER
# =====================================

@app.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():

    db = get_connection()

    if not db:
        flash("Database connection failed.")
        return redirect(url_for("dashboard"))

    cursor = None

    try:
        cursor = db.cursor(dictionary=True)
        user_id = session["user_id"]

        if request.method == "POST":

            source_id = request.form.get("account_id", "")

            destination_number = request.form.get(
                "destination_account", ""
            ).strip()

            amount = get_amount(request.form.get("amount", ""))

            if (
                not valid_account_id(source_id)
                or not destination_number
                or len(destination_number) > 20
                or amount is None
            ):
                flash("Please enter valid transfer details.")
                return redirect(url_for("transfer"))

            # Begin before running any SELECT query.
            db.start_transaction()

            cursor.execute(
                """
                SELECT account_id
                FROM accounts
                WHERE account_id = %s
                  AND user_id = %s
                """,
                (source_id, user_id)
            )

            source = cursor.fetchone()

            cursor.execute(
                """
                SELECT account_id
                FROM accounts
                WHERE account_number = %s
                """,
                (destination_number,)
            )

            destination = cursor.fetchone()

            if not source or not destination:
                db.rollback()
                flash("Source or destination account not found.")
                return redirect(url_for("transfer"))

            source_id = source["account_id"]
            destination_id = destination["account_id"]

            if source_id == destination_id:
                db.rollback()
                flash("You cannot transfer to the same account.")
                return redirect(url_for("transfer"))

            # Lock both accounts in a consistent order.
            cursor.execute(
                """
                SELECT
                    account_id,
                    balance,
                    status,
                    currency
                FROM accounts
                WHERE account_id IN (%s, %s)
                ORDER BY account_id
                FOR UPDATE
                """,
                (source_id, destination_id)
            )

            locked_accounts = {
                row["account_id"]: row
                for row in cursor.fetchall()
            }

            sender = locked_accounts.get(source_id)
            receiver = locked_accounts.get(destination_id)

            if not account_is_active(sender) or not account_is_active(receiver):
                db.rollback()
                flash("One of the accounts is inactive.")
                return redirect(url_for("transfer"))

            if sender["currency"] != receiver["currency"]:
                db.rollback()
                flash("Cannot transfer between different currencies.")
                return redirect(url_for("transfer"))

            if Decimal(str(sender["balance"])) < amount:
                db.rollback()
                flash("Insufficient balance.")
                return redirect(url_for("transfer"))

            cursor.execute(
                """
                UPDATE accounts
                SET balance = balance - %s
                WHERE account_id = %s
                """,
                (amount, source_id)
            )

            cursor.execute(
                """
                UPDATE accounts
                SET balance = balance + %s
                WHERE account_id = %s
                """,
                (amount, destination_id)
            )

            cursor.execute(
                """
                INSERT INTO transactions
                (
                    user_id,
                    from_account_id,
                    to_account_id,
                    amount,
                    transaction_type,
                    status
                )
                VALUES (%s, %s, %s, %s, 'TRANSFER', 'SUCCESS')
                """,
                (user_id, source_id, destination_id, amount)
            )

            db.commit()

            flash("Transfer completed successfully!")
            return redirect(url_for("dashboard"))

        cursor.execute(
            """
            SELECT
                account_id,
                account_number,
                balance,
                currency
            FROM accounts
            WHERE user_id = %s
              AND status = 'ACTIVE'
            ORDER BY account_id
            """,
            (user_id,)
        )

        accounts = cursor.fetchall()

        return render_template(
            "transfer.html",
            accounts=accounts
        )

    except Exception:
        rollback_database(db)
        app.logger.exception("Transfer failed")

        flash("Transfer failed. Please try again.")
        return redirect(url_for("dashboard"))

    finally:
        close_database(cursor, db)


# =====================================
# TRANSACTION HISTORY
# =====================================

@app.route("/history")
@login_required
def history():

    db = get_connection()

    if not db:
        flash("Database connection failed.")
        return redirect(url_for("dashboard"))

    cursor = None

    try:
        cursor = db.cursor(dictionary=True)
        user_id = session["user_id"]

        cursor.execute(
            """
            SELECT
                t.transaction_id,
                t.transaction_type,
                t.amount,
                t.status,
                t.created_at,

                fa.account_number AS from_account,
                ta.account_number AS to_account,

                CASE
                    WHEN t.transaction_type = 'DEPOSIT'
                        THEN 'Deposit'

                    WHEN t.transaction_type = 'WITHDRAW'
                        THEN 'Withdraw'

                    WHEN t.transaction_type = 'TRANSFER'
                         AND fa.user_id = %s
                        THEN 'Sent'

                    WHEN t.transaction_type = 'TRANSFER'
                         AND ta.user_id = %s
                        THEN 'Received'

                    ELSE t.transaction_type
                END AS direction

            FROM transactions t

            LEFT JOIN accounts fa
                ON t.from_account_id = fa.account_id

            LEFT JOIN accounts ta
                ON t.to_account_id = ta.account_id

            WHERE fa.user_id = %s
               OR ta.user_id = %s

            ORDER BY
                t.created_at DESC,
                t.transaction_id DESC
            """,
            (user_id, user_id, user_id, user_id)
        )

        transactions = cursor.fetchall()

        return render_template(
            "history.html",
            transactions=transactions
        )

    except Exception:
        app.logger.exception("Transaction history loading failed")

        flash("Could not load transaction history.")
        return redirect(url_for("dashboard"))

    finally:
        close_database(cursor, db)


# =====================================
# ADMIN DASHBOARD
# =====================================

@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():

    db = get_connection()

    if not db:
        flash("Database connection failed.")
        return redirect(url_for("dashboard"))

    cursor = None

    try:
        cursor = db.cursor(dictionary=True)

        search_query = request.args.get("q", "").strip()
        search_pattern = f"%{search_query}%"

        transaction_query = request.args.get(
            "transaction_q", ""
        ).strip()

        transaction_pattern = f"%{transaction_query}%"

        # SYSTEM STATISTICS

        cursor.execute(
            "SELECT COUNT(*) AS total_users FROM users"
        )
        total_users = cursor.fetchone()["total_users"]

        cursor.execute(
            "SELECT COUNT(*) AS total_accounts FROM accounts"
        )
        total_accounts = cursor.fetchone()["total_accounts"]

        cursor.execute(
            """
            SELECT COALESCE(SUM(balance), 0) AS total_balance
            FROM accounts
            """
        )
        total_balance = cursor.fetchone()["total_balance"]

        cursor.execute(
            "SELECT COUNT(*) AS total_transactions FROM transactions"
        )
        total_transactions = cursor.fetchone()["total_transactions"]

        # TRANSACTION SEARCH

        cursor.execute(
            """
            SELECT
                t.transaction_id,
                t.transaction_type,
                t.amount,
                t.status,
                t.created_at,
                u.full_name,
                fa.account_number AS from_account,
                ta.account_number AS to_account

            FROM transactions t

            LEFT JOIN users u
                ON t.user_id = u.user_id

            LEFT JOIN accounts fa
                ON t.from_account_id = fa.account_id

            LEFT JOIN accounts ta
                ON t.to_account_id = ta.account_id

            WHERE
                %s = ''
                OR CAST(t.transaction_id AS CHAR) LIKE %s
                OR COALESCE(u.full_name, '') LIKE %s
                OR COALESCE(fa.account_number, '') LIKE %s
                OR COALESCE(ta.account_number, '') LIKE %s
                OR t.transaction_type LIKE %s

            ORDER BY
                t.created_at DESC,
                t.transaction_id DESC

            LIMIT 100
            """,
            (
                transaction_query,
                transaction_pattern,
                transaction_pattern,
                transaction_pattern,
                transaction_pattern,
                transaction_pattern
            )
        )

        recent_transactions = cursor.fetchall()

        # USER SEARCH

        cursor.execute(
            """
            SELECT
                u.user_id,
                u.full_name,
                u.email,
                u.role,
                a.account_number,
                a.balance,
                a.currency,
                a.status

            FROM users u

            LEFT JOIN accounts a
                ON u.user_id = a.user_id

            WHERE
                %s = ''
                OR u.full_name LIKE %s
                OR u.email LIKE %s
                OR COALESCE(a.account_number, '') LIKE %s

            ORDER BY
                u.user_id DESC,
                a.account_id
            """,
            (
                search_query,
                search_pattern,
                search_pattern,
                search_pattern
            )
        )

        users = cursor.fetchall()

        return render_template(
            "admin.html",
            total_users=total_users,
            total_accounts=total_accounts,
            total_balance=total_balance,
            total_transactions=total_transactions,
            recent_transactions=recent_transactions,
            users=users,
            search_query=search_query,
            transaction_query=transaction_query
        )

    except Exception:
        app.logger.exception("Admin dashboard loading failed")

        flash("Could not load admin dashboard.")
        return redirect(url_for("dashboard"))

    finally:
        close_database(cursor, db)


# =====================================
# LOGOUT
# =====================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    flash("You have been logged out.")

    return redirect(url_for("login"))


# =====================================
# ERROR HANDLERS
# =====================================

@app.errorhandler(404)
def page_not_found(error):
    return "Page not found", 404


# =====================================
# RUN APPLICATION
# =====================================

if __name__ == "__main__":

    debug_mode = (
        os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )

    app.run(
        debug=debug_mode,
        host="127.0.0.1",
        port=5000
    )
