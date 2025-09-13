# SaaS WhatsApp AI - Makefile for VMware Ubuntu 22.04
# Production-ready Docker management commands

.PHONY: help build up down restart logs clean test backup restore health security

# Default target
help:
	@echo "SaaS WhatsApp AI - Docker Management Commands"
	@echo "============================================="
	@echo "Development Commands:"
	@echo "  make dev-up          - Start development environment"
	@echo "  make dev-down        - Stop development environment"
	@echo "  make dev-logs        - View development logs"
	@echo ""
	@echo "Production Commands:"
	@echo "  make prod-build      - Build production images"
	@echo "  make prod-up         - Start production environment"
	@echo "  make prod-down       - Stop production environment"
	@echo "  make prod-restart    - Restart production services"
	@echo "  make prod-logs       - View production logs"
	@echo ""
	@echo "Database Commands:"
	@echo "  make db-migrate      - Run database migrations"
	@echo "  make db-backup       - Create database backup"
	@echo "  make db-restore      - Restore database from backup"
	@echo "  make db-reset        - Reset database (DANGER!)"
	@echo ""
	@echo "Monitoring Commands:"
	@echo "  make monitoring-up   - Start monitoring stack"
	@echo "  make monitoring-down - Stop monitoring stack"
	@echo "  make health          - Check services health"
	@echo ""
	@echo "Maintenance Commands:"
	@echo "  make clean           - Clean unused Docker resources"
	@echo "  make security        - Run security scan"
	@echo "  make test            - Run test suite"
	@echo "  make update          - Update all services"

# Development Environment
dev-up:
	@echo "Starting development environment..."
	docker-compose -f docker-compose.yml up -d postgres redis minio
	@echo "Development services started!"

dev-down:
	@echo "Stopping development environment..."
	docker-compose -f docker-compose.yml down
	@echo "Development environment stopped!"

dev-logs:
	@echo "Viewing development logs..."
	docker-compose -f docker-compose.yml logs -f

# Production Environment
prod-build:
	@echo "Building production images..."
	docker-compose -f docker-compose.yml build --no-cache
	@echo "Production images built successfully!"

prod-up:
	@echo "Starting production environment..."
	docker-compose -f docker-compose.yml up -d
	@echo "Waiting for services to be ready..."
	sleep 30
	make health
	@echo "Production environment is ready!"

prod-down:
	@echo "Stopping production environment..."
	docker-compose -f docker-compose.yml down
	@echo "Production environment stopped!"

prod-restart:
	@echo "Restarting production services..."
	docker-compose -f docker-compose.yml restart
	@echo "Services restarted!"

prod-logs:
	@echo "Viewing production logs..."
	docker-compose -f docker-compose.yml logs -f --tail=100

# Database Management
db-migrate:
	@echo "Running database migrations..."
	docker-compose -f docker-compose.yml exec backend alembic upgrade head
	@echo "Database migrations completed!"

db-backup:
	@echo "Creating database backup..."
	@mkdir -p ./backups
	docker-compose -f docker-compose.yml exec postgres pg_dump -U $${POSTGRES_USER:-saas_user} $${POSTGRES_DB:-saas_whatsapp} > ./backups/db_backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "Database backup created in ./backups/"

db-restore:
	@echo "Restoring database from backup..."
	@read -p "Enter backup file path: " backup_file; \
	docker-compose -f docker-compose.yml exec -T postgres psql -U $${POSTGRES_USER:-saas_user} -d $${POSTGRES_DB:-saas_whatsapp} < $$backup_file
	@echo "Database restored successfully!"

db-reset:
	@echo "WARNING: This will delete all data!"
	@read -p "Are you sure? (y/N): " confirm; \
	if [ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ]; then \
		docker-compose -f docker-compose.yml down -v; \
		docker-compose -f docker-compose.yml up -d postgres; \
		sleep 10; \
		make db-migrate; \
		echo "Database reset completed!"; \
	else \
		echo "Database reset cancelled."; \
	fi

# Monitoring
monitoring-up:
	@echo "Starting monitoring stack..."
	docker-compose -f docker-compose.yml up -d prometheus grafana
	@echo "Monitoring stack started!"
	@echo "Grafana: http://localhost:3001 (admin/admin123)"
	@echo "Prometheus: http://localhost:9090"

