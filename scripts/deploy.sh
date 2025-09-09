#!/bin/bash

# SaaS AI WhatsApp - Deployment Script
# This script automates the deployment process

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="saas-ai-whatsapp"
DOCKER_REGISTRY="ghcr.io"
GIT_REPO="$(git config --get remote.origin.url)"
BRANCH="${1:-main}"
ENVIRONMENT="${2:-production}"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_requirements() {
    log_info "Checking deployment requirements..."
    
    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    # Check if Docker Compose is installed
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
    
    # Check if Git is installed
    if ! command -v git &> /dev/null; then
        log_error "Git is not installed or not in PATH"
        exit 1
    fi
    
    # Check if .env file exists
    if [ ! -f ".env" ]; then
        log_error ".env file not found. Please create it from .env.example"
        exit 1
    fi
    
    log_success "All requirements satisfied"
}

backup_data() {
    log_info "Creating backup..."
    
    BACKUP_DIR="backups/$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$BACKUP_DIR"
    
    # Backup database
    if [ -f "backend/data/saas_ai_whatsapp.db" ]; then
        cp "backend/data/saas_ai_whatsapp.db" "$BACKUP_DIR/"
        log_success "Database backed up"
    fi
    
    # Backup Redis data
    if docker-compose ps redis | grep -q "Up"; then
        docker-compose exec -T redis redis-cli BGSAVE
        log_success "Redis data backed up"
    fi
    
    # Backup uploads
    if [ -d "packages/gateway/uploads" ]; then
        cp -r "packages/gateway/uploads" "$BACKUP_DIR/"
        log_success "Uploads backed up"
    fi
    
    log_success "Backup created at $BACKUP_DIR"
}

pull_latest_code() {
    log_info "Pulling latest code from $BRANCH branch..."
    
    git fetch origin
    git checkout "$BRANCH"
    git pull origin "$BRANCH"
    
    log_success "Code updated successfully"
}

build_images() {
    log_info "Building Docker images..."
    
    if [ "$ENVIRONMENT" = "development" ]; then
        docker-compose -f docker-compose.dev.yml build --no-cache
    else
        docker-compose build --no-cache
    fi
    
    log_success "Images built successfully"
}

run_tests() {
    log_info "Running tests..."
    
    # Run backend tests
    log_info "Running backend tests..."
    cd backend
    python -m pytest --tb=short
    cd ..
    
    # Run frontend tests (if available)
    if [ -f "frontend/package.json" ]; then
        log_info "Running frontend tests..."
        cd frontend
        npm test -- --watchAll=false
        cd ..
    fi
    
    log_success "All tests passed"
}

deploy_services() {
    log_info "Deploying services..."
    
    # Stop existing services
    if [ "$ENVIRONMENT" = "development" ]; then
        docker-compose -f docker-compose.dev.yml down
    else
        docker-compose down
    fi
    
    # Start new services
    if [ "$ENVIRONMENT" = "development" ]; then
        docker-compose -f docker-compose.dev.yml up -d
    else
        docker-compose up -d
    fi
    
    log_success "Services deployed successfully"
}

wait_for_services() {
    log_info "Waiting for services to be ready..."
    
    # Wait for backend
    for i in {1..30}; do
        if curl -f http://localhost:8000/health &> /dev/null; then
            log_success "Backend is ready"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "Backend failed to start"
            exit 1
        fi
        sleep 2
    done
    
    # Wait for frontend
    for i in {1..30}; do
        if curl -f http://localhost:3000 &> /dev/null; then
            log_success "Frontend is ready"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "Frontend failed to start"
            exit 1
        fi
        sleep 2
    done
    
    # Wait for AI services
    for i in {1..30}; do
        if curl -f http://localhost:3002/health &> /dev/null; then
            log_success "AI Services are ready"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "AI Services failed to start"
            exit 1
        fi
        sleep 2
    done
    
    # Wait for Gateway
    for i in {1..30}; do
        if curl -f http://localhost:3001/health &> /dev/null; then
            log_success "Gateway is ready"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "Gateway failed to start"
            exit 1
        fi
        sleep 2
    done
}

run_migrations() {
    log_info "Running database migrations..."
    
    if [ "$ENVIRONMENT" = "development" ]; then
        docker-compose -f docker-compose.dev.yml exec -T backend-dev python -m alembic upgrade head
    else
        docker-compose exec -T backend python -m alembic upgrade head
    fi
    
    log_success "Migrations completed"
}

cleanup() {
    log_info "Cleaning up unused Docker resources..."
    
    docker system prune -f
    docker volume prune -f
    
    log_success "Cleanup completed"
}

show_status() {
    log_info "Deployment Status:"
    
    if [ "$ENVIRONMENT" = "development" ]; then
        docker-compose -f docker-compose.dev.yml ps
    else
        docker-compose ps
    fi
    
    echo ""
    log_info "Service URLs:"
    echo "  Frontend: http://localhost:3000"
    echo "  Backend API: http://localhost:8000"
    echo "  AI Services: http://localhost:3002"
    echo "  WhatsApp Gateway: http://localhost:3001"
    echo "  Nginx Proxy: http://localhost:80"
    
    if [ "$ENVIRONMENT" = "development" ]; then
        echo "  Database Admin: http://localhost:8080"
    fi
}

# Main deployment process
main() {
    log_info "Starting deployment of $APP_NAME to $ENVIRONMENT environment..."
    
    check_requirements
    
    if [ "$ENVIRONMENT" = "production" ]; then
        backup_data
    fi
    
    pull_latest_code
    build_images
    
    if [ "$ENVIRONMENT" = "production" ]; then
        run_tests
    fi
    
    deploy_services
    wait_for_services
    run_migrations
    cleanup
    show_status
    
    log_success "Deployment completed successfully!"
    log_info "Application is now running at http://localhost"
}

# Handle script arguments
case "$1" in
    "help"|"--help"|"-h")
        echo "Usage: $0 [branch] [environment]"
        echo "  branch: Git branch to deploy (default: main)"
        echo "  environment: deployment environment (development|production, default: production)"
        echo ""
        echo "Examples:"
        echo "  $0                    # Deploy main branch to production"
        echo "  $0 develop           # Deploy develop branch to production"
        echo "  $0 main development   # Deploy main branch to development"
        exit 0
        ;;
    *)
        main
        ;;
esac