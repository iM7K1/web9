"""Database setup and seed data for NebulaBank (fictional bank, fake people)."""
import os
import sqlite3

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "bank.db"))

SCHEMA = """
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS vault_secrets;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,            -- stored in plaintext (A02: Cryptographic Failures)
    role TEXT NOT NULL DEFAULT 'customer',
    full_name TEXT, age INTEGER, date_of_birth TEXT, gender TEXT, nationality TEXT,
    national_id TEXT, phone TEXT, email TEXT, address TEXT, city TEXT,
    occupation TEXT, employer TEXT, monthly_income INTEGER, marital_status TEXT,
    account_number TEXT, iban TEXT, balance REAL NOT NULL DEFAULT 0,
    card_number TEXT, card_expiry TEXT, card_cvv TEXT, pin TEXT,
    security_question TEXT, security_answer TEXT,
    notes TEXT
);

CREATE TABLE transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_id INTEGER, to_id INTEGER,
    type TEXT NOT NULL,                 -- transfer | withdraw | deposit
    amount REAL NOT NULL,
    memo TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE vault_secrets (
    id INTEGER PRIMARY KEY,
    name TEXT, value TEXT
);
"""

# All people below are fictional. Phone numbers use a fake 555 range.
USERS = [
    # username, password, role, full_name, age, dob, gender, nationality, national_id, phone, email,
    # address, city, occupation, employer, income, marital, acct, iban, balance,
    # card, expiry, cvv, pin, sec_q, sec_a, notes
    ("admin", "Adm1n!Vault2026", "admin", "Victor Hale", 52, "1974-03-09", "Male", "British",
     "NB-ID-000001", "+1-555-0100", "victor.hale@nebulabank.test", "1 Nebula Plaza, Floor 40", "Metro City",
     "Branch Director", "NebulaBank", 42000, "Married", "1000000001", "NB00NEBU1000000001", 2500000.00,
     "4000123412340001", "09/29", "731", "9911", "What was the name of your first pet?", "Rex",
     "Internal: master vault override code NB-STAFF-OVERRIDE-7731. Do not share."),
    ("john", "john123", "customer", "John Carter", 34, "1992-06-14", "Male", "American",
     "NB-ID-104522", "+1-555-0134", "john.carter@mail.test", "22 Oak Street, Apt 4B", "Metro City",
     "Software Engineer", "Pixelforge Ltd", 7800, "Single", "1000000002", "NB00NEBU1000000002", 5200.50,
     "4000123412340002", "04/28", "212", "1234", "What city were you born in?", "Austin",
     "Prefers email contact."),
    ("alice", "sunshine88", "customer", "Alice Moreno", 29, "1997-11-02", "Female", "Spanish",
     "NB-ID-208871", "+1-555-0177", "alice.moreno@mail.test", "9 River Lane", "Harbor Town",
     "Nurse", "St. Mary Clinic", 5400, "Married", "1000000003", "NB00NEBU1000000003", 18450.00,
     "4000123412340003", "12/27", "845", "0420", "What is your mother's maiden name?", "Lopez",
     "VIP customer, mortgage pending."),
    ("bob", "qwerty", "customer", "Bob Nguyen", 41, "1985-01-23", "Male", "Vietnamese",
     "NB-ID-331090", "+1-555-0199", "bob.nguyen@mail.test", "305 Pine Avenue", "Metro City",
     "Restaurant Owner", "Pho Real", 12500, "Divorced", "1000000004", "NB00NEBU1000000004", 96320.75,
     "4000123412340004", "07/26", "309", "7777", "What was your first car?", "Civic",
     "Flagged for large cash deposits."),
    ("sara", "Sara@2001", "customer", "Sara Al-Amin", 25, "2001-08-30", "Female", "Jordanian",
     "NB-ID-447812", "+1-555-0145", "sara.alamin@mail.test", "17 Cedar Court", "Harbor Town",
     "Graphic Designer", "Freelance", 3900, "Single", "1000000005", "NB00NEBU1000000005", 2310.00,
     "4000123412340005", "02/30", "561", "2001", "What is your favorite book?", "Dune",
     ""),
    ("omar", "omar2024", "customer", "Omar Haddad", 38, "1988-05-17", "Male", "Lebanese",
     "NB-ID-559034", "+1-555-0112", "omar.haddad@mail.test", "88 Maple Road", "Metro City",
     "Civil Engineer", "BuildRight Co", 9100, "Married", "1000000006", "NB00NEBU1000000006", 43780.20,
     "4000123412340006", "10/28", "118", "5555", "What was your childhood nickname?", "Ommi",
     "Has a car loan."),
    ("emma", "password1", "customer", "Emma Schultz", 63, "1963-12-05", "Female", "German",
     "NB-ID-660129", "+1-555-0188", "emma.schultz@mail.test", "4 Elm Square", "Old Bridge",
     "Retired Teacher", "N/A", 2800, "Widowed", "1000000007", "NB00NEBU1000000007", 312900.00,
     "4000123412340007", "05/27", "990", "1963", "What street did you grow up on?", "Linden",
     "Elderly customer - extra fraud monitoring."),
    ("liam", "liam!liam", "customer", "Liam O'Brien", 19, "2007-02-11", "Male", "Irish",
     "NB-ID-771345", "+1-555-0161", "liam.obrien@mail.test", "Dorm 12, City University", "Metro City",
     "Student", "City University", 600, "Single", "1000000008", "NB00NEBU1000000008", 145.30,
     "4000123412340008", "11/29", "404", "0000", "What is your favorite team?", "Celtic",
     ""),
]

TRANSACTIONS = [
    (2, 3, "transfer", 120.00, "Dinner split"),
    (3, 2, "transfer", 45.50, "Movie tickets"),
    (4, 6, "transfer", 2500.00, "Invoice #8812"),
    (7, 3, "transfer", 300.00, "Birthday gift for Alice"),
    (None, 2, "deposit", 3000.00, "Salary"),
    (2, None, "withdraw", 200.00, "ATM withdrawal"),
    (6, 5, "transfer", 80.00, "Logo design"),
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.executemany(
        "INSERT INTO users (username,password,role,full_name,age,date_of_birth,gender,nationality,"
        "national_id,phone,email,address,city,occupation,employer,monthly_income,marital_status,"
        "account_number,iban,balance,card_number,card_expiry,card_cvv,pin,security_question,"
        "security_answer,notes) VALUES (" + ",".join(["?"] * 27) + ")",
        USERS,
    )
    conn.executemany(
        "INSERT INTO transactions (from_id,to_id,type,amount,memo) VALUES (?,?,?,?,?)",
        TRANSACTIONS,
    )
    conn.executemany(
        "INSERT INTO vault_secrets (id,name,value) VALUES (?,?,?)",
        [(1, "db_root_password", "NbVault!r00t_2026"),
         (2, "swift_api_key", "sk_live_nebula_9f8e7d6c5b4a")],
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialised at", DB_PATH)
