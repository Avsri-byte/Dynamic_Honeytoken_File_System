"""
ULTIMATE HONEYTOKEN FILE GENERATOR
Creates convincingly realistic fake sensitive files
Works without any external dependencies (uses only stdlib + openpyxl + reportlab)
"""

import os
import json
import csv
import random
import schedule
import threading
import string
import hashlib
import datetime
import time
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# ─────────────────────────────────────────
#   FAKE DATA POOLS (no Faker needed!)
# ─────────────────────────────────────────

FIRST_NAMES = [
    "James", "Emma", "Oliver", "Sophia", "William", "Ava", "Benjamin", "Isabella",
    "Lucas", "Mia", "Henry", "Amelia", "Alexander", "Harper", "Mason", "Evelyn",
    "Ethan", "Abigail", "Daniel", "Emily", "Michael", "Ella", "Matthew", "Elizabeth",
    "Aiden", "Camila", "Joseph", "Luna", "Jackson", "Sofia", "Sebastian", "Avery",
    "Jack", "Mila", "Owen", "Aria", "Samuel", "Scarlett", "David", "Penelope"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores"
]

COMPANIES = [
    "Nexus Corp", "Atlas Systems", "Vertex Tech", "Pinnacle Solutions", "Summit Digital",
    "Apex Innovations", "Horizon Enterprises", "Meridian Group", "Zenith Partners",
    "Eclipse Technologies", "Orion Software", "Stratos Inc", "Quantum Dynamics",
    "Matrix Consulting", "Fusion Analytics", "Catalyst Networks", "Synergy Global",
    "Delta Operations", "Sigma Solutions", "Lambda Systems"
]

DEPARTMENTS = [
    "Engineering", "Sales", "Marketing", "Finance", "HR", "Operations",
    "Product", "Legal", "Support", "Security", "IT", "DevOps", "Research"
]

DOMAINS = [
    "gmail.com", "yahoo.com", "outlook.com", "company.com", "corp.net",
    "business.org", "enterprise.io", "tech.com", "group.net", "solutions.co"
]

STREET_NAMES = [
    "Oak Street", "Maple Avenue", "Cedar Lane", "Pine Road", "Elm Boulevard",
    "Washington Street", "Park Avenue", "Lake Drive", "Hill Road", "River Lane",
    "Forest Way", "Summit Drive", "Valley Road", "Harbor Lane", "Bridge Street"
]

CITIES = [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
    "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville",
    "Seattle", "Denver", "Nashville", "Boston", "Portland", "Atlanta", "Miami"
]

STATES = ["NY", "CA", "IL", "TX", "AZ", "PA", "FL", "WA", "CO", "TN", "MA", "OR", "GA"]

PRODUCT_NAMES = [
    "Enterprise Suite Pro", "CloudSync Premium", "DataVault Ultimate",
    "SecureConnect Plus", "Analytics Dashboard", "AutomateFlow", "SmartReport Pro",
    "TeamHub Enterprise", "StorageMax", "NetworkShield", "DevPlatform Core",
    "AppBuilder Suite", "MonitorPro", "BackupMaster", "IntegrateX"
]

AWS_REGIONS = ["us-east-1", "us-west-2", "eu-west-1", "ap-southeast-1", "us-central-1"]


# This will regenerate files in 14 days

def rotate_decoys(folder="./fake_files", interval_days=14):
    """Regenerate all decoys on a schedule"""
    def job():
        print(f"[{datetime.datetime.now()}] Rotating honeytoken files...")
        create_all_decoys(folder)
    
    schedule.every(interval_days).days.do(job)
    
    thread = threading.Thread(target=lambda: [schedule.run_pending() or time.sleep(3600)], daemon=True)
    thread.start()

# ─────────────────────────────────────────
#   HELPER FUNCTIONS
# ─────────────────────────────────────────

def rnd_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def rnd_username():
    fn = random.choice(FIRST_NAMES).lower()
    ln = random.choice(LAST_NAMES).lower()
    sep = random.choice([".", "_", ""])
    return f"{fn}{sep}{ln}{random.randint(1,99) if random.random() > 0.6 else ''}"

def rnd_email(username=None):
    if not username:
        username = rnd_username()
    return f"{username}@{random.choice(DOMAINS)}"

