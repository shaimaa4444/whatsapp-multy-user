#!/usr/bin/env python3
"""
نظام فحص الأمان الشامل
Comprehensive Security Scanner for SaaS WhatsApp AI Platform
"""

import os
import sys
import json
import time
import hashlib
import logging
import asyncio
import aiohttp
import subprocess
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import re
import ssl
import socket
from urllib.parse import urlparse

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('security_scan.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class SecurityConfig:
    """إعدادات فحص الأمان"""
    project_root: str
    target_urls: List[str]
    scan_depth: int = 3
    timeout: int = 30
    max_concurrent: int = 10
    enable_code_scan: bool = True
    enable_dependency_scan: bool = True
    enable_web_scan: bool = True
    enable_ssl_scan: bool = True
    enable_port_scan: bool = False  # خطير - فقط للبيئة التطويرية
    report_format: str = 'json'  # json, html, txt
    severity_threshold: str = 'medium'  # low, medium, high, critical
    exclude_patterns: List[str] = None
    
    def __post_init__(self):
        if self.exclude_patterns is None:
            self.exclude_patterns = [
                '*.pyc', '__pycache__', '.git', 'node_modules',
                '*.log', '*.tmp', 'venv', '.env'
            ]

@dataclass
class SecurityIssue:
    """مشكلة أمنية"""
    id: str
    title: str
    description: str
    severity: str  # low, medium, high, critical
    category: str  # code, dependency, web, ssl, infrastructure
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    code_snippet: Optional[str] = None
    recommendation: Optional[str] = None
    cve_id: Optional[str] = None
    cvss_score: Optional[float] = None
    references: List[str] = None
    timestamp: float = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()
        if self.references is None:
            self.references = []

class CodeSecurityScanner:
    """فاحص أمان الكود"""
    
    def __init__(self, config: SecurityConfig):
        self.config = config
        self.issues = []
        
        # أنماط الثغرات الأمنية الشائعة
        self.security_patterns = {
            'sql_injection': {
                'patterns': [
                    r'execute\s*\(\s*["\'].*%.*["\']\s*%',
                    r'cursor\.execute\s*\(\s*["\'].*\+.*["\']',
                    r'query\s*=\s*["\'].*\+.*["\']',
                    r'SELECT\s+.*\+.*FROM',
                    r'INSERT\s+.*\+.*VALUES'
                ],
                'severity': 'high',
                'description': 'Potential SQL injection vulnerability'
            },
            'xss': {
                'patterns': [
                    r'innerHTML\s*=\s*.*\+',
                    r'document\.write\s*\(',
                    r'eval\s*\(',
                    r'dangerouslySetInnerHTML',
                    r'v-html\s*='
                ],
                'severity': 'high',
                'description': 'Potential XSS vulnerability'
            },
            'hardcoded_secrets': {
                'patterns': [
                    r'password\s*=\s*["\'][^"\'
]{8,}["\']',
                    r'api[_-]?key\s*=\s*["\'][^"\'
]{16,}["\']',
                    r'secret[_-]?key\s*=\s*["\'][^"\'
]{16,}["\']',
                    r'token\s*=\s*["\'][^"\'
]{20,}["\']',
                    r'aws[_-]?access[_-]?key\s*=\s*["\'][A-Z0-9]{20}["\']',
                    r'sk-[a-zA-Z0-9]{48}',  # OpenAI API key
                    r'ghp_[a-zA-Z0-9]{36}',  # GitHub token
                ],
                'severity': 'critical',
                'description': 'Hardcoded secrets or API keys found'
            },
            'path_traversal': {
                'patterns': [
                    r'open\s*\(\s*.*\+.*["\']',
                    r'file\s*=\s*.*\+.*request',
                    r'\.\./.*\.\.',
                    r'os\.path\.join\s*\(.*request',
                ],
                'severity': 'high',
                'description': 'Potential path traversal vulnerability'
            },
            'command_injection': {
                'patterns': [
                    r'os\.system\s*\(.*\+',
                    r'subprocess\.[a-z]+\s*\(.*\+',
                    r'exec\s*\(',
                    r'shell=True.*\+',
                ],
                'severity': 'critical',
                'description': 'Potential command injection vulnerability'
            },
            'weak_crypto': {
                'patterns': [
                    r'md5\s*\(',
                    r'sha1\s*\(',
                    r'DES\s*\(',
                    r'RC4\s*\(',
                    r'random\.random\s*\(',
                ],
                'severity': 'medium',
                'description': 'Weak cryptographic algorithm used'
            },
            'debug_info': {
                'patterns': [
                    r'DEBUG\s*=\s*True',
                    r'console\.log\s*\(',
                    r'print\s*\(.*password',
                    r'print\s*\(.*token',
                    r'traceback\.print_exc\s*\(',
                ],
                'severity': 'low',
                'description': 'Debug information exposure'
            },
            'insecure_random': {
                'patterns': [
                    r'random\.randint\s*\(',
                    r'Math\.random\s*\(',
                    r'rand\s*\(',
                ],
                'severity': 'medium',
                'description': 'Insecure random number generation'
            },
            'csrf_missing': {
                'patterns': [
                    r'@app\.route.*methods.*POST.*(?!.*csrf)',
                    r'def.*post.*(?!.*csrf)',
                ],
                'severity': 'medium',
                'description': 'Missing CSRF protection'
            }
        }
    
    async def scan_code(self) -> List[SecurityIssue]:
        """فحص الكود للثغرات الأمنية"""
        logger.info("Starting code security scan")
        
        issues = []
        project_path = Path(self.config.project_root)
        
        # البحث عن ملفات الكود
        code_files = []
        for ext in ['.py', '.js', '.ts', '.jsx', '.tsx', '.php', '.java', '.cs', '.go']:
            code_files.extend(project_path.rglob(f'*{ext}'))
        
        # فلترة الملفات المستبعدة
        filtered_files = []
        for file_path in code_files:
            if not self._is_excluded(str(file_path)):
                filtered_files.append(file_path)
        
        logger.info(f"Scanning {len(filtered_files)} code files")
        
        # فحص كل ملف
        for file_path in filtered_files:
            try:
                file_issues = await self._scan_file(file_path)
                issues.extend(file_issues)
            except Exception as e:
                logger.warning(f"Failed to scan {file_path}: {str(e)}")
        
        # فحص إضافي للملفات الحساسة
        sensitive_files_issues = await self._scan_sensitive_files(project_path)
        issues.extend(sensitive_files_issues)
        
        logger.info(f"Code scan completed. Found {len(issues)} issues")
        return issues
    
    async def _scan_file(self, file_path: Path) -> List[SecurityIssue]:
        """فحص ملف واحد"""
        issues = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
            
            # فحص كل نمط أمني
            for category, pattern_info in self.security_patterns.items():
                for pattern in pattern_info['patterns']:
                    matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE)
                    
                    for match in matches:
                        # العثور على رقم السطر
                        line_number = content[:match.start()].count('\n') + 1
                        
                        # استخراج مقطع الكود
                        start_line = max(0, line_number - 2)
                        end_line = min(len(lines), line_number + 2)
                        code_snippet = '\n'.join(lines[start_line:end_line])
                        
                        # إنشاء معرف فريد للمشكلة
                        issue_id = hashlib.md5(
                            f"{file_path}:{line_number}:{pattern}".encode()
                        ).hexdigest()[:8]
                        
                        issue = SecurityIssue(
                            id=issue_id,
                            title=f"{category.replace('_', ' ').title()} Detected",
                            description=pattern_info['description'],
                            severity=pattern_info['severity'],
                            category='code',
                            file_path=str(file_path.relative_to(self.config.project_root)),
                            line_number=line_number,
                            code_snippet=code_snippet,
                            recommendation=self._get_recommendation(category)
                        )
                        
                        issues.append(issue)
        
        except Exception as e:
            logger.warning(f"Error scanning file {file_path}: {str(e)}")
        
        return issues
    
    async def _scan_sensitive_files(self, project_path: Path) -> List[SecurityIssue]:
        """فحص الملفات الحساسة"""
        issues = []
        
        # فحص ملفات البيئة
        env_files = ['.env', '.env.local', '.env.production', '.env.development']
        for env_file in env_files:
            env_path = project_path / env_file
            if env_path.exists():
                # التحقق من الأذونات
                stat = env_path.stat()
                if stat.st_mode & 0o044:  # قابل للقراءة من قبل المجموعة أو الآخرين
                    issues.append(SecurityIssue(
                        id=f"env_perm_{env_file}",
                        title="Insecure Environment File Permissions",
                        description=f"Environment file {env_file} has insecure permissions",
                        severity="high",
                        category="infrastructure",
                        file_path=env_file,
                        recommendation="Set file permissions to 600 (owner read/write only)"
                    ))
        
        # فحص ملفات الإعدادات
        config_patterns = ['config*.py', 'settings*.py', '*.conf', '*.ini']
        for pattern in config_patterns:
            for config_file in project_path.rglob(pattern):
                if not self._is_excluded(str(config_file)):
                    # فحص الإعدادات غير الآمنة
                    try:
                        with open(config_file, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                        
                        # فحص الإعدادات الخطيرة
                        dangerous_configs = [
                            (r'DEBUG\s*=\s*True', 'Debug mode enabled in production'),
                            (r'ALLOWED_HOSTS\s*=\s*\[\s*\*\s*\]', 'Wildcard allowed hosts'),
                            (r'CORS_ALLOW_ALL_ORIGINS\s*=\s*True', 'CORS allows all origins'),
                            (r'SSL_VERIFY\s*=\s*False', 'SSL verification disabled'),
                        ]
                        
                        for pattern, description in dangerous_configs:
                            if re.search(pattern, content, re.IGNORECASE):
                                issues.append(SecurityIssue(
                                    id=f"config_{hashlib.md5(pattern.encode()).hexdigest()[:8]}",
                                    title="Insecure Configuration",
                                    description=description,
                                    severity="medium",
                                    category="code",
                                    file_path=str(config_file.relative_to(project_path)),
                                    recommendation="Review and secure configuration settings"
                                ))
                    
                    except Exception as e:
                        logger.warning(f"Error scanning config file {config_file}: {str(e)}")
        
        return issues
    
    def _is_excluded(self, file_path: str) -> bool:
        """التحقق من استبعاد الملف"""
        for pattern in self.config.exclude_patterns:
            if pattern in file_path:
                return True
        return False
    
    def _get_recommendation(self, category: str) -> str:
        """الحصول على توصية للإصلاح"""
        recommendations = {
            'sql_injection': 'Use parameterized queries or ORM methods instead of string concatenation',
            'xss': 'Sanitize user input and use safe rendering methods',
            'hardcoded_secrets': 'Move secrets to environment variables or secure key management',
            'path_traversal': 'Validate and sanitize file paths, use safe path joining methods',
            'command_injection': 'Avoid shell execution with user input, use safe subprocess methods',
            'weak_crypto': 'Use strong cryptographic algorithms (SHA-256, AES, etc.)',
            'debug_info': 'Remove debug statements and disable debug mode in production',
            'insecure_random': 'Use cryptographically secure random number generators',
            'csrf_missing': 'Implement CSRF protection for state-changing operations'
        }
        return recommendations.get(category, 'Review and fix the security issue')

class DependencyScanner:
    """فاحص أمان التبعيات"""
    
    def __init__(self, config: SecurityConfig):
        self.config = config
    
    async def scan_dependencies(self) -> List[SecurityIssue]:
        """فحص التبعيات للثغرات المعروفة"""
        logger.info("Starting dependency security scan")
        
        issues = []
        project_path = Path(self.config.project_root)
        
        # فحص Python dependencies
        requirements_files = ['requirements.txt', 'requirements-dev.txt', 'Pipfile', 'pyproject.toml']
        for req_file in requirements_files:
            req_path = project_path / req_file
            if req_path.exists():
                python_issues = await self._scan_python_dependencies(req_path)
                issues.extend(python_issues)
        
        # فحص Node.js dependencies
        package_json = project_path / 'package.json'
        if package_json.exists():
            node_issues = await self._scan_node_dependencies(package_json)
            issues.extend(node_issues)
        
        logger.info(f"Dependency scan completed. Found {len(issues)} issues")
        return issues
    
    async def _scan_python_dependencies(self, requirements_file: Path) -> List[SecurityIssue]:
        """فحص تبعيات Python"""
        issues = []
        
        try:
            # استخدام safety لفحص الثغرات المعروفة
            result = subprocess.run(
                ['safety', 'check', '-r', str(requirements_file), '--json'],
                capture_output=True,
                text=True,
                timeout=self.config.timeout
            )
            
            if result.returncode == 0:
                # لا توجد ثغرات
                logger.info(f"No vulnerabilities found in {requirements_file}")
            else:
                # تحليل النتائج
                try:
                    vulnerabilities = json.loads(result.stdout)
                    for vuln in vulnerabilities:
                        issue = SecurityIssue(
                            id=f"dep_{vuln.get('id', 'unknown')}",
                            title=f"Vulnerable dependency: {vuln.get('package', 'unknown')}",
                            description=vuln.get('advisory', 'Known security vulnerability'),
                            severity=self._map_severity(vuln.get('severity', 'medium')),
                            category='dependency',
                            file_path=str(requirements_file.relative_to(self.config.project_root)),
                            cve_id=vuln.get('cve'),
                            recommendation=f"Update {vuln.get('package')} to version {vuln.get('safe_versions', 'latest')}",
                            references=[vuln.get('more_info_url')] if vuln.get('more_info_url') else []
                        )
                        issues.append(issue)
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse safety output for {requirements_file}")
        
        except subprocess.TimeoutExpired:
            logger.warning(f"Safety check timed out for {requirements_file}")
        except FileNotFoundError:
            logger.warning("Safety tool not found. Install with: pip install safety")
        except Exception as e:
            logger.warning(f"Error running safety check: {str(e)}")
        
        return issues
    
    async def _scan_node_dependencies(self, package_json: Path) -> List[SecurityIssue]:
        """فحص تبعيات Node.js"""
        issues = []
        
        try:
            # استخدام npm audit
            result = subprocess.run(
                ['npm', 'audit', '--json'],
                cwd=package_json.parent,
                capture_output=True,
                text=True,
                timeout=self.config.timeout
            )
            
            if result.stdout:
                try:
                    audit_data = json.loads(result.stdout)
                    
                    # تحليل الثغرات
                    vulnerabilities = audit_data.get('vulnerabilities', {})
                    for package_name, vuln_info in vulnerabilities.items():
                        severity = vuln_info.get('severity', 'medium')
                        
                        issue = SecurityIssue(
                            id=f"npm_{package_name}_{vuln_info.get('id', 'unknown')}",
                            title=f"Vulnerable npm package: {package_name}",
                            description=vuln_info.get('title', 'Known security vulnerability'),
                            severity=self._map_severity(severity),
                            category='dependency',
                            file_path='package.json',
                            cve_id=vuln_info.get('cve', [None])[0] if vuln_info.get('cve') else None,
                            recommendation=f"Update {package_name} to a secure version",
                            references=vuln_info.get('references', [])
                        )
                        issues.append(issue)
                
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse npm audit output")
        
        except subprocess.TimeoutExpired:
            logger.warning("npm audit timed out")
        except FileNotFoundError:
            logger.warning("npm not found")
        except Exception as e:
            logger.warning(f"Error running npm audit: {str(e)}")
        
        return issues
    
    def _map_severity(self, severity: str) -> str:
        """تحويل مستوى الخطورة"""
        severity_map = {
            'info': 'low',
            'low': 'low',
            'moderate': 'medium',
            'medium': 'medium',
            'high': 'high',
            'critical': 'critical'
        }
        return severity_map.get(severity.lower(), 'medium')

class WebSecurityScanner:
    """فاحص أمان الويب"""
    
    def __init__(self, config: SecurityConfig):
        self.config = config
    
    async def scan_web_security(self) -> List[SecurityIssue]:
        """فحص أمان تطبيقات الويب"""
        logger.info("Starting web security scan")
        
        issues = []
        
        for url in self.config.target_urls:
            try:
                url_issues = await self._scan_single_url(url)
                issues.extend(url_issues)
            except Exception as e:
                logger.warning(f"Failed to scan {url}: {str(e)}")
        
        logger.info(f"Web security scan completed. Found {len(issues)} issues")
        return issues
    
    async def _scan_single_url(self, url: str) -> List[SecurityIssue]:
        """فحص URL واحد"""
        issues = []
        
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.config.timeout)
        ) as session:
            
            # فحص Headers الأمنية
            header_issues = await self._check_security_headers(session, url)
            issues.extend(header_issues)
            
            # فحص SSL/TLS
            ssl_issues = await self._check_ssl_security(url)
            issues.extend(ssl_issues)
            
            # فحص المصادقة والترخيص
            auth_issues = await self._check_authentication(session, url)
            issues.extend(auth_issues)
            
            # فحص CORS
            cors_issues = await self._check_cors_policy(session, url)
            issues.extend(cors_issues)
        
        return issues
    
    async def _check_security_headers(self, session: aiohttp.ClientSession, url: str) -> List[SecurityIssue]:
        """فحص Headers الأمنية"""
        issues = []
        
        try:
            async with session.get(url) as response:
                headers = response.headers
                
                # Headers المطلوبة للأمان
                required_headers = {
                    'X-Content-Type-Options': 'nosniff',
                    'X-Frame-Options': ['DENY', 'SAMEORIGIN'],
                    'X-XSS-Protection': '1; mode=block',
                    'Strict-Transport-Security': None,  # أي قيمة مقبولة
                    'Content-Security-Policy': None,
                    'Referrer-Policy': None
                }
                
                for header_name, expected_values in required_headers.items():
                    if header_name not in headers:
                        issues.append(SecurityIssue(
                            id=f"header_{header_name.lower().replace('-', '_')}",
                            title=f"Missing Security Header: {header_name}",
                            description=f"The {header_name} security header is missing",
                            severity='medium',
                            category='web',
                            recommendation=f"Add {header_name} header to improve security"
                        ))
                    elif expected_values and headers[header_name] not in expected_values:
                        issues.append(SecurityIssue(
                            id=f"header_{header_name.lower().replace('-', '_')}_value",
                            title=f"Insecure {header_name} Header",
                            description=f"The {header_name} header has an insecure value",
                            severity='low',
                            category='web',
                            recommendation=f"Set {header_name} to a secure value"
                        ))
                
                # فحص Headers الخطيرة
                dangerous_headers = ['Server', 'X-Powered-By', 'X-AspNet-Version']
                for header in dangerous_headers:
                    if header in headers:
                        issues.append(SecurityIssue(
                            id=f"info_disclosure_{header.lower().replace('-', '_')}",
                            title=f"Information Disclosure: {header}",
                            description=f"The {header} header reveals server information",
                            severity='low',
                            category='web',
                            recommendation=f"Remove or obfuscate the {header} header"
                        ))
        
        except Exception as e:
            logger.warning(f"Error checking headers for {url}: {str(e)}")
        
        return issues
    
    async def _check_ssl_security(self, url: str) -> List[SecurityIssue]:
        """فحص أمان SSL/TLS"""
        issues = []
        
        if not url.startswith('https://'):
            issues.append(SecurityIssue(
                id="no_ssl",
                title="No SSL/TLS Encryption",
                description="The application is not using HTTPS",
                severity='high',
                category='ssl',
                recommendation="Enable HTTPS with a valid SSL certificate"
            ))
            return issues
        
        try:
            parsed_url = urlparse(url)
            hostname = parsed_url.hostname
            port = parsed_url.port or 443
            
            # إنشاء SSL context
            context = ssl.create_default_context()
            
            # الاتصال والفحص
            with socket.create_connection((hostname, port), timeout=self.config.timeout) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    cipher = ssock.cipher()
                    
                    # فحص انتهاء الشهادة
                    not_after = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
                    days_until_expiry = (not_after - datetime.now()).days
                    
                    if days_until_expiry < 30:
                        severity = 'high' if days_until_expiry < 7 else 'medium'
                        issues.append(SecurityIssue(
                            id="ssl_expiry",
                            title="SSL Certificate Expiring Soon",
                            description=f"SSL certificate expires in {days_until_expiry} days",
                            severity=severity,
                            category='ssl',
                            recommendation="Renew SSL certificate before expiration"
                        ))
                    
                    # فحص خوارزمية التشفير
                    if cipher:
                        cipher_name = cipher[0]
                        weak_ciphers = ['RC4', 'DES', 'MD5', 'SHA1']
                        
                        for weak_cipher in weak_ciphers:
                            if weak_cipher in cipher_name:
                                issues.append(SecurityIssue(
                                    id="weak_cipher",
                                    title="Weak SSL Cipher",
                                    description=f"Weak cipher suite detected: {cipher_name}",
                                    severity='medium',
                                    category='ssl',
                                    recommendation="Configure strong cipher suites only"
                                ))
                                break
                    
                    # فحص إصدار TLS
                    tls_version = ssock.version()
                    if tls_version in ['TLSv1', 'TLSv1.1']:
                        issues.append(SecurityIssue(
                            id="old_tls",
                            title="Outdated TLS Version",
                            description=f"Using outdated TLS version: {tls_version}",
                            severity='medium',
                            category='ssl',
                            recommendation="Upgrade to TLS 1.2 or higher"
                        ))
        
        except Exception as e:
            logger.warning(f"Error checking SSL for {url}: {str(e)}")
        
        return issues
    
    async def _check_authentication(self, session: aiohttp.ClientSession, url: str) -> List[SecurityIssue]:
        """فحص المصادقة والترخيص"""
        issues = []
        
        try:
            # فحص endpoints حساسة بدون مصادقة
            sensitive_endpoints = ['/admin', '/api/users', '/dashboard', '/config']
            
            for endpoint in sensitive_endpoints:
                test_url = url.rstrip('/') + endpoint
                
                try:
                    async with session.get(test_url) as response:
                        if response.status == 200:
                            # فحص إذا كان المحتوى يحتوي على بيانات حساسة
                            content = await response.text()
                            
                            if any(keyword in content.lower() for keyword in 
                                  ['password', 'token', 'secret', 'admin', 'user']):
                                issues.append(SecurityIssue(
                                    id=f"unauth_access_{endpoint.replace('/', '_')}",
                                    title="Unauthenticated Access to Sensitive Endpoint",
                                    description=f"Sensitive endpoint {endpoint} accessible without authentication",
                                    severity='high',
                                    category='web',
                                    recommendation="Implement proper authentication for sensitive endpoints"
                                ))
                except:
                    pass  # Endpoint لا يوجد أو محمي
        
        except Exception as e:
            logger.warning(f"Error checking authentication for {url}: {str(e)}")
        
        return issues
    
    async def _check_cors_policy(self, session: aiohttp.ClientSession, url: str) -> List[SecurityIssue]:
        """فحص سياسة CORS"""
        issues = []
        
        try:
            headers = {
                'Origin': 'https://evil.com',
                'Access-Control-Request-Method': 'POST',
                'Access-Control-Request-Headers': 'Content-Type'
            }
            
            async with session.options(url, headers=headers) as response:
                cors_headers = response.headers
                
                # فحص CORS المفتوح للجميع
                if cors_headers.get('Access-Control-Allow-Origin') == '*':
                    if 'Access-Control-Allow-Credentials' in cors_headers:
                        issues.append(SecurityIssue(
                            id="cors_wildcard_credentials",
                            title="Dangerous CORS Configuration",
                            description="CORS allows all origins with credentials",
                            severity='high',
                            category='web',
                            recommendation="Restrict CORS origins or disable credentials"
                        ))
                    else:
                        issues.append(SecurityIssue(
                            id="cors_wildcard",
                            title="Permissive CORS Policy",
                            description="CORS allows all origins",
                            severity='medium',
                            category='web',
                            recommendation="Restrict CORS to specific trusted origins"
                        ))
        
        except Exception as e:
            logger.warning(f"Error checking CORS for {url}: {str(e)}")
        
        return issues

