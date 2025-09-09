#!/bin/bash

# SaaS AI WhatsApp - Development Setup Script
# This script sets up the development environment

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

check_system_requirements() {
    log_info "Checking system requirements..."
    
    # Check OS
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        OS="linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
    elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
        OS="windows"
    else
        log_error "Unsupported operating system: $OSTYPE"
        exit 1
    fi
    
    log_success "Operating system: $OS"
}

install_docker() {
    if command -v docker &> /dev/null; then
        log_success "Docker is already installed"
        docker --version
    else
        log_info "Installing Docker..."
        
        case $OS in
            "linux")
                curl -fsSL https://get.docker.com -o get-docker.sh
                sudo sh get-docker.sh
                sudo usermod -aG docker $USER
                rm get-docker.sh
                ;;
            "macos")
                log_warning "Please install Docker Desktop for Mac from https://docs.docker.com/docker-for-mac/install/"
                ;;
            "windows")
                log_warning "Please install Docker Desktop for Windows from https://docs.docker.com/docker-for-windows/install/"
                ;;
        esac
        
        log_success "Docker installation completed"
    fi
}

install_docker_compose() {
    if command -v docker-compose &> /dev/null; then
        log_success "Docker Compose is already installed"
        docker-compose --version
    else
        log_info "Installing Docker Compose..."
        
        case $OS in
            "linux")
                sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
                sudo chmod +x /usr/local/bin/docker-compose
                ;;
            "macos"|"windows")
                log_info "Docker Compose is included with Docker Desktop"
                ;;
        esac
        
        log_success "Docker Compose installation completed"
    fi
}

install_node() {
    if command -v node &> /dev/null; then
        NODE_VERSION=$(node --version)
        log_success "Node.js is already installed: $NODE_VERSION"
        
        # Check if version is 18 or higher
        MAJOR_VERSION=$(echo $NODE_VERSION | cut -d'.' -f1 | sed 's/v//')
        if [ "$MAJOR_VERSION" -lt 18 ]; then
            log_warning "Node.js version 18 or higher is recommended. Current: $NODE_VERSION"
        fi
    else
        log_info "Installing Node.js..."
        
        case $OS in
            "linux")
                curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
                sudo apt-get install -y nodejs
                ;;
            "macos")
                if command -v brew &> /dev/null; then
                    brew install node@18
                else
                    log_warning "Please install Node.js 18 from https://nodejs.org/"
                fi
                ;;
            "windows")
                log_warning "Please install Node.js 18 from https://nodejs.org/"
                ;;
        esac
        
        log_success "Node.js installation completed"
    fi
}

install_python() {
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version)
        log_success "Python is already installed: $PYTHON_VERSION"
        
        # Check if version is 3.11 or higher
        PYTHON_MAJOR=$(python3 -c "import sys; print(sys.version_info.major)")
        PYTHON_MINOR=$(python3 -c "import sys; print(sys.version_info.minor)")
        
        if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 11 ]; then
            log_warning "Python 3.11 or higher is recommended. Current: $PYTHON_VERSION"
        fi
    else
        log_info "Installing Python..."
        
        case $OS in
            "linux")
                sudo apt-get update
                sudo apt-get install -y python3.11 python3.11-pip python3.11-venv
                ;;
            "macos")
                if command -v brew &> /dev/null; then
                    brew install python@3.11
                else
                    log_warning "Please install Python 3.11 from https://www.python.org/"
                fi
                ;;
            "windows")
                log_warning "Please install Python 3.11 from https://www.python.org/"
                ;;
        esac
        
        log_success "Python installation completed"
    fi
}

install_git() {
    if command -v git &> /dev/null; then
        GIT_VERSION=$(git --version)
        log_success "Git is already installed: $GIT_VERSION"
    else
        log_info "Installing Git..."
        
        case $OS in
            "linux")
                sudo apt-get update
                sudo apt-get install -y git
                ;;
            "macos")
                if command -v brew &> /dev/null; then
                    brew install git
                else
                    log_warning "Please install Git from https://git-scm.com/"
                fi
                ;;
            "windows")
                log_warning "Please install Git from https://git-scm.com/"
                ;;
        esac
        
        log_success "Git installation completed"
    fi
}