def rnd_password(length=None):
    if not length:
        length = random.randint(10, 18)
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(random.choices(chars, k=length))

def rnd_phone():
    return f"+1 ({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}"

def rnd_address():
    return f"{random.randint(1,9999)} {random.choice(STREET_NAMES)}, {random.choice(CITIES)}, {random.choice(STATES)} {random.randint(10000,99999)}"

def rnd_sha256():
    return hashlib.sha256(os.urandom(32)).hexdigest()

def rnd_sha1():
    return hashlib.sha1(os.urandom(20)).hexdigest()

def rnd_api_key(prefix="sk", length=32):
    chars = string.ascii_letters + string.digits
    return f"{prefix}_{''.join(random.choices(chars, k=length))}"

def rnd_ip():
    return f"{random.randint(10,200)}.{random.randint(1,254)}.{random.randint(1,254)}.{random.randint(1,254)}"

def rnd_date(years_back=3):
    days = random.randint(0, 365 * years_back)
    d = datetime.date.today() - datetime.timedelta(days=days)
    return d.strftime("%Y-%m-%d")

def rnd_amount(min_val=100, max_val=50000):
    return round(random.uniform(min_val, max_val), 2)

def rnd_cc_number():
    # Fake (invalid) card numbers
    prefix = random.choice(["4xxx", "5xxx", "3xxx"])
    return f"{random.randint(4000,4999)}-{random.randint(1000,9999)}-{random.randint(1000,9999)}-{random.randint(1000,9999)}"

def rnd_ssn():
    # Fake SSN format (not real)
    return f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}"

def set_old_timestamps(filepath, days_old=None):
    """Make file look aged - not created today!"""
    if days_old is None:
        days_old = random.randint(30, 730)  # 1 month to 2 years old
    old_time = time.time() - (days_old * 86400)
    os.utime(filepath, (old_time, old_time))

# ─────────────────────────────────────────
#   FILE GENERATORS
# ─────────────────────────────────────────

def create_passwords_txt(folder):
    """Realistic password/credentials text file"""
    filepath = os.path.join(folder, "passwords.txt")
    company = random.choice(COMPANIES)
    
    content = f"""COMPANY CREDENTIALS & ACCESS LOG
{company} - Internal Use Only
Last Updated: {rnd_date(0)}
Owner: IT Administration
Classification: CONFIDENTIAL
{"=" * 55}

>>> SYSTEM ACCOUNTS <<<

[Production Database]
Host: db-prod-01.{company.lower().replace(' ','')}.internal
Port: 5432
Username: db_admin
Password: {rnd_password(14)}
Database: prod_main

[Staging Database]  
Host: db-staging.internal
Username: staging_user
Password: {rnd_password(12)}

[Admin Panel]
URL: https://admin.{company.lower().replace(' ','')}.com/login
Username: sysadmin
Password: {rnd_password(16)}
2FA Backup: {random.randint(100000,999999)}

>>> EMPLOYEE ACCOUNTS <<<

"""
    for _ in range(8):
        name = rnd_name()
        uname = rnd_username()
        content += f"Name:     {name}\n"
        content += f"Username: {uname}\n"
        content += f"Email:    {rnd_email(uname)}\n"
        content += f"Password: {rnd_password()}\n"
        content += f"Role:     {random.choice(DEPARTMENTS)}\n"
        content += "-" * 40 + "\n"

    content += f"""
>>> SERVICE CREDENTIALS <<<

AWS Access Key:    AKIA{rnd_sha1()[:16].upper()}
AWS Secret Key:    {rnd_sha256()[:40]}
AWS Region:        {random.choice(AWS_REGIONS)}

Slack Token:       xoxb-{random.randint(10000,99999)}-{random.randint(10000,99999)}-{rnd_sha1()[:24]}
GitHub Token:      ghp_{rnd_sha1()[:36]}
SendGrid API Key:  SG.{rnd_sha1()[:22]}.{rnd_sha1()[:43]}

>>> NOTES <<<
- Change all passwords quarterly
- Rotate API keys every 6 months  
- Do NOT share this file externally
- Report any suspicious access to security@{company.lower().replace(' ','')}.com
"""
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    
    set_old_timestamps(filepath)
    print(f"  ✅ Created: passwords.txt")
    return filepath


