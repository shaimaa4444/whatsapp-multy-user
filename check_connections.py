#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
فحص التبعيات والاتصالات - SaaS AI WhatsApp
"""

import socket
import sys
import os
from pathlib import Path

def check_python_packages():
    """فحص التبعيات المثبتة"""
    print("\n" + "="*60)
    print("📦 فحص التبعيات المثبتة")
    print("="*60)
    
    packages = {
        'fastapi': 'FastAPI Framework',
        'uvicorn': 'ASGI Server', 
        'sqlalchemy': 'Database ORM',
        'redis': 'Redis Client',
        'openai': 'OpenAI API Client',
        'stripe': 'Stripe Payment',
        'pydantic': 'Data Validation',
        'requests': 'HTTP Client',
        'python-jose': 'JWT Authentication',
        'passlib': 'Password Hashing'
    }
    
    installed = []
    missing = []
    
    for package, description in packages.items():
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {description} ({package})")
            installed.append(package)
        except ImportError:
            print(f"❌ {description} ({package})")
            missing.append(package)
    
    print(f"\n📊 النتائج: {len(installed)} مثبت، {len(missing)} مفقود")
    return installed, missing

def check_network_connections():
    """فحص الاتصالات الشبكية"""
    print("\n" + "="*60)
    print("🌐 فحص الاتصالات الشبكية")
    print("="*60)
    
    connections = [
        ('localhost', 5432, 'PostgreSQL Database'),
        ('localhost', 6379, 'Redis Cache'),
        ('localhost', 8000, 'FastAPI Server')
    ]
    
    results = []
    
    for host, port, name in connections:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            result = sock.connect_ex((host, port))
            sock.close()
            
            if result == 0:
                print(f"✅ {name}: متصل ({host}:{port})")
                results.append((name, True))
            else:
                print(f"❌ {name}: غير متصل ({host}:{port})")
                results.append((name, False))
        except Exception as e:
            print(f"❌ {name}: خطأ في الاتصال - {str(e)}")
            results.append((name, False))
    
    return results

def check_api_connectivity():
    """فحص الاتصال بـ APIs الخارجية"""
    print("\n" + "="*60)
    print("🔗 فحص APIs الخارجية")
    print("="*60)
    
    try:
        import requests
        
        apis = [
            ('https://api.openai.com/v1/models', 'OpenAI API'),
            ('https://api.stripe.com/v1', 'Stripe API'),
            ('https://httpbin.org/status/200', 'Internet Connection')
        ]
        
        for url, name in apis:
            try:
                response = requests.get(url, timeout=10)
                if response.status_code < 400:
                    print(f"✅ {name}: متاح (HTTP {response.status_code})")
                else:
                    print(f"⚠️ {name}: متاح مع تحذير (HTTP {response.status_code})")
            except requests.exceptions.RequestException as e:
                print(f"❌ {name}: غير متاح - {str(e)[:50]}...")
    except ImportError:
        print("❌ مكتبة requests غير مثبتة")

def check_environment_files():
    """فحص ملفات متغيرات البيئة"""
    print("\n" + "="*60)
    print("📁 فحص ملفات البيئة")
    print("="*60)
    
    project_root = Path(__file__).parent
    env_files = [
        project_root / '.env',
        project_root / 'backend' / '.env',
        project_root / '.env.example',
        project_root / 'backend' / '.env.example'
    ]
    
    for env_file in env_files:
        if env_file.exists():
            print(f"✅ {env_file.name}: موجود ({env_file})")
        else:
            print(f"❌ {env_file.name}: مفقود ({env_file})")

def check_project_structure():
    """فحص هيكل المشروع"""
    print("\n" + "="*60)
    print("📂 فحص هيكل المشروع")
    print("="*60)
    
    project_root = Path(__file__).parent
    required_dirs = [
        'backend',
        'backend/app',
        'frontend',
        'uploads',
        'logs'
    ]
    
    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if dir_path.exists():
            print(f"✅ {dir_name}/: موجود")
        else:
            print(f"❌ {dir_name}/: مفقود")

def main():
    """الدالة الرئيسية"""
    print("🔍 فحص شامل للتبعيات والاتصالات")
    print("SaaS AI WhatsApp Project")
    print(f"Python: {sys.version.split()[0]}")
    
    # فحص التبعيات
    installed, missing = check_python_packages()
    
    # فحص ملفات البيئة
    check_environment_files()
    
    # فحص هيكل المشروع
    check_project_structure()
    
    # فحص الاتصالات المحلية
    network_results = check_network_connections()
    
    # فحص APIs الخارجية
    check_api_connectivity()
    
    # ملخص النتائج
    print("\n" + "="*60)
    print("📊 ملخص النتائج")
    print("="*60)
    
    print(f"✅ التبعيات المثبتة: {len(installed)}")
    if missing:
        print(f"❌ التبعيات المفقودة: {len(missing)}")
        print("   للتثبيت: pip install " + " ".join(missing))
    
    connected_services = sum(1 for _, status in network_results if status)
    total_services = len(network_results)
    print(f"🌐 الخدمات المتصلة: {connected_services}/{total_services}")
    
    if missing or connected_services < total_services:
        print("\n⚠️ يرجى مراجعة الأخطاء أعلاه قبل تشغيل المشروع")
    else:
        print("\n🎉 جميع التبعيات والاتصالات جاهزة!")

if __name__ == "__main__":
    main()