setup_environment_file() {
    log_info "Setting up environment file..."
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            log_success "Created .env file from .env.example"
            log_warning "Please edit .env file with your actual configuration values"
        else
            log_error ".env.example file not found"
            exit 1
        fi
    else
        log_success ".env file already exists"
    fi
}

install_dependencies() {
    log_info "Installing project dependencies..."
    
    # Install frontend dependencies
    if [ -f "frontend/package.json" ]; then
        log_info "Installing frontend dependencies..."
        cd frontend
        npm install
        cd ..
        log_success "Frontend dependencies installed"
    fi
    
    # Install backend dependencies
    if [ -f "backend/requirements.txt" ]; then
        log_info "Installing backend dependencies..."
        cd backend
        
        # Create virtual environment if it doesn't exist
        if [ ! -d "venv" ]; then
            python3 -m venv venv
        fi
        
        # Activate virtual environment and install dependencies
        source venv/bin/activate
        pip install --upgrade pip
        pip install -r requirements.txt
        deactivate
        
        cd ..
        log_success "Backend dependencies installed"
    fi
    
    # Install AI services dependencies
    if [ -f "packages/ai-services/package.json" ]; then
        log_info "Installing AI services dependencies..."
        cd packages/ai-services
        npm install
        cd ../..
        log_success "AI services dependencies installed"
    fi
    
    # Install Gateway dependencies
    if [ -f "packages/gateway/package.json" ]; then
        log_info "Installing Gateway dependencies..."
        cd packages/gateway
        npm install
        cd ../..
        log_success "Gateway dependencies installed"
    fi
}

setup_database() {
    log_info "Setting up database..."
    
    # Create data directory
    mkdir -p backend/data
    
    # Run database migrations
    cd backend
    if [ -d "venv" ]; then
        source venv/bin/activate
        python -m alembic upgrade head
        deactivate
    else
        log_warning "Virtual environment not found. Please run migrations manually."
    fi
    cd ..
    
    log_success "Database setup completed"
}

create_directories() {
    log_info "Creating necessary directories..."
    
    # Create directories for uploads, logs, etc.
    mkdir -p packages/gateway/sessions
    mkdir -p packages/gateway/uploads
    mkdir -p packages/gateway/logs
    mkdir -p packages/ai-services/data
    mkdir -p packages/ai-services/logs
    mkdir -p backend/logs
    mkdir -p backups
    
    log_success "Directories created"
}

show_next_steps() {
    log_success "Setup completed successfully!"
    echo ""
    log_info "Next steps:"
    echo "  1. Edit .env file with your configuration"
    echo "  2. Start development environment: make dev"
    echo "  3. Or use Docker: docker-compose -f docker-compose.dev.yml up"
    echo ""
    log_info "Available commands:"
    echo "  make help          - Show all available commands"
    echo "  make dev           - Start development environment"
    echo "  make test          - Run all tests"
    echo "  make logs          - Show logs from all services"
    echo ""
    log_info "Service URLs (after starting):"
    echo "  Frontend: http://localhost:3000"
    echo "  Backend API: http://localhost:8000"
    echo "  AI Services: http://localhost:3002"
    echo "  WhatsApp Gateway: http://localhost:3001"
    echo "  Nginx Proxy: http://localhost:80"
}

# Main setup process
main() {
    log_info "Starting SaaS AI WhatsApp development setup..."
    
    check_system_requirements
    install_git
    install_docker
    install_docker_compose
    install_node
    install_python
    setup_environment_file
    create_directories
    install_dependencies
    setup_database
    show_next_steps
}

# Handle script arguments
case "$1" in
    "help"|"--help"|"-h")
        echo "SaaS AI WhatsApp - Development Setup Script"
        echo "This script sets up the development environment"
        echo ""
        echo "Usage: $0 [option]"
        echo "  No arguments: Run full setup"
        echo "  help: Show this help message"
        exit 0
        ;;
    *)
        main
        ;;
esac