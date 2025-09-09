#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سكريبت التشغيل السريع - SaaS AI WhatsApp
يتحقق من البيئة ويشغل الخادم
"""

import os
import sys
import subprocess
import time
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_colored(message: str, color: str = Colors.CYAN):
    """طباعة رسالة ملونة"""
    print(f"{color}{message}{Colors.END}")

def print_header(title: str):
    """طباعة عنوان مميز"""
    print("\n" + "="*50)
    print_colored(f"🚀 {title}", Colors.BOLD + Colors.CYAN)
    print("="*50)

def check_env_files():
    """التحقق من وجود ملفات البيئة"""
    project_root = Path(__file__).parent
    env_files = {
        'Root .env': project_root / ".env",
        'Backend .env': project_root / "backend" / ".env"
    }
    
    missing_files = []
    for name, path in env_files.items():
        if path.exists():
            print_colored(f"✅ {name}: موجود", Colors.GREEN)
        else:
            print_colored(f"❌ {name}: غير موجود", Colors.RED)
            missing_files.append(name)
    
    return len(missing_files) == 0

def check_dependencies():
    """التحقق من التبعيات المطلوبة"""
    required_packages = [
        'fastapi',
        'uvicorn',
        'sqlalchemy',
        'pydantic',
        'python-jose',
        'passlib',
        'python-multipart'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print_colored(f"✅ {package}: مثبت", Colors.GREEN)
        except ImportError:
            print_colored(f"❌ {package}: غير مثبت", Colors.RED)
            missing_packages.append(package)
    
    return len(missing_packages) == 0, missing_packages

def install_dependencies(packages):
    """تثبيت التبعيات المفقودة"""
    print_colored("📦 تثبيت التبعيات المفقودة...", Colors.YELLOW)
    
    for package in packages:
        try:
            print_colored(f"تثبيت {package}...", Colors.BLUE)
            subprocess.run([sys.executable, '-m', 'pip', 'install', package], 
                         check=True, capture_output=True)
            print_colored(f"✅ تم تثبيت {package}", Colors.GREEN)
        except subprocess.CalledProcessError:
            print_colored(f"❌ فشل تثبيت {package}", Colors.RED)
            return False
    
    return True

def start_server():
    """تشغيل الخادم"""
    backend_path = Path(__file__).parent / "backend"
    
    if not backend_path.exists():
        print_colored("❌ مجلد backend غير موجود", Colors.RED)
        return False
    
    print_colored("🔥 تشغيل خادم FastAPI...", Colors.YELLOW)
    print_colored("📍 الرابط: http://localhost:8000", Colors.CYAN)
    print_colored("📖 التوثيق: http://localhost:8000/docs", Colors.CYAN)
    print_colored("\n⏹️  للإيقاف: اضغط Ctrl+C\n", Colors.YELLOW)
    
    try:
        os.chdir(backend_path)
        subprocess.run([
            sys.executable, '-m', 'uvicorn', 
            'app.main:app', 
            '--host', '0.0.0.0', 
            '--port', '8000', 
            '--reload'
        ])
    except KeyboardInterrupt:
        print_colored("\n🛑 تم إيقاف الخادم", Colors.YELLOW)
    except Exception as e:
        print_colored(f"❌ خطأ في تشغيل الخادم: {e}", Colors.RED)
        return False
    
    return True

def run_setup_if_needed():
    """تشغيل الإعداد إذا لزم الأمر"""
    setup_file = Path(__file__).parent / "setup_env.py"
    
    if setup_file.exists():
        print_colored("🔧 تشغيل معالج الإعداد...", Colors.YELLOW)
        try:
            subprocess.run([sys.executable, str(setup_file)], check=True)
            return True
        except subprocess.CalledProcessError:
            print_colored("❌ فشل في تشغيل معالج الإعداد", Colors.RED)
            return False
    else:
        print_colored("⚠️  معالج الإعداد غير موجود", Colors.YELLOW)
        return False

def main():
    """الدالة الرئيسية"""
    print_colored("🎯 SaaS AI WhatsApp - التشغيل السريع", Colors.BOLD + Colors.CYAN)
    
    # 1. التحقق من ملفات البيئة
    print_header("التحقق من ملفات البيئة")
    env_ok = check_env_files()
    
    if not env_ok:
        print_colored("\n⚠️  ملفات البيئة مفقودة. تشغيل معالج الإعداد...", Colors.YELLOW)
        if not run_setup_if_needed():
            print_colored("❌ فشل في الإعداد. يرجى تشغيل setup_env.py يدوياً", Colors.RED)
            return
    
    # 2. التحقق من التبعيات
    print_header("التحقق من التبعيات")
    deps_ok, missing = check_dependencies()
    
    if not deps_ok:
        print_colored(f"\n⚠️  توجد تبعيات مفقودة: {len(missing)}", Colors.YELLOW)
        
        response = input("هل تريد تثبيتها الآن؟ (y/n): ")
        if response.lower() in ['y', 'yes', 'نعم', 'ن']:
            if not install_dependencies(missing):
                print_colored("❌ فشل في تثبيت التبعيات", Colors.RED)
                return
        else:
            print_colored("❌ لا يمكن المتابعة بدون التبعيات المطلوبة", Colors.RED)
            return
    
    # 3. تشغيل الخادم
    print_header("تشغيل الخادم")
    time.sleep(1)
    start_server()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_colored("\n👋 وداعاً!", Colors.CYAN)
    except Exception as e:
        print_colored(f"\n❌ خطأ غير متوقع: {e}", Colors.RED)
        sys.exit(1)