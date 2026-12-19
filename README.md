# SecureBank: Broken Access Control Lab

> **Warning:** this is a deliberately vulnerable web app for security training. Run it only on your own machine or an isolated lab network. Every account, password and balance in it is fake.

SecureBank is a small banking web app (admin and client dashboards, transfers, payments) written as a single Python standard-library server. It was used to study **Broken Access Control (OWASP A01:2021)**.

## What the project covers

- Threat-modelled the app against the Lockheed Martin Cyber Kill Chain.
- Demonstrated six privilege escalation attacks with Kali Linux and Burp Suite Community Edition, including:
  - IDOR on the transfer and payment endpoints (acting on another user's account)
  - vertical privilege escalation to admin-only actions
  - mass-assignment role injection when creating accounts
- Designed code-level fixes: server-side session validation, role-based access control and input allow-lists.

## Run it

```
python server.py
```

Then open http://localhost:5000 (the console prints the port and the demo accounts).

## Files

```
server.py               HTTP server, fake data store and the vulnerable API
login.html register.html
client_dashboard.html admin_dashboard.html
attacks.html            walkthrough of the attacks
hashes.html             weak MD5 password hash demo
```

Built by [Abinesh Karki](https://abineshkarki.com.np/) for the CC5009NI Cyber Security in Computing module.