class SecurityReportGenerator:
    """مولد تقارير الأمان"""
    
    def __init__(self, config: SecurityConfig):
        self.config = config
    
    def generate_report(self, all_issues: List[SecurityIssue]) -> Dict[str, Any]:
        """إنشاء تقرير شامل"""
        # فلترة المشاكل حسب مستوى الخطورة
        severity_order = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
        threshold = severity_order.get(self.config.severity_threshold, 2)
        
        filtered_issues = [
            issue for issue in all_issues 
            if severity_order.get(issue.severity, 1) >= threshold
        ]
        
        # تجميع الإحصائيات
        stats = self._generate_statistics(filtered_issues)
        
        # تجميع حسب الفئة
        issues_by_category = {}
        for issue in filtered_issues:
            if issue.category not in issues_by_category:
                issues_by_category[issue.category] = []
            issues_by_category[issue.category].append(asdict(issue))
        
        # إنشاء التقرير
        report = {
            'scan_info': {
                'timestamp': time.time(),
                'datetime': datetime.now().isoformat(),
                'project_root': self.config.project_root,
                'target_urls': self.config.target_urls,
                'severity_threshold': self.config.severity_threshold,
                'total_issues_found': len(all_issues),
                'issues_after_filtering': len(filtered_issues)
            },
            'statistics': stats,
            'issues_by_category': issues_by_category,
            'all_issues': [asdict(issue) for issue in filtered_issues],
            'recommendations': self._generate_recommendations(filtered_issues)
        }
        
        return report
    
    def _generate_statistics(self, issues: List[SecurityIssue]) -> Dict[str, Any]:
        """إنشاء إحصائيات"""
        stats = {
            'total_issues': len(issues),
            'by_severity': {'low': 0, 'medium': 0, 'high': 0, 'critical': 0},
            'by_category': {},
            'risk_score': 0
        }
        
        # إحصائيات حسب الخطورة
        for issue in issues:
            stats['by_severity'][issue.severity] += 1
            
            if issue.category not in stats['by_category']:
                stats['by_category'][issue.category] = 0
            stats['by_category'][issue.category] += 1
        
        # حساب نقاط المخاطر
        risk_weights = {'low': 1, 'medium': 3, 'high': 7, 'critical': 10}
        stats['risk_score'] = sum(
            count * risk_weights[severity] 
            for severity, count in stats['by_severity'].items()
        )
        
        # تحديد مستوى المخاطر العام
        if stats['risk_score'] >= 50:
            stats['risk_level'] = 'critical'
        elif stats['risk_score'] >= 20:
            stats['risk_level'] = 'high'
        elif stats['risk_score'] >= 5:
            stats['risk_level'] = 'medium'
        else:
            stats['risk_level'] = 'low'
        
        return stats
    
    def _generate_recommendations(self, issues: List[SecurityIssue]) -> List[str]:
        """إنشاء توصيات عامة"""
        recommendations = []
        
        # توصيات حسب نوع المشاكل
        categories = set(issue.category for issue in issues)
        
        if 'code' in categories:
            recommendations.append("Implement secure coding practices and regular code reviews")
            recommendations.append("Use static analysis security testing (SAST) tools in CI/CD")
        
        if 'dependency' in categories:
            recommendations.append("Regularly update dependencies and monitor for vulnerabilities")
            recommendations.append("Use dependency scanning tools in your build process")
        
        if 'web' in categories:
            recommendations.append("Implement comprehensive security headers")
            recommendations.append("Regular penetration testing and vulnerability assessments")
        
        if 'ssl' in categories:
            recommendations.append("Keep SSL certificates up to date")
            recommendations.append("Use strong cipher suites and modern TLS versions")
        
        # توصيات عامة
        critical_count = sum(1 for issue in issues if issue.severity == 'critical')
        if critical_count > 0:
            recommendations.insert(0, f"URGENT: Address {critical_count} critical security issues immediately")
        
        recommendations.append("Establish a security incident response plan")
        recommendations.append("Provide security training for development team")
        
        return recommendations
    
    def save_report(self, report: Dict[str, Any], output_file: str):
        """حفظ التقرير"""
        if self.config.report_format == 'json':
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2)
        
        elif self.config.report_format == 'html':
            html_content = self._generate_html_report(report)
            with open(output_file, 'w') as f:
                f.write(html_content)
        
        elif self.config.report_format == 'txt':
            text_content = self._generate_text_report(report)
            with open(output_file, 'w') as f:
                f.write(text_content)
    
    def _generate_html_report(self, report: Dict[str, Any]) -> str:
        """إنشاء تقرير HTML"""
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Security Scan Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background: #f4f4f4; padding: 20px; border-radius: 5px; }}
        .stats {{ display: flex; gap: 20px; margin: 20px 0; }}
        .stat-box {{ background: #e9e9e9; padding: 15px; border-radius: 5px; flex: 1; }}
        .critical {{ background: #ffebee; border-left: 4px solid #f44336; }}
        .high {{ background: #fff3e0; border-left: 4px solid #ff9800; }}
        .medium {{ background: #f3e5f5; border-left: 4px solid #9c27b0; }}
        .low {{ background: #e8f5e8; border-left: 4px solid #4caf50; }}
        .issue {{ margin: 10px 0; padding: 15px; border-radius: 5px; }}
        .code {{ background: #f5f5f5; padding: 10px; border-radius: 3px; font-family: monospace; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Security Scan Report</h1>
        <p>Generated: {report['scan_info']['datetime']}</p>
        <p>Project: {report['scan_info']['project_root']}</p>
    </div>
    
    <div class="stats">
        <div class="stat-box">
            <h3>Total Issues</h3>
            <h2>{report['statistics']['total_issues']}</h2>
        </div>
        <div class="stat-box">
            <h3>Risk Score</h3>
            <h2>{report['statistics']['risk_score']}</h2>
        </div>
        <div class="stat-box">
            <h3>Risk Level</h3>
            <h2>{report['statistics']['risk_level'].title()}</h2>
        </div>
    </div>
    
    <h2>Issues by Severity</h2>
"""
        
        # إضافة المشاكل حسب الخطورة
        for severity in ['critical', 'high', 'medium', 'low']:
            count = report['statistics']['by_severity'][severity]
            if count > 0:
                html += f'<h3>{severity.title()} ({count} issues)</h3>\n'
                
                for issue in report['all_issues']:
                    if issue['severity'] == severity:
                        html += f"""
    <div class="issue {severity}">
        <h4>{issue['title']}</h4>
        <p>{issue['description']}</p>
        {f'<p><strong>File:</strong> {issue["file_path"]}:{issue["line_number"]}</p>' if issue.get('file_path') else ''}
        {f'<div class="code">{issue["code_snippet"]}</div>' if issue.get('code_snippet') else ''}
        {f'<p><strong>Recommendation:</strong> {issue["recommendation"]}</p>' if issue.get('recommendation') else ''}
    </div>
"""
        
        html += """
    <h2>Recommendations</h2>
    <ul>
"""
        
        for rec in report['recommendations']:
            html += f'        <li>{rec}</li>\n'
        
        html += """
    </ul>
</body>
</html>
"""
        
        return html
    
    def _generate_text_report(self, report: Dict[str, Any]) -> str:
        """إنشاء تقرير نصي"""
        text = f"""
SECURITY SCAN REPORT
{'=' * 50}

Scan Information:
- Generated: {report['scan_info']['datetime']}
- Project: {report['scan_info']['project_root']}
- Total Issues: {report['statistics']['total_issues']}
- Risk Score: {report['statistics']['risk_score']}
- Risk Level: {report['statistics']['risk_level'].title()}

Issues by Severity:
"""
        
        for severity in ['critical', 'high', 'medium', 'low']:
            count = report['statistics']['by_severity'][severity]
            text += f"- {severity.title()}: {count}\n"
        
        text += "\nDetailed Issues:\n" + "-" * 30 + "\n"
        
        for issue in report['all_issues']:
            text += f"""
ID: {issue['id']}
Title: {issue['title']}
Severity: {issue['severity'].upper()}
Category: {issue['category']}
Description: {issue['description']}
"""
            
            if issue.get('file_path'):
                text += f"File: {issue['file_path']}"
                if issue.get('line_number'):
                    text += f":{issue['line_number']}"
                text += "\n"
            
            if issue.get('recommendation'):
                text += f"Recommendation: {issue['recommendation']}\n"
            
            text += "-" * 30 + "\n"
        
        text += "\nRecommendations:\n"
        for i, rec in enumerate(report['recommendations'], 1):
            text += f"{i}. {rec}\n"
        
        return text

class SecurityScanManager:
    """مدير فحص الأمان الرئيسي"""
    
    def __init__(self, config: SecurityConfig):
        self.config = config
        self.code_scanner = CodeSecurityScanner(config) if config.enable_code_scan else None
        self.dependency_scanner = DependencyScanner(config) if config.enable_dependency_scan else None
        self.web_scanner = WebSecurityScanner(config) if config.enable_web_scan else None
        self.report_generator = SecurityReportGenerator(config)
    
    async def run_comprehensive_scan(self) -> Dict[str, Any]:
        """تنفيذ فحص أمان شامل"""
        logger.info("Starting comprehensive security scan")
        
        all_issues = []
        
        # فحص الكود
        if self.code_scanner:
            try:
                code_issues = await self.code_scanner.scan_code()
                all_issues.extend(code_issues)
                logger.info(f"Code scan found {len(code_issues)} issues")
            except Exception as e:
                logger.error(f"Code scan failed: {str(e)}")
        
        # فحص التبعيات
        if self.dependency_scanner:
            try:
                dep_issues = await self.dependency_scanner.scan_dependencies()
                all_issues.extend(dep_issues)
                logger.info(f"Dependency scan found {len(dep_issues)} issues")
            except Exception as e:
                logger.error(f"Dependency scan failed: {str(e)}")
        
        # فحص الويب
        if self.web_scanner:
            try:
                web_issues = await self.web_scanner.scan_web_security()
                all_issues.extend(web_issues)
                logger.info(f"Web scan found {len(web_issues)} issues")
            except Exception as e:
                logger.error(f"Web scan failed: {str(e)}")
        
        # إنشاء التقرير
        report = self.report_generator.generate_report(all_issues)
        
        logger.info(f"Security scan completed. Total issues: {len(all_issues)}")
        return report

async def main():
    """الدالة الرئيسية"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Security scanner for SaaS WhatsApp AI')
    parser.add_argument('--project-root', required=True, help='Project root directory')
    parser.add_argument('--urls', nargs='*', help='Target URLs for web scanning')
    parser.add_argument('--output', help='Output file for report')
    parser.add_argument('--format', choices=['json', 'html', 'txt'], default='json', help='Report format')
    parser.add_argument('--severity', choices=['low', 'medium', 'high', 'critical'], default='medium', help='Minimum severity threshold')
    parser.add_argument('--no-code', action='store_true', help='Skip code scanning')
    parser.add_argument('--no-deps', action='store_true', help='Skip dependency scanning')
    parser.add_argument('--no-web', action='store_true', help='Skip web scanning')
    
    args = parser.parse_args()
    
    # إعداد التكوين
    config = SecurityConfig(
        project_root=args.project_root,
        target_urls=args.urls or [],
        report_format=args.format,
        severity_threshold=args.severity,
        enable_code_scan=not args.no_code,
        enable_dependency_scan=not args.no_deps,
        enable_web_scan=not args.no_web and args.urls
    )
    
    # تشغيل الفحص
    scanner = SecurityScanManager(config)
    report = await scanner.run_comprehensive_scan()
    
    # حفظ التقرير
    if args.output:
        scanner.report_generator.save_report(report, args.output)
        logger.info(f"Report saved to {args.output}")
    else:
        print(json.dumps(report, indent=2))
    
    # إنهاء البرنامج بحالة خطأ إذا كانت هناك مشاكل حرجة
    critical_issues = report['statistics']['by_severity']['critical']
    high_issues = report['statistics']['by_severity']['high']
    
    if critical_issues > 0:
        logger.error(f"Found {critical_issues} critical security issues")
        sys.exit(2)
    elif high_issues > 0:
        logger.warning(f"Found {high_issues} high severity security issues")
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())