def create_api_keys_json(folder):
    """Realistic API keys JSON config file"""
    filepath = os.path.join(folder, "api_keys.json")
    company = random.choice(COMPANIES)
    
    data = {
        "_metadata": {
            "company": company,
            "environment": "production",
            "last_rotated": rnd_date(1),
            "rotation_due": (datetime.date.today() + datetime.timedelta(days=random.randint(30, 180))).strftime("%Y-%m-%d"),
            "owner": rnd_email(),
            "classification": "SECRET"
        },
        "database": {
            "primary": {
                "host": f"db-prod.{company.lower().replace(' ', '-')}.internal",
                "port": 5432,
                "name": "production_db",
                "username": "prod_admin",
                "password": rnd_password(16),
                "ssl": True
            },
            "replica": {
                "host": f"db-replica.{company.lower().replace(' ', '-')}.internal",
                "port": 5432,
                "username": "readonly_user",
                "password": rnd_password(14)
            }
        },
        "aws": {
            "access_key_id": f"AKIA{rnd_sha1()[:16].upper()}",
            "secret_access_key": rnd_sha256()[:40],
            "region": random.choice(AWS_REGIONS),
            "s3_bucket": f"{company.lower().replace(' ', '-')}-prod-storage",
            "cloudfront_key": rnd_sha256()[:32]
        },
        "payment": {
            "stripe": {
                "public_key": f"pk_live_{rnd_sha1()[:24]}",
                "secret_key": f"sk_live_{rnd_sha256()[:32]}",
                "webhook_secret": f"whsec_{rnd_sha1()[:32]}"
            },
            "paypal": {
                "client_id": rnd_sha256()[:40],
                "client_secret": rnd_sha256()[:40],
                "environment": "production"
            }
        },
        "services": {
            "sendgrid_api_key": f"SG.{rnd_sha1()[:22]}.{rnd_sha1()[:43]}",
            "twilio_account_sid": f"AC{rnd_sha1()[:32]}",
            "twilio_auth_token": rnd_sha1(),
            "slack_bot_token": f"xoxb-{random.randint(10000,99999)}-{random.randint(10000,99999)}-{rnd_sha1()[:24]}",
            "github_token": f"ghp_{rnd_sha1()[:36]}",
            "google_oauth_secret": rnd_sha256()[:35],
            "jwt_secret": rnd_sha256()
        },
        "monitoring": {
            "datadog_api_key": rnd_sha256()[:32],
            "sentry_dsn": f"https://{rnd_sha1()[:32]}@o{random.randint(100000,999999)}.ingest.sentry.io/{random.randint(1000000,9999999)}"
        }
    }
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    
    set_old_timestamps(filepath)
    print(f"  ✅ Created: api_keys.json")
    return filepath


def create_customer_data_csv(folder):
    """Realistic customer database CSV"""
    filepath = os.path.join(folder, "customer_database.csv")
    
    headers = [
        "customer_id", "full_name", "email", "phone", "address",
        "city", "state", "zip", "date_joined", "subscription_plan",
        "credit_card", "card_expiry", "billing_status", "total_spent",
        "last_purchase", "notes"
    ]
    
    plans = ["Basic", "Pro", "Enterprise", "Premium", "Starter", "Business"]
    statuses = ["Active", "Active", "Active", "Overdue", "Cancelled", "Suspended"]
    
    rows = []
    for i in range(1, 151):  # 150 customers looks realistic
        name = rnd_name()
        city = random.choice(CITIES)
        state = random.choice(STATES)
        
        rows.append([
            f"CUST-{10000 + i}",
            name,
            rnd_email(rnd_username()),
            rnd_phone(),
            f"{random.randint(1, 9999)} {random.choice(STREET_NAMES)}",
            city,
            state,
            str(random.randint(10000, 99999)),
            rnd_date(3),
            random.choice(plans),
            rnd_cc_number(),
            f"{random.randint(1,12):02d}/{random.randint(24,29)}",
            random.choice(statuses),
            f"${rnd_amount(50, 5000):.2f}",
            rnd_date(1),
            random.choice(["VIP customer", "Requested callback", "", "Auto-renewal on", "", "Referred by partner", ""])
        ])
    
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    
    set_old_timestamps(filepath)
    print(f"  ✅ Created: customer_database.csv")
    return filepath


