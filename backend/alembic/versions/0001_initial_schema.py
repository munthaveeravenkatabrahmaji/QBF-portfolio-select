"""initial_schema

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2026-10-02 10:40:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Tables are auto-generated via Base.metadata.create_all(bind=engine)
    pass

def downgrade():
    pass
