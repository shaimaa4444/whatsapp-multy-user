# SaaS AI WhatsApp - Makefile
# Development and deployment automation

.PHONY: help install dev build test clean deploy logs status stop restart

# Default target
help:
	@echo "SaaS AI WhatsApp - Available Commands:"
	@echo ""
	@echo "Development:"
	@echo "  make install     - Install all dependencies"
	@echo "  make dev         - Start development environment"
	@echo "  make dev-build   - Build and start development environment"
	@echo "  make logs        - Show logs from all services"
	@echo "  make status      - Show status of all services"
	@echo ""
	@echo "Testing:"
	@echo "  make test        - Run all tests"
	@echo "  make test-frontend - Run frontend tests"
	@echo "  make test-backend  - Run backend tests"
	@echo "  make test-ai       - Run AI services tests"
	@echo "  make test-gateway  - Run gateway tests"
	@echo ""
	@echo "Production:"
	@echo "  make build       - Build production images"
	@echo "  make deploy      - Deploy to production"
	@echo "  make prod        - Start production environment"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean       - Clean up containers and images"
	@echo "  make stop        - Stop all services"
	@echo "  make restart     - Restart all services"
	@echo "  make reset       - Reset development environment"
	@echo ""
	@echo "Database:"
	@echo "  make db-migrate  - Run database migrations"
	@echo "  make db-seed     - Seed database with sample data"
	@echo "  make db-reset    - Reset database"

# Development Commands
install:
	@echo "Installing dependencies..."
	cd frontend && npm install
	cd backend && pip install -r requirements.txt
	cd packages/ai-services && npm install
	cd packages/gateway && npm install
	@echo "Dependencies installed successfully!"

dev:
	@echo "Starting development environment..."
	docker-compose -f docker-compose.dev.yml up

dev-build:
	@echo "Building and starting development environment..."
	docker-compose -f docker-compose.dev.yml up --build

dev-detached:
	@echo "Starting development environment in background..."
	docker-compose -f docker-compose.dev.yml up -d

logs:
	@echo "Showing logs from all services..."
	docker-compose -f docker-compose.dev.yml logs -f

logs-frontend:
	docker-compose -f docker-compose.dev.yml logs -f frontend-dev

logs-backend:
	docker-compose -f docker-compose.dev.yml logs -f backend-dev

logs-ai:
	docker-compose -f docker-compose.dev.yml logs -f ai-services-dev

logs-gateway:
	docker-compose -f docker-compose.dev.yml logs -f gateway-dev

status:
	@echo "Service status:"
	docker-compose -f docker-compose.dev.yml ps

# Testing Commands
test:
	@echo "Running all tests..."
	make test-frontend
	make test-backend
	make test-ai
	make test-gateway

test-frontend:
	@echo "Running frontend tests..."
	cd frontend && npm test

test-backend:
	@echo "Running backend tests..."
	cd backend && python -m pytest

test-ai:
	@echo "Running AI services tests..."
	cd packages/ai-services && npm test

test-gateway:
	@echo "Running gateway tests..."
	cd packages/gateway && npm test

# Production Commands
build:
	@echo "Building production images..."
	docker-compose build

prod:
	@echo "Starting production environment..."
	docker-compose up -d

prod-logs:
	@echo "Showing production logs..."
	docker-compose logs -f

deploy:
	@echo "Deploying to production..."
	@echo "Make sure you have set all environment variables!"
	docker-compose pull
	docker-compose up -d
	docker system prune -f

# Maintenance Commands
stop:
	@echo "Stopping all services..."
	docker-compose -f docker-compose.dev.yml down
	docker-compose down

restart:
	@echo "Restarting all services..."
	make stop
	make dev-detached

clean:
	@echo "Cleaning up containers and images..."
	docker-compose -f docker-compose.dev.yml down -v --rmi all
	docker-compose down -v --rmi all
	docker system prune -f
	docker volume prune -f

reset:
	@echo "Resetting development environment..."
	make clean
	make dev-build

# Database Commands
db-migrate:
	@echo "Running database migrations..."
	cd backend && python -m alembic upgrade head

db-seed:
	@echo "Seeding database with sample data..."
	cd backend && python scripts/seed_data.py

db-reset:
	@echo "Resetting database..."
	cd backend && rm -f data/saas_ai_whatsapp.db
	make db-migrate
	make db-seed

# Utility Commands
shell-frontend:
	docker-compose -f docker-compose.dev.yml exec frontend-dev sh

shell-backend:
	docker-compose -f docker-compose.dev.yml exec backend-dev bash

shell-ai:
	docker-compose -f docker-compose.dev.yml exec ai-services-dev sh

shell-gateway:
	docker-compose -f docker-compose.dev.yml exec gateway-dev sh

shell-redis:
	docker-compose -f docker-compose.dev.yml exec redis redis-cli

# Health Checks
health:
	@echo "Checking service health..."
	@echo "Frontend: $$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/api/health || echo "DOWN")"
	@echo "Backend: $$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health || echo "DOWN")"
	@echo "AI Services: $$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3002/health || echo "DOWN")"
	@echo "Gateway: $$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3001/health || echo "DOWN")"

# Security
security-scan:
	@echo "Running security scans..."
	docker run --rm -v $$(pwd):/app aquasec/trivy fs /app

# Backup
backup:
	@echo "Creating backup..."
	mkdir -p backups
	cp -r backend/data backups/data-$$(date +%Y%m%d-%H%M%S)
	docker-compose -f docker-compose.dev.yml exec redis redis-cli BGSAVE

# Documentation
docs:
	@echo "Generating documentation..."
	cd backend && python -m pydoc -w app
	cd packages/ai-services && npm run docs
	cd packages/gateway && npm run docs