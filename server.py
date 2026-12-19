#!/usr/bin/env python3
"""
SecureBank Vulnerable Lab Server — Enhanced Banking System with Admin/Client Features
INTENTIONAL VULNERABILITIES ADDED FOR BAC TESTING
"""

import http.server
import urllib.parse
import json
import os
import time
import hashlib
import random
import string
import uuid
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler

# ============ DATABASE STRUCTURES ============

# User accounts: username -> {password, role, fullname, email, account_number, balance, status}
USERS = {
    "admin": {
        "password": "password123",
        "role": "admin",
        "fullname": "System Administrator",
        "email": "admin@securebank.com",
        "account_number": "ACC000001",
        "balance": 100000.00,
        "status": "active",
        "created_at": "2024-01-01"
    },
    "user1": {
        "password": "letmein",
        "role": "client",
        "fullname": "Demo User One",
        "email": "user1@example.com",
        "account_number": "ACC000002",
        "balance": 12430.50,
        "status": "active",
        "created_at": "2024-01-15"
    },
    "user2": {
        "password": "qwerty",
        "role": "client",
        "fullname": "Demo User Two",
        "email": "user2@example.com",
        "account_number": "ACC000003",
        "balance": 8750.25,
        "status": "active",
        "created_at": "2024-02-01"
    },
    "user3": {
        "password": "123456",
        "role": "client",
        "fullname": "Demo User Three",
        "email": "user3@example.com",
        "account_number": "ACC000004",
        "balance": 5200.00,
        "status": "active",
        "created_at": "2024-02-15"
    },
    "user4": {
        "password": "sunshine",
        "role": "client",
        "fullname": "Demo User Four",
        "email": "user4@example.com",
        "account_number": "ACC000005",
        "balance": 18900.75,
        "status": "active",
        "created_at": "2024-03-01"
    },
    "manager": {
        "password": "P@ssw0rd1",
        "role": "client",
        "fullname": "Demo Manager",
        "email": "manager@example.com",
        "account_number": "ACC000006",
        "balance": 34200.00,
        "status": "active",
        "created_at": "2024-03-15"
    }
}

# Transaction records
TRANSACTIONS = []
# Payment records (bills, fees, etc.)
PAYMENTS = []
# Support tickets
SUPPORT_TICKETS = []
# Account closure requests
CLOSURE_REQUESTS = []

# Transaction ID counter
TRANSACTION_ID = 1000

# MD5 hash store (for demo)
HASHES = {user: hashlib.md5(USERS[user]["password"].encode()).hexdigest() for user in USERS}

SESSIONS = {}
ATTEMPT_LOG = []

PORT = 5000

# ============ HELPER FUNCTIONS ============

def generate_account_number():
    return f"ACC{str(uuid.uuid4())[:8].upper()}"

def log_transaction(sender, receiver, amount, type, description, status="completed"):
    global TRANSACTION_ID
    TRANSACTION_ID += 1
    transaction = {
        "id": TRANSACTION_ID,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sender": sender,
        "receiver": receiver,
        "amount": float(amount),
        "type": type,
        "description": description,
        "status": status
    }
    TRANSACTIONS.append(transaction)
    return transaction

def log_payment(username, payment_type, amount, description, status="pending"):
    payment = {
        "id": len(PAYMENTS) + 1,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "username": username,
        "type": payment_type,
        "amount": float(amount),
        "description": description,
        "status": status,
        "bank_charge": round(float(amount) * 0.01, 2) if payment_type != "deposit" else 0
    }
    PAYMENTS.append(payment)
    return payment

def load_html(filename):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    with open(path, encoding="utf-8") as f:
        return f.read()

def make_session(username):
    token = "".join(random.choices(string.ascii_letters + string.digits, k=32))
    SESSIONS[token] = username
    return token

# Load HTML templates
HTML_LOGIN = load_html("login.html")
HTML_REGISTER = load_html("register.html")
HTML_404 = load_html("404.html")
HTML_ATTACKS = load_html("attacks.html")
HTML_HASHES = load_html("hashes.html")


class VulnerableHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        ts = time.strftime("%H:%M:%S")
        print(f"  [{ts}] {self.address_string()} -- {format % args}")

    def send_html(self, html, code=200):
        encoded = html.encode()
        try:
            self.send_response(code)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)
        except ConnectionAbortedError:
            print("[!] Client disconnected before response completed")
        except BrokenPipeError:
            print("[!] Broken pipe - browser closed connection")

    def send_json(self, obj, code=200):
        body = json.dumps(obj, indent=2).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        except ConnectionAbortedError:
            print("[!] Client disconnected before response completed")
        except BrokenPipeError:
            print("[!] Broken pipe - browser closed connection")

    def send_redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.end_headers()

    def get_session_user(self):
        cookie = self.headers.get("Cookie", "")
        for part in cookie.split(";"):
            part = part.strip()
            if part.startswith("session="):
                token = part[8:]
                return SESSIONS.get(token)
        return None

    def read_body_params(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        return dict(urllib.parse.parse_qsl(body))

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except Exception:
            return dict(urllib.parse.parse_qsl(raw.decode("utf-8", errors="replace")))

    def render_dashboard(self, username):
        user = USERS.get(username, {})
        role = user.get("role", "client")
        
        if role == "admin":
            return self.render_admin_dashboard(username)
        else:
            return self.render_client_dashboard(username)

    def render_admin_dashboard(self, username):
        html = load_html("admin_dashboard.html")
        
        # Build accounts table
        accounts_rows = ""
        for acc_user, acc_data in USERS.items():
            accounts_rows += f"""
            <tr>
                <td>{acc_user}</td>
                <td>{acc_data['fullname']}</td>
                <td>{acc_data['account_number']}</td>
                <td>£{acc_data['balance']:,.2f}</td>
                <td><span class="status-badge status-{acc_data['status']}">{acc_data['status']}</span></td>
                <td>
                    <button class="btn-small btn-edit" onclick="openEditModal('{acc_user}')">Edit</button>
                    <button class="btn-small btn-delete" onclick="deleteAccount('{acc_user}')">Delete</button>
                </td>
            </tr>
            """
        
        html = html.replace("{{ACCOUNTS_TABLE}}", accounts_rows)
        html = html.replace("{{USERNAME}}", username)
        
        # Build transactions table
        trans_rows = ""
        for t in TRANSACTIONS[-20:]:
            trans_rows += f"""
            <tr>
                <td>{t['timestamp']}</td>
                <td>{t['sender']}</td>
                <td>{t['receiver']}</td>
                <td>£{t['amount']:,.2f}</td>
                <td>{t['type']}</td>
                <td><span class="status-badge status-{t['status']}">{t['status']}</span></td>
            </tr>
            """
        html = html.replace("{{TRANSACTIONS_TABLE}}", trans_rows)
        
        # Build payments table
        pay_rows = ""
        for p in PAYMENTS[-20:]:
            pay_rows += f"""
            <tr>
                <td>{p['timestamp']}</td>
                <td>{p['username']}</td>
                <td>{p['type']}</td>
                <td>£{p['amount']:,.2f}</td>
                <td>£{p['bank_charge']:,.2f}</td>
                <td>{p['description'][:30]}</td>
                <td><span class="status-badge status-{p['status']}">{p['status']}</span></td>
            </tr>
            """
        html = html.replace("{{PAYMENTS_TABLE}}", pay_rows)
        
        # Stats
        total_balance = sum(u['balance'] for u in USERS.values())
        active_accounts = sum(1 for u in USERS.values() if u['status'] == 'active')
        total_transactions = len(TRANSACTIONS)
        html = html.replace("{{TOTAL_BALANCE}}", f"£{total_balance:,.2f}")
        html = html.replace("{{ACTIVE_ACCOUNTS}}", str(active_accounts))
        html = html.replace("{{TOTAL_TRANSACTIONS}}", str(total_transactions))
        
        return html

    def render_client_dashboard(self, username):
        html = load_html("client_dashboard.html")
        user = USERS.get(username, {})
        
        html = html.replace("{{USERNAME}}", username)
        html = html.replace("{{FULLNAME}}", user.get('fullname', username))
        html = html.replace("{{ACCOUNT_NUMBER}}", user.get('account_number', 'N/A'))
        html = html.replace("{{BALANCE}}", f"{user.get('balance', 0):,.2f}")
        html = html.replace("{{EMAIL}}", user.get('email', ''))
        
        # Transactions
        user_transactions = [t for t in TRANSACTIONS if t['sender'] == username or t['receiver'] == username]
        trans_rows = ""
        for t in user_transactions[-10:]:
            direction = "outgoing" if t['sender'] == username else "incoming"
            amount_class = "neg" if direction == "outgoing" else "pos"
            amount_sign = "-" if direction == "outgoing" else "+"
            trans_rows += f"""
            <tr>
                <td>{t['timestamp']}</td>
                <td>{t['sender'] if direction == 'outgoing' else t['receiver']}</td>
                <td>{t['description']}</td>
                <td class="td-amount {amount_class}">{amount_sign}£{t['amount']:,.2f}</td>
                <td><span class="td-badge badge-{t['status']}">{t['status']}</span></td>
            </tr>
            """
        html = html.replace("{{USER_TRANSACTIONS}}", trans_rows or '<tr><td colspan="5" style="text-align:center">No transactions yet</td></tr>')
        
        # Payments
        user_payments = [p for p in PAYMENTS if p['username'] == username]
        pay_rows = ""
        for p in user_payments[-10:]:
            pay_rows += f"""
            <tr>
                <td>{p['timestamp']}</td>
                <td>{p['type']}</td>
                <td>£{p['amount']:,.2f}</td>
                <td>£{p['bank_charge']:,.2f}</td>
                <td>{p['description'][:30]}</td>
                <td><span class="td-badge badge-{p['status']}">{p['status']}</span></td>
            </tr>
            """
        html = html.replace("{{USER_PAYMENTS}}", pay_rows or '<tr><td colspan="6" style="text-align:center">No payments yet</td></tr>')
        
        return html

    def do_GET(self):
        path = self.path.split("?")[0]

        if path in ("/", "/login"):
            self.send_html(HTML_LOGIN)

        elif path == "/register":
            self.send_html(HTML_REGISTER)

        elif path == "/dashboard":
            user = self.get_session_user()
            if not user:
                self.send_redirect("/login")
                return
            self.send_html(self.render_dashboard(user))

        elif path == "/logout":
            cookie = self.headers.get("Cookie", "")
            for part in cookie.split(";"):
                part = part.strip()
                if part.startswith("session="):
                    SESSIONS.pop(part[8:], None)
            self.send_redirect("/login")

        elif path == "/attacks":
            self.send_html(HTML_ATTACKS)

        elif path == "/hashes":
            rows = "".join(
                f'<tr><td class="mono">{u}</td><td class="mono hash">{h}</td><td class="mono muted">MD5 (no salt)</td></tr>'
                for u, h in HASHES.items()
            )
            page = HTML_HASHES.replace("{{HASH_TABLE}}", rows)
            self.send_html(page)

        elif path == "/api/support-tickets":
            user = self.get_session_user()
            if not user:
                self.send_json({"error": "Not authenticated"}, 401)
                return
            user_tickets = [t for t in SUPPORT_TICKETS if t['username'] == user]
            self.send_json({"tickets": user_tickets})

        # API endpoints
        elif path == "/api/users":
            self.send_json({"users": list(USERS.keys()), "count": len(USERS)})

        elif path == "/api/hashes":
            self.send_json({"hashes": HASHES})

        elif path == "/api/breach-list":
            self.send_json({"pairs": [{"username": u, "password": USERS[u]["password"]} for u in list(USERS.keys())[:10]]})

        elif path == "/api/log":
            self.send_json({
                "login_attempts": ATTEMPT_LOG[-100:],
                "total_login_attempts": len(ATTEMPT_LOG),
            })

        elif path == "/api/docs":
            self.send_json({
                "lab": "SecureBank - Enhanced Banking System (VULNERABLE EDITION)",
                "endpoints": {
                    "GET /dashboard": "User dashboard (role-based)",
                    "POST /api/transfer": "Transfer money",
                    "POST /api/make-payment": "Make a payment",
                    "POST /api/update-balance": "Admin: Update account balance",
                    "POST /api/add-account": "Admin: Add new account",
                    "POST /api/delete-account": "Admin: Delete account",
                    "POST /api/deactivate-account": "Client: Deactivate account",
                    "POST /api/support-ticket": "Client: Create support ticket",
                }
            })

        else:
            self.send_html(HTML_404, 404)

    def do_POST(self):
        path = self.path.split("?")[0]
        user = self.get_session_user()
        user_data = USERS.get(user) if user else None

        # Login
        if path == "/login":
            params = self.read_body_params()
            username = params.get("username", "").strip()
            password = params.get("password", "")
            ip = self.client_address[0]

            ATTEMPT_LOG.append({"time": time.strftime("%H:%M:%S"), "ip": ip, "username": username})

            if username not in USERS or USERS[username]["password"] != password:
                html = HTML_LOGIN.replace(
                    "<!--ERROR-->",
                    '<div class="alert alert-error">Invalid username or password.</div>'
                )
                self.send_html(html)
                return

            token = make_session(username)
            self.send_response(302)
            self.send_header("Location", "/dashboard")
            self.send_header("Set-Cookie", f"session={token}; Path=/")
            self.end_headers()

        # ============ VULNERABLE: Transfer money with IDOR ============
        # BROKEN ACCESS CONTROL VULNERABILITY #1:
        # Allows attacker to specify 'from' parameter to steal from any account
        elif path == "/api/transfer":
            if not user or not user_data or user_data.get("status") != "active":
                self.send_json({"error": "Not authenticated or account inactive"}, 401)
                return

            body = self.read_json()
            
            # VULNERABILITY: Accepts 'from' or 'from_username' parameter
            # NO AUTHORIZATION CHECK - can transfer from ANY user!
            from_username = user 
            to_username = body.get("to") or body.get("to_username")
            amount = float(body.get("amount", 0))
            description = body.get("description", "Transfer")

            # Validate inputs
            if not to_username:
                self.send_json({"error": "Recipient required"}, 400)
                return
            if to_username not in USERS:
                self.send_json({"error": "Recipient not found"}, 400)
                return
            if from_username not in USERS:
                self.send_json({"error": "Sender not found"}, 400)
                return
            if amount <= 0:
                self.send_json({"error": "Invalid amount"}, 400)
                return
            
            # VULNERABILITY: No check that from_username == logged in user!
            # This allows transferring from ANY account
            if USERS[from_username]["balance"] < amount:
                self.send_json({"error": "Insufficient funds"}, 400)
                return

            # Process transfer
            USERS[from_username]["balance"] -= amount
            USERS[to_username]["balance"] += amount
            
            log_transaction(from_username, to_username, amount, "transfer", description)
            
            self.send_json({
                "success": True,
                "message": f"Transferred £{amount:,.2f} from {from_username} to {to_username}",
                "new_balance": USERS[from_username]["balance"]
            })

        # ============ VULNERABLE: Make payment with IDOR ============
        # BROKEN ACCESS CONTROL VULNERABILITY #2:
        # Allows attacker to specify 'username' parameter to pay from any account
        elif path == "/api/make-payment":
            if not user or not user_data or user_data.get("status") != "active":
                self.send_json({"error": "Not authenticated or account inactive"}, 401)
                return

            body = self.read_json()
            
            # VULNERABILITY: Accepts 'username' parameter to specify payer
            # NO AUTHORIZATION CHECK - can pay from ANY user!
            target_user = body.get("username") or user
            payment_type = body.get("type")
            amount = float(body.get("amount", 0))
            description = body.get("description", "")

            valid_types = ["bill", "subscription", "loan", "credit_card", "other"]
            if payment_type not in valid_types:
                self.send_json({"error": "Invalid payment type"}, 400)
                return
            if amount <= 0:
                self.send_json({"error": "Invalid amount"}, 400)
                return
            if target_user not in USERS:
                self.send_json({"error": "User not found"}, 400)
                return

            # Calculate bank charge (1% of payment)
            bank_charge = round(amount * 0.01, 2)
            total_deduct = amount + bank_charge

            # VULNERABILITY: Using target_user instead of logged in user
            if USERS[target_user]["balance"] < total_deduct:
                self.send_json({"error": f"Insufficient funds. Need £{total_deduct:,.2f} (includes £{bank_charge:,.2f} bank charge)"}, 400)
                return

            # Process payment from target_user (not logged in user!)
            USERS[target_user]["balance"] -= total_deduct
            payment = log_payment(target_user, payment_type, amount, description, "completed")
            
            # Log the bank charge as a separate transaction
            log_transaction(target_user, "BANK", bank_charge, "fee", f"Bank charge for {payment_type} payment")
            log_transaction(target_user, payment_type.upper(), amount, "payment", description)

            self.send_json({
                "success": True,
                "message": f"Payment of £{amount:,.2f} processed from {target_user}. Bank charge: £{bank_charge:,.2f}",
                "new_balance": USERS[target_user]["balance"],
                "bank_charge": bank_charge
            })

        # ============ VULNERABLE: Add account (No admin check) ============
        # BROKEN ACCESS CONTROL VULNERABILITY #3:
        # Anyone can add accounts, including admin accounts!
        elif path == "/api/add-account":
            # VULNERABILITY: Admin check REMOVED!
            # Anyone can access this endpoint
            # if not user or USERS.get(user, {}).get("role") != "admin":
            #     self.send_json({"error": "Admin access required"}, 403)
            #     return

            body = self.read_json()
            new_username = body.get("username")
            password = body.get("password")
            fullname = body.get("fullname")
            email = body.get("email")
            initial_balance = float(body.get("initial_balance", 0))
            
            # VULNERABILITY: Allows setting custom role (can become admin!)
            role = body.get("role", "client")

            if not new_username or not password or not fullname:
                self.send_json({"error": "Username, password, and fullname required"}, 400)
                return
            if new_username in USERS:
                self.send_json({"error": "Username already exists"}, 400)
                return

            USERS[new_username] = {
                "password": password,
                "role": role,  # VULNERABILITY: Role can be set to 'admin'!
                "fullname": fullname,
                "email": email,
                "account_number": generate_account_number(),
                "balance": initial_balance,
                "status": "active",
                "created_at": datetime.now().strftime("%Y-%m-%d")
            }
            
            # Update hashes
            HASHES[new_username] = hashlib.md5(password.encode()).hexdigest()

            self.send_json({
                "success": True,
                "message": f"Account created for {new_username} with role: {role}",
                "account_number": USERS[new_username]["account_number"],
                "role": role
            })

        # ============ VULNERABLE: Update balance (No admin check) ============
        # BROKEN ACCESS CONTROL VULNERABILITY #4:
        # Anyone can update any account's balance!
        elif path == "/api/update-balance":
            # VULNERABILITY: Admin check REMOVED!
            # Anyone can access this endpoint
            # if not user or USERS.get(user, {}).get("role") != "admin":
            #     self.send_json({"error": "Admin access required"}, 403)
            #     return

            body = self.read_json()
            target_user = body.get("username")
            new_balance = float(body.get("balance", 0))

            if target_user not in USERS:
                self.send_json({"error": "User not found"}, 400)
                return
            if new_balance < 0:
                self.send_json({"error": "Balance cannot be negative"}, 400)
                return

            old_balance = USERS[target_user]["balance"]
            USERS[target_user]["balance"] = new_balance
            
            log_transaction("SYSTEM", target_user, abs(new_balance - old_balance), 
                           "balance_update", f"Balance adjusted from £{old_balance:,.2f} to £{new_balance:,.2f}")

            self.send_json({
                "success": True,
                "message": f"Updated {target_user} balance from £{old_balance:,.2f} to £{new_balance:,.2f}",
                "new_balance": new_balance
            })

        # ============ VULNERABLE: Delete account (No admin check) ============
        # BROKEN ACCESS CONTROL VULNERABILITY #5:
        # Anyone can delete any account!
        elif path == "/api/delete-account":
            # VULNERABILITY: Admin check REMOVED!
            # Anyone can access this endpoint
            # if not user or USERS.get(user, {}).get("role") != "admin":
            #     self.send_json({"error": "Admin access required"}, 403)
            #     return

            body = self.read_json()
            target_user = body.get("username")

            if target_user not in USERS:
                self.send_json({"error": "User not found"}, 400)
                return
            if target_user == "admin":
                self.send_json({"error": "Cannot delete admin account"}, 400)
                return

            deleted_user = USERS.pop(target_user)
            HASHES.pop(target_user, None)
            
            log_transaction("SYSTEM", "DELETED", deleted_user["balance"], "account_closure", 
                           f"Account {target_user} deleted. Final balance: £{deleted_user['balance']:,.2f}")

            self.send_json({
                "success": True,
                "message": f"Account {target_user} deleted successfully"
            })

        # ============ SECURE: Deactivate own account only ============
        elif path == "/api/deactivate-account":
            if not user or not user_data:
                self.send_json({"error": "Not authenticated"}, 401)
                return

            body = self.read_json()
            reason = body.get("reason", "No reason provided")
            
            CLOSURE_REQUESTS.append({
                "username": user,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "reason": reason,
                "status": "pending"
            })
            
            # Deactivate immediately (for demo)
            USERS[user]["status"] = "inactive"
            
            # Clear session
            cookie = self.headers.get("Cookie", "")
            for part in cookie.split(";"):
                part = part.strip()
                if part.startswith("session="):
                    SESSIONS.pop(part[8:], None)

            self.send_json({
                "success": True,
                "message": "Your account has been deactivated. You will be redirected to login."
            })

        # ============ SECURE: Create support ticket ============
        elif path == "/api/support-ticket":
            if not user or not user_data:
                self.send_json({"error": "Not authenticated"}, 401)
                return

            body = self.read_json()
            subject = body.get("subject")
            message = body.get("message")

            if not subject or not message:
                self.send_json({"error": "Subject and message required"}, 400)
                return

            ticket = {
                "id": len(SUPPORT_TICKETS) + 1,
                "username": user,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "subject": subject,
                "message": message,
                "status": "open"
            }
            SUPPORT_TICKETS.append(ticket)

            self.send_json({
                "success": True,
                "message": f"Support ticket #{ticket['id']} created. We'll respond within 24 hours.",
                "ticket_id": ticket['id']
            })

        # ============ VULNERABLE: Update payment status (No admin check) ============
        elif path == "/api/update-payment-status":
            # VULNERABILITY: Admin check REMOVED!
            # Anyone can update payment status
            # if not user or USERS.get(user, {}).get("role") != "admin":
            #     self.send_json({"error": "Admin access required"}, 403)
            #     return

            body = self.read_json()
            payment_id = body.get("payment_id")
            new_status = body.get("status")

            for p in PAYMENTS:
                if p['id'] == payment_id:
                    p['status'] = new_status
                    self.send_json({"success": True, "message": f"Payment #{payment_id} status updated to {new_status}"})
                    return
            
            self.send_json({"error": "Payment not found"}, 404)

        elif path == "/register":
            self.send_redirect("/login")

        else:
            self.send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    print("=" * 70)
    print("  SecureBank Enhanced Banking System - VULNERABLE EDITION")
    print("  INTENTIONAL BROKEN ACCESS CONTROL VULNERABILITIES ADDED")
    print("=" * 70)
    print(f"  Server:       http://localhost:{PORT}")
    print(f"  Login:        http://localhost:{PORT}/login")
    print(f"  Attack Panel: http://localhost:{PORT}/attacks")
    print()
    print(f"  Admin Account:  admin / password123")
    print(f"  Client Accounts: {', '.join([u for u in USERS if u != 'admin'])}")
    print()
    print("  [VULNERABILITIES ADDED]")
    print("  - IDOR: Transfer from any account (specify 'from' parameter)")
    print("  - IDOR: Make payment from any account (specify 'username' parameter)")
    print("  - No admin check for /api/add-account (can create admin accounts)")
    print("  - No admin check for /api/update-balance (anyone can change balances)")
    print("  - No admin check for /api/delete-account (anyone can delete accounts)")
    print("=" * 70)
    
    server = HTTPServer(("0.0.0.0", PORT), VulnerableHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")