monitoring-down:
	@echo "Stopping monitoring stack..."
	docker-compose -f docker-compose.yml stop prometheus grafana
	@echo "Monitoring stack stopped!"

health:
	@echo "Checking services health..."
	@echo "=========================="
	@docker-compose -f docker-compose.yml ps
	@echo ""
	@echo "Service Health Checks:"
	@echo "----------------------"
	@docker-compose -f docker-compose.yml exec -T postgres pg_isready -U $${POSTGRES_USER:-saas_user} && echo "✓ PostgreSQL: Healthy" || echo "✗ PostgreSQL: Unhealthy"
	@docker-compose -f docker-compose.yml exec -T redis redis-cli -a $${REDIS_PASSWORD:-redis123} ping && echo "✓ Redis: Healthy" || echo "✗ Redis: Unhealthy"
	@curl -f http://localhost:8000/health > /dev/null 2>&1 && echo "✓ Backend: Healthy" || echo "✗ Backend: Unhealthy"
	@curl -f http://localhost:3000 > /dev/null 2>&1 && echo "✓ Frontend: Healthy" || echo "✗ Frontend: Unhealthy"
	@curl -f http://localhost:9000/minio/health/live > /dev/null 2>&1 && echo "✓ MinIO: Healthy" || echo "✗ MinIO: Unhealthy"

# Maintenance
clean:
	@echo "Cleaning unused Docker resources..."
	docker system prune -f
	docker volume prune -f
	docker network prune -f
	@echo "Docker cleanup completed!"

clean-all:
	@echo "WARNING: This will remove ALL Docker data!"
	@read -p "Are you sure? (y/N): " confirm; \
	if [ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ]; then \
		docker system prune -a -f --volumes; \
		echo "Complete Docker cleanup finished!"; \
	else \
		echo "Cleanup cancelled."; \
	fi

security:
	@echo "Running security scan..."
	@echo "========================"
	@echo "Checking for security vulnerabilities..."
	docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
		-v $$(pwd):/src \
		aquasec/trivy fs --security-checks vuln /src
	@echo "Security scan completed!"

test:
	@echo "Running test suite..."
	@echo "===================="
	docker-compose -f docker-compose.yml exec backend python -m pytest tests/ -v
	@echo "Tests completed!"

test-frontend:
	@echo "Running frontend tests..."
	docker-compose -f docker-compose.yml exec frontend npm test
	@echo "Frontend tests completed!"

test-integration:
	@echo "Running integration tests..."
	docker-compose -f docker-compose.yml exec backend python -m pytest tests/test_comprehensive.py -v
	@echo "Integration tests completed!"

# Performance
performance:
	@echo "Running performance tests..."
	docker-compose -f docker-compose.yml exec backend python -m pytest tests/test_performance.py -v
	@echo "Performance tests completed!"

benchmark:
	@echo "Running benchmark tests..."
	@echo "========================="
	@echo "Backend API Benchmark:"
	curl -w "@curl-format.txt" -o /dev/null -s http://localhost:8000/health
	@echo "Frontend Benchmark:"
	curl -w "@curl-format.txt" -o /dev/null -s http://localhost:3000

# Update
update:
	@echo "Updating all services..."
	docker-compose -f docker-compose.yml pull
	make prod-build
	make prod-restart
	@echo "All services updated!"

# Backup & Restore
backup-full:
	@echo "Creating full system backup..."
	@mkdir -p ./backups/full_$$(date +%Y%m%d_%H%M%S)
	make db-backup
	docker run --rm -v $$(pwd):/backup alpine tar czf /backup/backups/full_$$(date +%Y%m%d_%H%M%S)/volumes.tar.gz /var/lib/docker/volumes
	@echo "Full backup completed!"

restore-full:
	@echo "Restoring full system backup..."
	@read -p "Enter backup directory: " backup_dir; \
	make db-restore; \
	docker run --rm -v $$(pwd):/backup alpine tar xzf /backup/$$backup_dir/volumes.tar.gz -C /
	@echo "Full restore completed!"

# SSL/TLS
ssl-setup:
	@echo "Setting up SSL certificates..."
	@mkdir -p ./ssl
	openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
		-keyout ./ssl/server.key \
		-out ./ssl/server.crt \
		-subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
	@echo "SSL certificates created in ./ssl/"

