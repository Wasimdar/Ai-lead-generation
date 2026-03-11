#!/usr/bin/env python3
"""
Simple migration script to add CRM fields to user_settings table.
Run: python3 run_migration.py
"""

import os
import sys

# Add the backend directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from sqlalchemy import create_engine, text
    from app.config import settings
except ImportError as e:
    print(f"ERROR: Could not import required modules: {e}")
    print("Make sure you're in the backend directory and have activated your virtual environment.")
    sys.exit(1)

def migrate():
    """Add CRM fields to user_settings table."""
    if not settings.database_url:
        print("ERROR: DATABASE_URL environment variable is required.")
        sys.exit(1)
    
    print(f"Connecting to database...")
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    
    print("Starting migration: Adding CRM fields to user_settings table...")
    
    try:
        with engine.connect() as conn:
            with conn.begin():
                # Add crm_type column
                print("  Adding crm_type column...")
                conn.execute(text("ALTER TABLE user_settings ADD COLUMN IF NOT EXISTS crm_type VARCHAR"))
                print("  ✓ crm_type column added")
                
                # Add crm_api_key column
                print("  Adding crm_api_key column...")
                conn.execute(text("ALTER TABLE user_settings ADD COLUMN IF NOT EXISTS crm_api_key VARCHAR"))
                print("  ✓ crm_api_key column added")
                
                # Add crm_connected column
                print("  Adding crm_connected column...")
                conn.execute(text("ALTER TABLE user_settings ADD COLUMN IF NOT EXISTS crm_connected BOOLEAN DEFAULT FALSE"))
                print("  ✓ crm_connected column added")
                
                # Remove old crm_endpoint column if it exists
                print("  Removing old crm_endpoint column...")
                conn.execute(text("ALTER TABLE user_settings DROP COLUMN IF EXISTS crm_endpoint"))
                print("  ✓ crm_endpoint column removed (if it existed)")
        
        print("\n✅ Migration completed successfully!")
        print("The user_settings table now has the new CRM integration fields.")
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)
