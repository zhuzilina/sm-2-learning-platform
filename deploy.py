#!/usr/bin/env python3
"""SM-2 Study Platform - Deployment Script

Usage:
    python deploy.py              # Interactive setup with password
    python deploy.py --reset      # Reset password
    python deploy.py --check      # Check deployment status
"""
import os
import sys
import secrets
import getpass

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(PROJECT_ROOT, ".env")
AUTH_FILE = os.path.join(PROJECT_ROOT, ".password_hash")


def ensure_secret_key():
    """Ensure SECRET_KEY exists in .env"""
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as f:
            for line in f:
                if line.startswith("SECRET_KEY="):
                    return
    key = secrets.token_hex(32)
    with open(ENV_FILE, "a", encoding="utf-8") as f:
        f.write(f"\nSECRET_KEY={key}\n")
    print("[OK] SECRET_KEY generated")


def set_password(password: str):
    """Hash password and write to file"""
    try:
        from werkzeug.security import generate_password_hash
    except ImportError:
        print("[X] Install dependencies first: pip install -r requirements.txt")
        sys.exit(1)

    pwhash = generate_password_hash(password)
    with open(AUTH_FILE, "w", encoding="utf-8") as f:
        f.write(pwhash)
    os.chmod(AUTH_FILE, 0o600)
    print("[OK] Password hash written to .password_hash")


def check_status():
    """Check deployment status"""
    ok = True

    if os.path.exists(AUTH_FILE):
        with open(AUTH_FILE) as f:
            h = f.read().strip()
        print(f"[OK]  Password set (hash prefix: {h[:8]}...)")
    else:
        print("[!!] Password not set")
        ok = False

    if os.path.exists(ENV_FILE):
        print("[OK]  Config file exists")
    else:
        print("[!!] Config file missing (defaults will be used)")
        ok = False

    db_path = os.path.join(PROJECT_ROOT, "instance", "study.db")
    if os.path.exists(db_path):
        size = os.path.getsize(db_path)
        print(f"[OK]  Database exists ({size // 1024}KB)")
    else:
        print("[..] Database will be created on first start")

    return ok


def interactive_setup():
    """Interactive password setup"""
    print("=" * 50)
    print("  SM-2 Study Platform - Setup")
    print("=" * 50)

    while True:
        pw = getpass.getpass("Set password: ")
        if len(pw) < 4:
            print("[X] Password must be at least 4 characters")
            continue
        pw2 = getpass.getpass("Confirm password: ")
        if pw != pw2:
            print("[X] Passwords do not match")
            continue
        break

    set_password(pw)
    ensure_secret_key()
    print()
    print("[OK] Setup complete! Start the server:")
    print("   python app.py")
    print("   or docker-compose up -d")


if __name__ == "__main__":
    if "--check" in sys.argv:
        ok = check_status()
        sys.exit(0 if ok else 1)
    elif "--reset" in sys.argv:
        interactive_setup()
    else:
        if os.path.exists(AUTH_FILE) and "--force" not in sys.argv:
            print("[!] Password already set. Use: python deploy.py --reset")
            sys.exit(0)
        interactive_setup()