# Logs
logs-backend:
	docker-compose -f docker-compose.yml logs -f backend

logs-frontend:
	docker-compose -f docker-compose.yml logs -f frontend

logs-postgres:
	docker-compose -f docker-compose.yml logs -f postgres

logs-redis:
	docker-compose -f docker-compose.yml logs -f redis

logs-celery:
	docker-compose -f docker-compose.yml logs -f celery_worker celery_beat

logs-monitoring:
	docker-compose -f docker-compose.yml logs -f prometheus grafana

# Development helpers
shell-backend:
	docker-compose -f docker-compose.yml exec backend bash

shell-frontend:
	docker-compose -f docker-compose.yml exec frontend sh

shell-postgres:
	docker-compose -f docker-compose.yml exec postgres psql -U $${POSTGRES_USER:-saas_user} -d $${POSTGRES_DB:-saas_whatsapp}

shell-redis:
	docker-compose -f docker-compose.yml exec redis redis-cli -a $${REDIS_PASSWORD:-redis123}

# Quick commands
quick-start: prod-up
quick-stop: prod-down
quick-restart: prod-restart
quick-logs: prod-logs
quick-health: health

# VMware specific commands
vmware-setup:
	@echo "Setting up VMware environment..."
	@echo "==============================="
	@echo "1. Updating system packages..."
	sudo apt update && sudo apt upgrade -y
	@echo "2. Installing Docker..."
	curl -fsSL https://get.docker.com -o get-docker.sh
	sh get-docker.sh
	sudo usermod -aG docker $$USER
	@echo "3. Installing Docker Compose..."
	sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$$(uname -s)-$$(uname -m)" -o /usr/local/bin/docker-compose
	sudo chmod +x /usr/local/bin/docker-compose
	@echo "4. Setting up firewall..."
	sudo ufw allow 22/tcp
	sudo ufw allow 80/tcp
	sudo ufw allow 443/tcp
	sudo ufw allow 3000/tcp
	sudo ufw allow 8000/tcp
	sudo ufw --force enable
	@echo "VMware setup completed! Please reboot and run 'make prod-up'"

vmware-status:
	@echo "VMware Environment Status"
	@echo "========================="
	@echo "System Info:"
	uname -a
	@echo ""
	@echo "Docker Version:"
	docker --version
	@echo ""
	@echo "Docker Compose Version:"
	docker-compose --version
	@echo ""
	@echo "Available Memory:"
	free -h
	@echo ""
	@echo "Disk Usage:"
	df -h
	@echo ""
	@echo "Network Interfaces:"
	ip addr show

# Environment management
env-check:
	@echo "Checking environment configuration..."
	@echo "===================================="
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found! Copy .env.example to .env and configure it."; \
		exit 1; \
	else \
		echo "✅ .env file found"; \
	fi
	@echo "Environment variables loaded:"
	@grep -v '^#' .env | grep -v '^$$' | wc -l | xargs echo "Variables count:"

env-validate:
	@echo "Validating environment configuration..."
	@python3 -c "\
import os; \
from dotenv import load_dotenv; \
load_dotenv(); \
required_vars = ['POSTGRES_PASSWORD', 'REDIS_PASSWORD', 'JWT_SECRET', 'OPENAI_API_KEY']; \
missing = [var for var in required_vars if not os.getenv(var)]; \
print('✅ All required variables set' if not missing else f'❌ Missing: {missing}')"

# Install dependencies
install-deps:
	@echo "Installing system dependencies..."
	sudo apt update
	sudo apt install -y curl wget git python3 python3-pip nodejs npm
	pip3 install python-dotenv
	@echo "Dependencies installed!"

# Create curl format file for benchmarks
curl-format.txt:
	@echo "Creating curl format file..."
	@cat > curl-format.txt << 'EOF'
     time_namelookup:  %{time_namelookup}s\n
        time_connect:  %{time_connect}s\n
     time_appconnect:  %{time_appconnact}s\n
    time_pretransfer:  %{time_pretransfer}s\n
       time_redirect:  %{time_redirect}s\n
  time_starttransfer:  %{time_starttransfer}s\n
                     ----------\n
          time_total:  %{time_total}s\n
EOF