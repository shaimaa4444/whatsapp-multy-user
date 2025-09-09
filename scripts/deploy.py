#!/usr/bin/env python3
"""
نظام النشر التلقائي المتكامل
Automated Deployment System for SaaS WhatsApp AI Platform
"""

import os
import sys
import json
import time
import yaml
import logging
import asyncio
import subprocess
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('deployment.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class DeploymentConfig:
    """إعدادات النشر"""
    environment: str  # development, staging, production
    project_path: str
    docker_registry: str
    kubernetes_namespace: str
    backup_before_deploy: bool = True
    run_tests: bool = True
    health_check_timeout: int = 300
    rollback_on_failure: bool = True
    notification_webhook: Optional[str] = None
    max_replicas: int = 10
    min_replicas: int = 2

class DockerManager:
    """مدير Docker"""
    
    def __init__(self, config: DeploymentConfig):
        self.config = config
        self.project_path = Path(config.project_path)
    
    def build_images(self, services: List[str] = None) -> Dict:
        """بناء صور Docker"""
        try:
            logger.info("Building Docker images...")
            
            if not services:
                services = ['frontend', 'backend', 'gateway', 'ai-services']
            
            build_results = {}
            
            for service in services:
                try:
                    # بناء الصورة
                    image_tag = f"{self.config.docker_registry}/{service}:{self.config.environment}-{int(time.time())}"
                    
                    build_cmd = [
                        'docker', 'build',
                        '-t', image_tag,
                        '-f', f'{service}/Dockerfile',
                        '.'
                    ]
                    
                    result = subprocess.run(
                        build_cmd,
                        cwd=self.project_path,
                        capture_output=True,
                        text=True,
                        timeout=600
                    )
                    
                    if result.returncode == 0:
                        build_results[service] = {
                            'status': 'success',
                            'image_tag': image_tag,
                            'build_time': time.time()
                        }
                        logger.info(f"Successfully built {service}: {image_tag}")
                    else:
                        build_results[service] = {
                            'status': 'failed',
                            'error': result.stderr,
                            'stdout': result.stdout
                        }
                        logger.error(f"Failed to build {service}: {result.stderr}")
                        
                except subprocess.TimeoutExpired:
                    build_results[service] = {
                        'status': 'failed',
                        'error': 'Build timeout'
                    }
                    logger.error(f"Build timeout for {service}")
                    
                except Exception as e:
                    build_results[service] = {
                        'status': 'failed',
                        'error': str(e)
                    }
                    logger.error(f"Build error for {service}: {str(e)}")
            
            return build_results
            
        except Exception as e:
            logger.error(f"Docker build failed: {str(e)}")
            return {}
    
    def push_images(self, build_results: Dict) -> Dict:
        """رفع الصور إلى Registry"""
        try:
            logger.info("Pushing Docker images...")
            
            push_results = {}
            
            for service, build_info in build_results.items():
                if build_info.get('status') != 'success':
                    push_results[service] = {
                        'status': 'skipped',
                        'reason': 'Build failed'
                    }
                    continue
                
                try:
                    image_tag = build_info['image_tag']
                    
                    # رفع الصورة
                    push_cmd = ['docker', 'push', image_tag]
                    
                    result = subprocess.run(
                        push_cmd,
                        capture_output=True,
                        text=True,
                        timeout=300
                    )
                    
                    if result.returncode == 0:
                        push_results[service] = {
                            'status': 'success',
                            'image_tag': image_tag,
                            'push_time': time.time()
                        }
                        logger.info(f"Successfully pushed {service}: {image_tag}")
                    else:
                        push_results[service] = {
                            'status': 'failed',
                            'error': result.stderr
                        }
                        logger.error(f"Failed to push {service}: {result.stderr}")
                        
                except subprocess.TimeoutExpired:
                    push_results[service] = {
                        'status': 'failed',
                        'error': 'Push timeout'
                    }
                    logger.error(f"Push timeout for {service}")
                    
                except Exception as e:
                    push_results[service] = {
                        'status': 'failed',
                        'error': str(e)
                    }
                    logger.error(f"Push error for {service}: {str(e)}")
            
            return push_results
            
        except Exception as e:
            logger.error(f"Docker push failed: {str(e)}")
            return {}
    
    def cleanup_old_images(self, keep_count: int = 5) -> Dict:
        """تنظيف الصور القديمة"""
        try:
            logger.info("Cleaning up old Docker images...")
            
            # الحصول على قائمة الصور
            list_cmd = ['docker', 'images', '--format', 'json']
            result = subprocess.run(list_cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                return {'status': 'failed', 'error': result.stderr}
            
            images = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    try:
                        images.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
            
            # تجميع الصور حسب Repository
            repo_images = {}
            for image in images:
                repo = image.get('Repository', '')
                if self.config.docker_registry in repo:
                    if repo not in repo_images:
                        repo_images[repo] = []
                    repo_images[repo].append(image)
            
            # حذف الصور القديمة
            cleanup_results = {}
            for repo, repo_image_list in repo_images.items():
                # ترتيب حسب التاريخ (الأحدث أولاً)
                repo_image_list.sort(key=lambda x: x.get('CreatedAt', ''), reverse=True)
                
                # حذف الصور الزائدة
                images_to_delete = repo_image_list[keep_count:]
                deleted_count = 0
                
                for image in images_to_delete:
                    try:
                        image_id = image.get('ID', '')
                        if image_id:
                            delete_cmd = ['docker', 'rmi', image_id, '-f']
                            delete_result = subprocess.run(delete_cmd, capture_output=True, text=True)
                            
                            if delete_result.returncode == 0:
                                deleted_count += 1
                                logger.info(f"Deleted old image: {image_id}")
                    except Exception as e:
                        logger.warning(f"Failed to delete image {image_id}: {str(e)}")
                
                cleanup_results[repo] = {
                    'total_images': len(repo_image_list),
                    'deleted_count': deleted_count,
                    'kept_count': min(keep_count, len(repo_image_list))
                }
            
            return {
                'status': 'success',
                'cleanup_results': cleanup_results
            }
            
        except Exception as e:
            logger.error(f"Image cleanup failed: {str(e)}")
            return {'status': 'failed', 'error': str(e)}

class KubernetesManager:
    """مدير Kubernetes"""
    
    def __init__(self, config: DeploymentConfig):
        self.config = config
        self.namespace = config.kubernetes_namespace
    
    def deploy_services(self, push_results: Dict) -> Dict:
        """نشر الخدمات على Kubernetes"""
        try:
            logger.info("Deploying services to Kubernetes...")
            
            deployment_results = {}
            
            for service, push_info in push_results.items():
                if push_info.get('status') != 'success':
                    deployment_results[service] = {
                        'status': 'skipped',
                        'reason': 'Push failed'
                    }
                    continue
                
                try:
                    # تحديث Deployment
                    image_tag = push_info['image_tag']
                    
                    update_cmd = [
                        'kubectl', 'set', 'image',
                        f'deployment/{service}',
                        f'{service}={image_tag}',
                        f'--namespace={self.namespace}'
                    ]
                    
                    result = subprocess.run(
                        update_cmd,
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    
                    if result.returncode == 0:
                        # انتظار اكتمال النشر
                        rollout_status = self._wait_for_rollout(service)
                        
                        deployment_results[service] = {
                            'status': 'success' if rollout_status else 'failed',
                            'image_tag': image_tag,
                            'deployment_time': time.time(),
                            'rollout_status': rollout_status
                        }
                        
                        if rollout_status:
                            logger.info(f"Successfully deployed {service}: {image_tag}")
                        else:
                            logger.error(f"Rollout failed for {service}")
                    else:
                        deployment_results[service] = {
                            'status': 'failed',
                            'error': result.stderr
                        }
                        logger.error(f"Failed to deploy {service}: {result.stderr}")
                        
                except subprocess.TimeoutExpired:
                    deployment_results[service] = {
                        'status': 'failed',
                        'error': 'Deployment timeout'
                    }
                    logger.error(f"Deployment timeout for {service}")
                    
                except Exception as e:
                    deployment_results[service] = {
                        'status': 'failed',
                        'error': str(e)
                    }
                    logger.error(f"Deployment error for {service}: {str(e)}")
            
            return deployment_results
            
        except Exception as e:
            logger.error(f"Kubernetes deployment failed: {str(e)}")
            return {}
    
    def _wait_for_rollout(self, service: str, timeout: int = 300) -> bool:
        """انتظار اكتمال النشر"""
        try:
            rollout_cmd = [
                'kubectl', 'rollout', 'status',
                f'deployment/{service}',
                f'--namespace={self.namespace}',
                f'--timeout={timeout}s'
            ]
            
            result = subprocess.run(
                rollout_cmd,
                capture_output=True,
                text=True,
                timeout=timeout + 10
            )
            
            return result.returncode == 0
            
        except Exception as e:
            logger.error(f"Rollout status check failed for {service}: {str(e)}")
            return False
    
    def scale_services(self, scaling_config: Dict) -> Dict:
        """تغيير حجم الخدمات"""
        try:
            logger.info("Scaling services...")
            
            scaling_results = {}
            
            for service, replicas in scaling_config.items():
                try:
                    scale_cmd = [
                        'kubectl', 'scale',
                        f'deployment/{service}',
                        f'--replicas={replicas}',
                        f'--namespace={self.namespace}'
                    ]
                    
                    result = subprocess.run(
                        scale_cmd,
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    
                    if result.returncode == 0:
                        scaling_results[service] = {
                            'status': 'success',
                            'replicas': replicas,
                            'scale_time': time.time()
                        }
                        logger.info(f"Successfully scaled {service} to {replicas} replicas")
                    else:
                        scaling_results[service] = {
                            'status': 'failed',
                            'error': result.stderr
                        }
                        logger.error(f"Failed to scale {service}: {result.stderr}")
                        
                except Exception as e:
                    scaling_results[service] = {
                        'status': 'failed',
                        'error': str(e)
                    }
                    logger.error(f"Scaling error for {service}: {str(e)}")
            
            return scaling_results
            
        except Exception as e:
            logger.error(f"Service scaling failed: {str(e)}")
            return {}
    
    def get_service_status(self) -> Dict:
        """الحصول على حالة الخدمات"""
        try:
            # الحصول على حالة Deployments
            deployments_cmd = [
                'kubectl', 'get', 'deployments',
                f'--namespace={self.namespace}',
                '-o', 'json'
            ]
            
            result = subprocess.run(
                deployments_cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return {'status': 'failed', 'error': result.stderr}
            
            deployments_data = json.loads(result.stdout)
            
            service_status = {}
            for deployment in deployments_data.get('items', []):
                name = deployment['metadata']['name']
                status = deployment.get('status', {})
                
                service_status[name] = {
                    'ready_replicas': status.get('readyReplicas', 0),
                    'total_replicas': status.get('replicas', 0),
                    'updated_replicas': status.get('updatedReplicas', 0),
                    'available_replicas': status.get('availableReplicas', 0),
                    'conditions': status.get('conditions', [])
                }
            
            return {
                'status': 'success',
                'services': service_status
            }
            
        except Exception as e:
            logger.error(f"Failed to get service status: {str(e)}")
            return {'status': 'failed', 'error': str(e)}
    
    def rollback_deployment(self, service: str) -> Dict:
        """التراجع عن النشر"""
        try:
            logger.info(f"Rolling back deployment for {service}...")
            
            rollback_cmd = [
                'kubectl', 'rollout', 'undo',
                f'deployment/{service}',
                f'--namespace={self.namespace}'
            ]
            
            result = subprocess.run(
                rollback_cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                # انتظار اكتمال التراجع
                rollout_status = self._wait_for_rollout(service)
                
                return {
                    'status': 'success' if rollout_status else 'failed',
                    'rollback_time': time.time(),
                    'rollout_status': rollout_status
                }
            else:
                return {
                    'status': 'failed',
                    'error': result.stderr
                }
                
        except Exception as e:
            logger.error(f"Rollback failed for {service}: {str(e)}")
            return {'status': 'failed', 'error': str(e)}

class HealthChecker:
    """فاحص الصحة"""
    
    def __init__(self, config: DeploymentConfig):
        self.config = config
    
    async def check_services_health(self, services: List[str]) -> Dict:
        """فحص صحة الخدمات"""
        try:
            logger.info("Checking services health...")
            
            health_results = {}
            
            # URLs الخدمات (يجب تخصيصها حسب البيئة)
            service_urls = {
                'frontend': f'http://frontend.{self.config.kubernetes_namespace}.svc.cluster.local/health',
                'backend': f'http://backend.{self.config.kubernetes_namespace}.svc.cluster.local/health',
                'gateway': f'http://gateway.{self.config.kubernetes_namespace}.svc.cluster.local/health',
                'ai-services': f'http://ai-services.{self.config.kubernetes_namespace}.svc.cluster.local/health'
            }
            
            import aiohttp
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                for service in services:
                    if service not in service_urls:
                        health_results[service] = {
                            'status': 'skipped',
                            'reason': 'No health check URL configured'
                        }
                        continue
                    
                    try:
                        url = service_urls[service]
                        start_time = time.time()
                        
                        async with session.get(url) as response:
                            response_time = time.time() - start_time
                            
                            if response.status == 200:
                                response_data = await response.json()
                                health_results[service] = {
                                    'status': 'healthy',
                                    'response_time': round(response_time, 3),
                                    'data': response_data
                                }
                                logger.info(f"Service {service} is healthy (response time: {response_time:.3f}s)")
                            else:
                                health_results[service] = {
                                    'status': 'unhealthy',
                                    'http_status': response.status,
                                    'response_time': round(response_time, 3)
                                }
                                logger.warning(f"Service {service} returned status {response.status}")
                                
                    except asyncio.TimeoutError:
                        health_results[service] = {
                            'status': 'timeout',
                            'error': 'Health check timeout'
                        }
                        logger.error(f"Health check timeout for {service}")
                        
                    except Exception as e:
                        health_results[service] = {
                            'status': 'error',
                            'error': str(e)
                        }
                        logger.error(f"Health check error for {service}: {str(e)}")
            
            return health_results
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {}
    
    def wait_for_healthy_services(self, services: List[str], timeout: int = None) -> bool:
        """انتظار أن تصبح الخدمات صحية"""
        if timeout is None:
            timeout = self.config.health_check_timeout
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                health_results = asyncio.run(self.check_services_health(services))
                
                all_healthy = True
                for service in services:
                    if service not in health_results or health_results[service].get('status') != 'healthy':
                        all_healthy = False
                        break
                
                if all_healthy:
                    logger.info("All services are healthy")
                    return True
                
                logger.info("Waiting for services to become healthy...")
                time.sleep(10)
                
            except Exception as e:
                logger.error(f"Health check error: {str(e)}")
                time.sleep(10)
        
        logger.error(f"Services did not become healthy within {timeout} seconds")
        return False

class DeploymentManager:
    """مدير النشر الرئيسي"""
    
    def __init__(self, config: DeploymentConfig):
        self.config = config
        self.docker_manager = DockerManager(config)
        self.k8s_manager = KubernetesManager(config)
        self.health_checker = HealthChecker(config)
    
    async def deploy(self, services: List[str] = None) -> Dict:
        """تنفيذ النشر الكامل"""
        try:
            logger.info(f"Starting deployment to {self.config.environment}")
            
            deployment_results = {
                'timestamp': time.time(),
                'environment': self.config.environment,
                'services': services or ['frontend', 'backend', 'gateway', 'ai-services'],
                'phases': {},
                'summary': {}
            }
            
            # المرحلة 1: النسخ الاحتياطي
            if self.config.backup_before_deploy:
                logger.info("Phase 1: Creating backup...")
                backup_result = await self._create_backup()
                deployment_results['phases']['backup'] = backup_result
                
                if backup_result.get('status') != 'success':
                    logger.error("Backup failed, aborting deployment")
                    return deployment_results
            
            # المرحلة 2: تشغيل الاختبارات
            if self.config.run_tests:
                logger.info("Phase 2: Running tests...")
                test_result = await self._run_tests()
                deployment_results['phases']['tests'] = test_result
                
                if test_result.get('status') != 'success':
                    logger.error("Tests failed, aborting deployment")
                    return deployment_results
            
            # المرحلة 3: بناء الصور
            logger.info("Phase 3: Building Docker images...")
            build_results = self.docker_manager.build_images(deployment_results['services'])
            deployment_results['phases']['build'] = build_results
            
            # فحص نجاح البناء
            failed_builds = [s for s, r in build_results.items() if r.get('status') != 'success']
            if failed_builds:
                logger.error(f"Build failed for services: {failed_builds}")
                return deployment_results
            
            # المرحلة 4: رفع الصور
            logger.info("Phase 4: Pushing Docker images...")
            push_results = self.docker_manager.push_images(build_results)
            deployment_results['phases']['push'] = push_results
            
            # فحص نجاح الرفع
            failed_pushes = [s for s, r in push_results.items() if r.get('status') != 'success']
            if failed_pushes:
                logger.error(f"Push failed for services: {failed_pushes}")
                return deployment_results
            
            # المرحلة 5: النشر على Kubernetes
            logger.info("Phase 5: Deploying to Kubernetes...")
            k8s_results = self.k8s_manager.deploy_services(push_results)
            deployment_results['phases']['kubernetes'] = k8s_results
            
            # فحص نجاح النشر
            failed_deployments = [s for s, r in k8s_results.items() if r.get('status') != 'success']
            if failed_deployments:
                logger.error(f"Deployment failed for services: {failed_deployments}")
                
                # التراجع إذا كان مفعلاً
                if self.config.rollback_on_failure:
                    logger.info("Rolling back failed deployments...")
                    rollback_results = await self._rollback_services(failed_deployments)
                    deployment_results['phases']['rollback'] = rollback_results
                
                return deployment_results
            
            # المرحلة 6: فحص الصحة
            logger.info("Phase 6: Health checking...")
            health_results = await self.health_checker.check_services_health(deployment_results['services'])
            deployment_results['phases']['health_check'] = health_results
            
            # انتظار أن تصبح الخدمات صحية
            if not self.health_checker.wait_for_healthy_services(deployment_results['services']):
                logger.error("Services did not become healthy")
                
                if self.config.rollback_on_failure:
                    logger.info("Rolling back due to health check failure...")
                    rollback_results = await self._rollback_services(deployment_results['services'])
                    deployment_results['phases']['rollback'] = rollback_results
                
                return deployment_results
            
            # المرحلة 7: تنظيف الصور القديمة
            logger.info("Phase 7: Cleaning up old images...")
            cleanup_results = self.docker_manager.cleanup_old_images()
            deployment_results['phases']['cleanup'] = cleanup_results
            
            # إنشاء الملخص
            deployment_results['summary'] = self._generate_deployment_summary(deployment_results)
            
            # إرسال الإشعارات
            if self.config.notification_webhook:
                await self._send_notification(deployment_results)
            
            logger.info("Deployment completed successfully")
            return deployment_results
            
        except Exception as e:
            logger.error(f"Deployment failed: {str(e)}")
            return {
                'timestamp': time.time(),
                'environment': self.config.environment,
                'status': 'failed',
                'error': str(e)
            }
    
    async def _create_backup(self) -> Dict:
        """إنشاء نسخة احتياطية"""
        try:
            # تشغيل سكريبت النسخ الاحتياطي
            backup_cmd = [
                'python', 'scripts/backup.py',
                '--type', 'pre-deployment',
                '--environment', self.config.environment
            ]
            
            result = subprocess.run(
                backup_cmd,
                cwd=self.config.project_path,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode == 0:
                return {
                    'status': 'success',
                    'backup_time': time.time(),
                    'output': result.stdout
                }
            else:
                return {
                    'status': 'failed',
                    'error': result.stderr,
                    'output': result.stdout
                }
                
        except Exception as e:
            logger.error(f"Backup creation failed: {str(e)}")
            return {'status': 'failed', 'error': str(e)}
    
    async def _run_tests(self) -> Dict:
        """تشغيل الاختبارات"""
        try:
            # تشغيل الاختبارات
            test_cmd = [
                'python', '-m', 'pytest',
                'tests/',
                '--tb=short',
                '--maxfail=5',
                f'--junitxml=test-results-{self.config.environment}.xml'
            ]
            
            result = subprocess.run(
                test_cmd,
                cwd=self.config.project_path,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode == 0:
                return {
                    'status': 'success',
                    'test_time': time.time(),
                    'output': result.stdout
                }
            else:
                return {
                    'status': 'failed',
                    'error': result.stderr,
                    'output': result.stdout
                }
                
        except Exception as e:
            logger.error(f"Test execution failed: {str(e)}")
            return {'status': 'failed', 'error': str(e)}
    
    async def _rollback_services(self, services: List[str]) -> Dict:
        """التراجع عن نشر الخدمات"""
        try:
            rollback_results = {}
            
            for service in services:
                rollback_result = self.k8s_manager.rollback_deployment(service)
                rollback_results[service] = rollback_result
                
                if rollback_result.get('status') == 'success':
                    logger.info(f"Successfully rolled back {service}")
                else:
                    logger.error(f"Failed to rollback {service}: {rollback_result.get('error')}")
            
            return rollback_results
            
        except Exception as e:
            logger.error(f"Rollback failed: {str(e)}")
            return {'error': str(e)}
    
    def _generate_deployment_summary(self, results: Dict) -> Dict:
        """إنشاء ملخص النشر"""
        summary = {
            'status': 'success',
            'total_services': len(results.get('services', [])),
            'successful_services': 0,
            'failed_services': 0,
            'deployment_duration': 0,
            'phases_completed': len(results.get('phases', {})),
            'issues': []
        }
        
        # حساب مدة النشر
        if 'timestamp' in results:
            summary['deployment_duration'] = round(time.time() - results['timestamp'], 2)
        
        # تحليل نتائج الخدمات
        k8s_results = results.get('phases', {}).get('kubernetes', {})
        for service, result in k8s_results.items():
            if result.get('status') == 'success':
                summary['successful_services'] += 1
            else:
                summary['failed_services'] += 1
                summary['issues'].append(f"Service {service} deployment failed")
        
        # تحديد الحالة العامة
        if summary['failed_services'] > 0:
            summary['status'] = 'partial_failure' if summary['successful_services'] > 0 else 'failed'
        
        # فحص الصحة
        health_results = results.get('phases', {}).get('health_check', {})
        unhealthy_services = [s for s, r in health_results.items() if r.get('status') != 'healthy']
        if unhealthy_services:
            summary['issues'].append(f"Unhealthy services: {', '.join(unhealthy_services)}")
        
        return summary
    
    async def _send_notification(self, results: Dict):
        """إرسال إشعار النشر"""
        try:
            import aiohttp
            
            summary = results.get('summary', {})
            
            notification_data = {
                'environment': self.config.environment,
                'status': summary.get('status', 'unknown'),
                'services': results.get('services', []),
                'successful_services': summary.get('successful_services', 0),
                'failed_services': summary.get('failed_services', 0),
                'deployment_duration': summary.get('deployment_duration', 0),
                'issues': summary.get('issues', []),
                'timestamp': results.get('timestamp', time.time())
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.config.notification_webhook,
                    json=notification_data,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        logger.info("Notification sent successfully")
                    else:
                        logger.warning(f"Notification failed with status {response.status}")
                        
        except Exception as e:
            logger.error(f"Failed to send notification: {str(e)}")

async def main():
    """الدالة الرئيسية"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Deployment manager for SaaS WhatsApp AI')
    parser.add_argument('--environment', required=True, choices=['development', 'staging', 'production'])
    parser.add_argument('--services', nargs='+', help='Services to deploy')
    parser.add_argument('--skip-tests', action='store_true', help='Skip running tests')
    parser.add_argument('--skip-backup', action='store_true', help='Skip creating backup')
    parser.add_argument('--no-rollback', action='store_true', help='Disable rollback on failure')
    parser.add_argument('--output', type=str, help='Output file for results')
    
    args = parser.parse_args()
    
    # قراءة الإعدادات من متغيرات البيئة
    config = DeploymentConfig(
        environment=args.environment,
        project_path=os.getenv('PROJECT_PATH', os.getcwd()),
        docker_registry=os.getenv('DOCKER_REGISTRY', 'localhost:5000'),
        kubernetes_namespace=os.getenv('K8S_NAMESPACE', f'saas-whatsapp-{args.environment}'),
        backup_before_deploy=not args.skip_backup,
        run_tests=not args.skip_tests,
        rollback_on_failure=not args.no_rollback,
        notification_webhook=os.getenv('DEPLOYMENT_WEBHOOK'),
        health_check_timeout=int(os.getenv('HEALTH_CHECK_TIMEOUT', '300')),
        max_replicas=int(os.getenv('MAX_REPLICAS', '10')),
        min_replicas=int(os.getenv('MIN_REPLICAS', '2'))
    )
    
    deployment_manager = DeploymentManager(config)
    
    # تنفيذ النشر
    results = await deployment_manager.deploy(args.services)
    
    # حفظ النتائج
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        logger.info(f"Results saved to {args.output}")
    else:
        print(json.dumps(results, indent=2))
    
    # إنهاء البرنامج بحالة الخطأ إذا فشل النشر
    summary = results.get('summary', {})
    if summary.get('status') in ['failed', 'partial_failure']:
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())