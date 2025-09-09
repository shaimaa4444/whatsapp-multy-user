#!/usr/bin/env python3
"""
Check database status and tables
"""

from app.database import engine
from sqlalchemy import inspect

def check_database_status():
    """Check database connection and tables"""
    try:
        # Test connection
        with engine.connect() as conn:
            print("✅ Database connection successful")
        
        # Get table information
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        print(f"\n📊 Database tables: {len(tables)}")
        if tables:
            for table in sorted(tables):
                columns = inspector.get_columns(table)
                print(f"  - {table} ({len(columns)} columns)")
        else:
            print("  No tables found")
            
        return True
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

if __name__ == "__main__":
    check_database_status()