"""
QBF Intelligence Platform — Database Seed Script
Populates the database with initial data:
  - Default admin user
  - Solver records
  - Example QBF instances

Run: python scripts/seed_database.py
"""
import sys
import os

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.database import SessionLocal, Base, engine
from app.core.security import hash_password
from app.models import (
    User, Solver, QBFInstance,
    SolverAvailability, DifficultyLevel,
)
import hashlib
import subprocess
import shutil


def sha256_of(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def check_solver(executable):
    if shutil.which(executable) or os.path.isfile(executable):
        return SolverAvailability.AVAILABLE
    return SolverAvailability.NOT_INSTALLED


def seed():
    db = SessionLocal()
    try:
        print("🌱 Seeding database...")

        # ── Admin User ──────────────────────────────────────────────
        if not db.query(User).filter(User.username == 'admin').first():
            admin = User(
                username='admin',
                email='admin@qbf-platform.local',
                hashed_password=hash_password('admin1234'),
                full_name='System Administrator',
                is_active=True,
                is_admin=True,
            )
            db.add(admin)
            print("  ✓ Created admin user (username: admin, password: admin1234)")
        else:
            print("  – Admin user already exists")

        # ── Solver Records ──────────────────────────────────────────
        solvers_to_seed = [
            {
                'name': 'baseline',
                'display_name': 'Baseline (Exhaustive)',
                'version': '1.0.0',
                'availability': SolverAvailability.AVAILABLE,
                'supports_certificates': False,
                'description': 'Pure Python exhaustive QBF solver. Supports up to 30 variables.',
                'website': '',
                'executable_path': 'built-in',
            },
            {
                'name': 'depqbf',
                'display_name': 'DepQBF',
                'version': None,
                'availability': check_solver('depqbf'),
                'supports_certificates': True,
                'description': 'Search-based QBF solver with dependency learning.',
                'website': 'http://lonsing.github.io/depqbf/',
                'executable_path': 'depqbf',
            },
            {
                'name': 'caqe',
                'display_name': 'CAQE',
                'version': None,
                'availability': check_solver('caqe'),
                'supports_certificates': True,
                'description': 'CDCL-based QBF solver with counterexample-guided abstraction refinement.',
                'website': 'https://www.react.uni-saarland.de/tools/caqe/',
                'executable_path': 'caqe',
            },
            {
                'name': 'cadet',
                'display_name': 'CADET',
                'version': None,
                'availability': check_solver('cadet'),
                'supports_certificates': True,
                'description': 'QBF solver optimized for 2QBF instances.',
                'website': 'https://github.com/MarkusRabe/cadet',
                'executable_path': 'cadet',
            },
        ]

        for s_data in solvers_to_seed:
            existing = db.query(Solver).filter(Solver.name == s_data['name']).first()
            if not existing:
                solver = Solver(**s_data)
                db.add(solver)
                print(f"  ✓ Registered solver: {s_data['display_name']} ({s_data['availability'].value})")
            else:
                print(f"  – Solver {s_data['display_name']} already registered")

        # ── Example QBF Instances ───────────────────────────────────
        examples = [
            {
                'qdimacs': 'c Example 1: ∀x₁ ∃x₂ : (x₁ ∨ x₂) ∧ (¬x₁ ∨ ¬x₂)\np cnf 2 2\na 1 0\ne 2 0\n1 2 0\n-1 -2 0\n',
                'source': 'example',
                'expected': '2-QBF, TRUE',
            },
            {
                'qdimacs': 'c Example 2: ∃x ∃y : (x ∨ y)\np cnf 2 1\ne 1 2 0\n1 2 0\n',
                'source': 'example',
                'expected': 'Existential, TRUE',
            },
            {
                'qdimacs': 'c Example 3: ∃x : x ∧ ¬x (UNSAT)\np cnf 1 2\ne 1 0\n1 0\n-1 0\n',
                'source': 'example',
                'expected': 'Existential, FALSE',
            },
        ]

        for ex in examples:
            h = sha256_of(ex['qdimacs'])
            if not db.query(QBFInstance).filter(QBFInstance.qdimacs_hash == h).first():
                inst = QBFInstance(
                    qdimacs_text=ex['qdimacs'],
                    qdimacs_hash=h,
                    is_valid=True,
                    source=ex['source'],
                )
                db.add(inst)
                print(f"  ✓ Added example QBF: {ex['expected']}")

        db.commit()
        print("\n✅ Seeding complete!")
        print("\n📋 Login credentials:")
        print("   Username: admin")
        print("   Password: admin1234")
        print("\n⚠  Change the admin password after first login!")

    except Exception as e:
        print(f"\n❌ Seeding failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == '__main__':
    seed()
