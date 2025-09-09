#!/usr/bin/env python3
"""
Script to check database tables
"""

import sqlite3

def check_tables():
    """Check all database tables"""
    try:
        conn = sqlite3.connect('whatsapp_saas.db')
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = cursor.fetchall()
        
        print("📋 Database Tables:")
        for table in tables:
            print(f"  ✅ {table[0]}")
            
        print(f"\n📊 Total tables: {len(tables)}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error checking tables: {e}")

if __name__ == "__main__":
    check_tables()