def create_financial_data_xlsx(folder):
    """Realistic financial spreadsheet"""
    filepath = os.path.join(folder, "Q4_Financial_Report.xlsx")
    wb = openpyxl.Workbook()
    
    # ── STYLES ──
    header_font    = Font(bold=True, color="FFFFFF", size=11)
    header_fill    = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    subheader_fill = PatternFill(start_color="2E75B6", end_color="2E75B6", fill_type="solid")
    alt_fill       = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
    total_fill     = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    total_font     = Font(bold=True, size=11)
    center_align   = Alignment(horizontal="center", vertical="center")
    right_align    = Alignment(horizontal="right")
    border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"),  bottom=Side(style="thin")
    )
    
    # ─── SHEET 1: Revenue Summary ───
    ws1 = wb.active
    ws1.title = "Revenue Summary"
    
    # Title
    ws1.merge_cells("A1:G1")
    ws1["A1"] = "Q4 FINANCIAL REPORT - CONFIDENTIAL"
    ws1["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws1["A1"].alignment = center_align
    
    ws1.merge_cells("A2:G2")
    company = random.choice(COMPANIES)
    ws1["A2"] = f"{company}  |  Fiscal Year {datetime.date.today().year}  |  Prepared by Finance Dept"
    ws1["A2"].font = Font(italic=True, size=10, color="666666")
    ws1["A2"].alignment = center_align
    
    ws1.append([])
    
    # Headers
    headers = ["Month", "Revenue", "COGS", "Gross Profit", "Operating Expenses", "Net Income", "Margin %"]
    ws1.append(headers)
    for col, _ in enumerate(headers, 1):
        cell = ws1.cell(row=4, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = border
    
    months = ["October", "November", "December"]
    total_rev = total_cogs = total_gp = total_opex = total_ni = 0
    
    for row_idx, month in enumerate(months, 5):
        rev  = rnd_amount(800000, 2500000)
        cogs = rev * random.uniform(0.35, 0.55)
        gp   = rev - cogs
        opex = rev * random.uniform(0.20, 0.35)
        ni   = gp - opex
        margin = (ni / rev) * 100
        
        total_rev  += rev
        total_cogs += cogs
        total_gp   += gp
        total_opex += opex
        total_ni   += ni
        
        row_data = [month, rev, cogs, gp, opex, ni, f"{margin:.1f}%"]
        ws1.append(row_data)
        
        fill = alt_fill if row_idx % 2 == 0 else None
        for col in range(1, 8):
            cell = ws1.cell(row=row_idx, column=col)
            cell.border = border
            cell.alignment = center_align if col in [1, 7] else right_align
            if fill:
                cell.fill = fill
            if col in [2, 3, 4, 5, 6]:
                cell.number_format = '$#,##0.00'
    
    # Totals row
    total_row = ["Q4 TOTAL", total_rev, total_cogs, total_gp, total_opex, total_ni,
                 f"{(total_ni/total_rev)*100:.1f}%"]
    ws1.append(total_row)
    total_row_num = ws1.max_row
    for col in range(1, 8):
        cell = ws1.cell(row=total_row_num, column=col)
        cell.font  = total_font
        cell.fill  = total_fill
        cell.border = border
        cell.alignment = center_align if col in [1, 7] else right_align
        if col in [2, 3, 4, 5, 6]:
            cell.number_format = '$#,##0.00'
    
    ws1.column_dimensions["A"].width = 15
    for col in ["B","C","D","E","F"]:
        ws1.column_dimensions[col].width = 18
    ws1.column_dimensions["G"].width = 12
    
    # ─── SHEET 2: Transactions ───
    ws2 = wb.create_sheet("Transactions")
    
    tx_headers = ["Transaction ID", "Date", "Client", "Description", "Amount", "Category", "Status"]
    ws2.append(tx_headers)
    for col, _ in enumerate(tx_headers, 1):
        cell = ws2.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = border
    
    categories = ["Software License", "Consulting", "Support Contract", "Implementation", "Training", "Maintenance"]
    statuses   = ["Paid", "Paid", "Paid", "Pending", "Overdue"]
    
    for i in range(1, 81):
        amount = rnd_amount(500, 75000)
        tx = [
            f"TXN-{random.randint(100000, 999999)}",
            rnd_date(1),
            random.choice(COMPANIES),
            random.choice(PRODUCT_NAMES),
            amount,
            random.choice(categories),
            random.choice(statuses)
        ]
        ws2.append(tx)
        for col in range(1, 8):
            cell = ws2.cell(row=i+1, column=col)
            cell.border = border
            if col == 5:
                cell.number_format = '$#,##0.00'
    
    for col, w in zip(["A","B","C","D","E","F","G"], [18, 12, 22, 25, 14, 20, 10]):
        ws2.column_dimensions[col].width = w
    
    # ─── SHEET 3: Employee Salaries ───
    ws3 = wb.create_sheet("Payroll")
    
    pay_headers = ["Employee ID", "Name", "Department", "Role", "Base Salary", "Bonus", "Total Comp"]
    ws3.append(pay_headers)
    for col, _ in enumerate(pay_headers, 1):
        cell = ws3.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = PatternFill(start_color="7B2C2C", end_color="7B2C2C", fill_type="solid")
        cell.alignment = center_align
        cell.border = border
    
    roles = ["Junior Developer", "Senior Developer", "Manager", "Director", "VP",
             "Analyst", "Lead Engineer", "Principal Architect", "Coordinator", "Executive"]
    
    for i in range(1, 51):
        base   = rnd_amount(55000, 220000)
        bonus  = base * random.uniform(0.05, 0.25)
        total  = base + bonus
        emp = [
            f"EMP-{1000 + i}",
            rnd_name(),
            random.choice(DEPARTMENTS),
            random.choice(roles),
            base,
            bonus,
            total
        ]
        ws3.append(emp)
        for col in range(1, 8):
            cell = ws3.cell(row=i+1, column=col)
            cell.border = border
            if col in [5, 6, 7]:
                cell.number_format = '$#,##0.00'
    
    for col, w in zip(["A","B","C","D","E","F","G"], [12, 20, 15, 22, 15, 12, 15]):
        ws3.column_dimensions[col].width = w
    
    wb.save(filepath)
    set_old_timestamps(filepath)
    print(f"  ✅ Created: Q4_Financial_Report.xlsx")
    return filepath


def create_ssh_keys_folder(folder):
    """Realistic SSH key files"""
    ssh_folder = os.path.join(folder, ".ssh")
    os.makedirs(ssh_folder, exist_ok=True)
    
    # Private key (fake but realistic format)
    private_key_path = os.path.join(ssh_folder, "id_rsa")
    key_body = "\n".join([
        ''.join(random.choices(string.ascii_letters + string.digits + "+/", k=64))
        for _ in range(27)
    ])
    
    private_key_content = f"""-----BEGIN OPENSSH PRIVATE KEY-----
b3BlbnNzaC1rZXktdjEAAAAA{''.join(random.choices(string.ascii_lowercase, k=8))}
AAAAB3Nza{''.join(random.choices(string.ascii_letters+string.digits, k=20))}AAAAB
{key_body}
{''.join(random.choices(string.ascii_letters + string.digits + "+/", k=40))}=
-----END OPENSSH PRIVATE KEY-----"""
    
    with open(private_key_path, "w", encoding="utf-8") as f:
        f.write(private_key_content)
    os.chmod(private_key_path, 0o600)
    
    # Public key
    pub_key_path = os.path.join(ssh_folder, "id_rsa.pub")
    username = rnd_username()
    pub_body = ''.join(random.choices(string.ascii_letters + string.digits + "+/", k=372)) + "=="
    
    with open(pub_key_path, "w", encoding="utf-8") as f:
        f.write(f"ssh-rsa {pub_body} {rnd_email(username)}")
    
    # Known hosts
    known_hosts_path = os.path.join(ssh_folder, "known_hosts")
    with open(known_hosts_path, "w", encoding="utf-8") as f:
        for _ in range(5):
            ip = rnd_ip()
            key = ''.join(random.choices(string.ascii_letters + string.digits + "+/", k=100))
            f.write(f"{ip} ssh-rsa {key}==\n")
    
    set_old_timestamps(private_key_path, days_old=random.randint(100, 500))
    set_old_timestamps(pub_key_path)
    set_old_timestamps(known_hosts_path)
    
    print(f"  ✅ Created: .ssh/id_rsa (private key + public key + known_hosts)")
    return ssh_folder


def create_env_file(folder):
    """Realistic .env configuration file"""
    filepath = os.path.join(folder, ".env")
    company = random.choice(COMPANIES).upper().replace(" ", "_")
    
    content = f"""# {random.choice(COMPANIES)} - Production Environment Config
# DO NOT COMMIT TO VERSION CONTROL
# Last updated: {rnd_date(0)}

# ─── APP CONFIG ───────────────────────────────
APP_ENV=production
APP_PORT=8080
APP_SECRET_KEY={rnd_sha256()}
APP_DEBUG=false
APP_URL=https://app.{company.lower().replace('_','')}.com

# ─── DATABASE ─────────────────────────────────
DB_HOST=db-prod-master.internal
DB_PORT=5432
DB_NAME=production
DB_USER=app_user
DB_PASSWORD={rnd_password(18)}
DB_SSL=true
DB_POOL_SIZE=20

# ─── REDIS ────────────────────────────────────
REDIS_HOST=cache.internal
REDIS_PORT=6379
REDIS_PASSWORD={rnd_password(20)}

# ─── AWS ──────────────────────────────────────
AWS_ACCESS_KEY_ID=AKIA{rnd_sha1()[:16].upper()}
AWS_SECRET_ACCESS_KEY={rnd_sha256()[:40]}
AWS_REGION={random.choice(AWS_REGIONS)}
AWS_S3_BUCKET={company.lower().replace('_','-')}-prod-assets
AWS_CLOUDFRONT_ID={rnd_sha1()[:14].upper()}

# ─── EMAIL ────────────────────────────────────
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=SG.{rnd_sha1()[:22]}.{rnd_sha1()[:43]}
MAIL_FROM=noreply@{company.lower().replace('_','')}.com

# ─── PAYMENTS ─────────────────────────────────
STRIPE_PUBLIC_KEY=pk_live_{rnd_sha1()[:24]}
STRIPE_SECRET_KEY=sk_live_{rnd_sha256()[:32]}
STRIPE_WEBHOOK_SECRET=whsec_{rnd_sha1()[:32]}

# ─── OAUTH ────────────────────────────────────
GOOGLE_CLIENT_ID={rnd_sha256()[:40]}.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET={rnd_sha1()[:24]}
GITHUB_CLIENT_ID={rnd_sha1()[:20]}
GITHUB_CLIENT_SECRET={rnd_sha256()[:40]}

# ─── MONITORING ───────────────────────────────
SENTRY_DSN=https://{rnd_sha1()[:32]}@sentry.io/{random.randint(1000000,9999999)}
DATADOG_API_KEY={rnd_sha256()[:32]}
LOG_LEVEL=error
"""
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    
    set_old_timestamps(filepath)
    print(f"  ✅ Created: .env")
    return filepath


def create_employee_data_pdf(folder):
    """Realistic employee records PDF"""
    filepath = os.path.join(folder, "employee_records_2025.pdf")
    doc = SimpleDocTemplate(filepath, pagesize=letter,
                            rightMargin=0.75*inch, leftMargin=0.75*inch,
                            topMargin=0.75*inch, bottomMargin=0.75*inch)
    
    styles = getSampleStyleSheet()
    
    title_style    = ParagraphStyle('Title', fontSize=18, fontName='Helvetica-Bold',
                                    spaceAfter=4, alignment=TA_CENTER, textColor=colors.HexColor("#1F4E79"))
    subtitle_style = ParagraphStyle('Sub', fontSize=10, fontName='Helvetica',
                                    spaceAfter=16, alignment=TA_CENTER, textColor=colors.grey)
    section_style  = ParagraphStyle('Section', fontSize=12, fontName='Helvetica-Bold',
                                    spaceAfter=8, spaceBefore=16, textColor=colors.HexColor("#2E75B6"))
    normal_style   = ParagraphStyle('Normal', fontSize=9, fontName='Helvetica',
                                    spaceAfter=4, leading=14)
    
    elements = []
    company = random.choice(COMPANIES)
    
    elements.append(Paragraph(f"EMPLOYEE RECORDS - CONFIDENTIAL", title_style))
    elements.append(Paragraph(f"{company}  ·  Human Resources Department  ·  {datetime.date.today().year}", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1F4E79")))
    elements.append(Spacer(1, 12))
    
    elements.append(Paragraph("CLASSIFICATION: STRICTLY CONFIDENTIAL", 
                               ParagraphStyle('warn', fontSize=9, fontName='Helvetica-Bold',
                                              textColor=colors.red, alignment=TA_CENTER)))
    elements.append(Paragraph("This document contains sensitive personal information. Unauthorized access is prohibited.",
                               ParagraphStyle('warn2', fontSize=8, fontName='Helvetica',
                                              textColor=colors.grey, alignment=TA_CENTER, spaceAfter=16)))
    
    header_style = [
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1F4E79")),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0,0), (-1,-1), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#EBF3FB")]),
        ('GRID',       (0,0), (-1,-1), 0.5, colors.HexColor("#CCCCCC")),
        ('PADDING',    (0,0), (-1,-1), 4),
        ('ALIGN',      (0,0), (-1,-1), 'CENTER'),
        ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
    ]
    
    elements.append(Paragraph("Employee Directory", section_style))
    
    table_data = [["ID", "Full Name", "Email", "Department", "Role", "Phone", "Start Date"]]
    for i in range(1, 31):
        name = rnd_name()
        table_data.append([
            f"EMP-{1000+i}",
            name,
            rnd_email(rnd_username()),
            random.choice(DEPARTMENTS),
            random.choice(["Manager", "Senior", "Junior", "Lead", "Director", "VP"]),
            rnd_phone(),
            rnd_date(4)
        ])
    
    t = Table(table_data, colWidths=[0.7*inch, 1.3*inch, 1.8*inch, 0.9*inch, 0.9*inch, 1.2*inch, 0.8*inch])
    t.setStyle(TableStyle(header_style))
    elements.append(t)
    elements.append(Spacer(1, 20))
    
    elements.append(Paragraph("Emergency Contacts", section_style))
    
    ec_data = [["Employee", "Contact Name", "Relationship", "Phone", "Email"]]
    for i in range(1, 16):
        ec_data.append([
            rnd_name(), rnd_name(),
            random.choice(["Spouse", "Parent", "Sibling", "Partner", "Friend"]),
            rnd_phone(), rnd_email()
        ])
    
    t2 = Table(ec_data, colWidths=[1.5*inch, 1.5*inch, 1*inch, 1.3*inch, 1.9*inch])
    t2.setStyle(TableStyle(header_style))
    elements.append(t2)
    elements.append(Spacer(1, 20))
    
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    elements.append(Paragraph(
        f"Document generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}  ·  "
        f"HR System v4.2  ·  {company} - Internal Use Only",
        ParagraphStyle('footer', fontSize=7, fontName='Helvetica', textColor=colors.grey, alignment=TA_CENTER, spaceBefore=8)
    ))
    
    doc.build(elements)
    set_old_timestamps(filepath, days_old=random.randint(60, 400))
    print(f"  ✅ Created: employee_records_2025.pdf")
    return filepath


def create_network_config_txt(folder):
    """Realistic network/infrastructure config"""
    filepath = os.path.join(folder, "network_config.txt")
    company = random.choice(COMPANIES)
    
    content = f"""NETWORK CONFIGURATION - {company.upper()}
Infrastructure Team | Confidential
Last Reviewed: {rnd_date(0)}
{"=" * 60}

>>> FIREWALL RULES (pfSense) <<<

Rule 01: ALLOW TCP 0.0.0.0/0 → WAN:443
Rule 02: ALLOW TCP 0.0.0.0/0 → WAN:80
Rule 03: BLOCK ALL → DMZ:22 (SSH blocked external)
Rule 04: ALLOW TCP 10.0.0.0/8 → DMZ:22 (SSH internal only)
Rule 05: ALLOW UDP 0.0.0.0/0 → WAN:1194 (VPN)
Rule 06: BLOCK ALL → MANAGEMENT_NET (default deny)

>>> SERVER INVENTORY <<<

"""
    
    server_roles = [
        ("prod-web-01", "Web Server",    "nginx/1.24"),
        ("prod-web-02", "Web Server",    "nginx/1.24"),
        ("prod-app-01", "App Server",    "Node.js 20.x"),
        ("prod-app-02", "App Server",    "Node.js 20.x"),
        ("prod-db-01",  "DB Primary",    "PostgreSQL 16"),
        ("prod-db-02",  "DB Replica",    "PostgreSQL 16"),
        ("prod-cache",  "Cache Server",  "Redis 7.x"),
        ("prod-lb",     "Load Balancer", "HAProxy 2.8"),
        ("mgmt-bastion","Bastion Host",  "OpenSSH 9.x"),
        ("monitoring",  "Monitoring",    "Grafana/Prometheus")
    ]
    
    for name, role, software in server_roles:
        content += f"Hostname: {name}\n"
        content += f"IP (Internal): {rnd_ip()}\n"
        content += f"Role: {role}\n"
        content += f"OS: Ubuntu 22.04 LTS\n"
        content += f"Software: {software}\n"
        content += f"Root Password: {rnd_password(16)}\n"
        content += f"SSH Key: /etc/ssh/keys/{name}_id_rsa\n"
        content += "-" * 40 + "\n"
    
    content += f"""
>>> VPN CREDENTIALS <<<

VPN Server: vpn.{company.lower().replace(' ','')}.com:1194
Protocol: OpenVPN / WireGuard
CA Certificate: /etc/vpn/ca.crt

Admin Account:
  Username: vpn_admin
  Password: {rnd_password(18)}
  
User Accounts:
"""
    for _ in range(5):
        uname = rnd_username()
        content += f"  {uname} : {rnd_password(12)}\n"
    
    content += f"""
>>> DATABASE ACCESS <<<

Production PostgreSQL:
  Host: 10.0.1.50:5432
  Admin: postgres / {rnd_password(16)}
  App User: app_prod / {rnd_password(14)}
  
Staging PostgreSQL:
  Host: 10.0.2.50:5432
  Admin: postgres / {rnd_password(14)}

>>> MONITORING <<<

Grafana: http://monitoring.internal:3000
  admin / {rnd_password(12)}
  
Prometheus: http://monitoring.internal:9090
  (no auth - firewall restricted)
  
Alert Email: devops@{company.lower().replace(' ','')}.com
PagerDuty Key: {rnd_sha1()[:32]}
"""
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    
    set_old_timestamps(filepath)
    print(f"  ✅ Created: network_config.txt")
    return filepath


# ─────────────────────────────────────────
#   MAIN: CREATE ALL DECOYS
# ─────────────────────────────────────────

def create_all_decoys(output_folder="./fake_files"):
    """Create ALL honeytoken files"""
    
    os.makedirs(output_folder, exist_ok=True)
    
    print("\n" + "=" * 60)
    print("🎭 ULTIMATE HONEYTOKEN FILE GENERATOR")
    print("=" * 60)
    print(f"📂 Output folder: {output_folder}")
    print("Creating realistic decoy files...\n")
    
    files_created = []
    
    print("📝 TEXT FILES:")
    files_created.append(create_passwords_txt(output_folder))
    files_created.append(create_network_config_txt(output_folder))
    files_created.append(create_env_file(output_folder))
    
    print("\n🔑 KEY FILES:")
    files_created.append(create_api_keys_json(output_folder))
    files_created.append(create_ssh_keys_folder(output_folder))
    
    print("\n📊 DATA FILES:")
    files_created.append(create_customer_data_csv(output_folder))
    
    print("\n📈 SPREADSHEETS:")
    files_created.append(create_financial_data_xlsx(output_folder))
    
    print("\n📄 PDF DOCUMENTS:")
    files_created.append(create_employee_data_pdf(output_folder))
    
    print("\n" + "=" * 60)
    print(f"🎉 Done! Created {len(files_created)} honeytoken files/folders")
    print("=" * 60)
    print("\n📁 Files created:")
    print("  passwords.txt              ← Fake system & user passwords")
    print("  api_keys.json              ← Fake API keys & secrets")
    print("  .env                       ← Fake environment config")
    print("  customer_database.csv      ← 150 fake customer records")
    print("  Q4_Financial_Report.xlsx   ← Fake financial data (3 sheets)")
    print("  employee_records_2025.pdf  ← Fake employee directory")
    print("  network_config.txt         ← Fake server & VPN credentials")
    print("  .ssh/id_rsa               ← Fake SSH private key")
    print("  .ssh/id_rsa.pub           ← Fake SSH public key")
    print("  .ssh/known_hosts          ← Fake known hosts")
    print("\n💡 All files have realistic content AND aged timestamps")
    print("💡 Run monitor_complete.py to start watching them!\n")

if __name__ == "__main__":
    create_all_decoys()
