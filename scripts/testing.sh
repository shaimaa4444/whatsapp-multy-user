#!/bin/bash

# SaaS AI WhatsApp - Comprehensive Testing Script
# This script runs all tests, code quality checks, and generates test reports

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
REPORT_DIR="test-reports"
DATE=$(date +%Y%m%d_%H%M%S)
REPORT_FILE="$REPORT_DIR/test_report_$DATE.md"
COVERAGE_THRESHOLD=80
TEST_TIMEOUT=300  # 5 minutes

# Test results tracking
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0
SKIPPED_TESTS=0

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

log_test() {
    echo -e "${CYAN}[TEST]${NC} $1"
}

log_coverage() {
    echo -e "${PURPLE}[COVERAGE]${NC} $1"
}

check_requirements() {
    log_info "Checking testing requirements..."
    
    local missing_tools=()
    
    # Check for required tools
    command -v node >/dev/null 2>&1 || missing_tools+=("node")
    command -v npm >/dev/null 2>&1 || missing_tools+=("npm")
    command -v python >/dev/null 2>&1 || missing_tools+=("python")
    command -v pip >/dev/null 2>&1 || missing_tools+=("pip")
    
    if [ ${#missing_tools[@]} -ne 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        log_info "Please install missing tools and try again"
        exit 1
    fi
    
    log_success "All required tools are available"
}

setup_test_environment() {
    log_info "Setting up test environment..."
    
    # Create test reports directory
    mkdir -p "$REPORT_DIR"
    mkdir -p "$REPORT_DIR/coverage"
    mkdir -p "$REPORT_DIR/screenshots"
    
    # Initialize test report
    cat > "$REPORT_FILE" << EOF
# Test Report

**Date:** $(date)
**Project:** SaaS AI WhatsApp
**Test Suite:** Comprehensive Testing

## Executive Summary

This report contains the results of comprehensive testing including unit tests, integration tests, and code quality checks.

## Test Results Overview

| Component | Tests | Passed | Failed | Skipped | Coverage |
|-----------|-------|--------|--------|---------|----------|

EOF
    
    log_success "Test environment setup completed"
}

install_test_dependencies() {
    log_info "Installing test dependencies..."
    
    # Install Node.js test dependencies
    if [ -d "frontend" ]; then
        log_info "Installing frontend test dependencies..."
        cd frontend
        if [ ! -d "node_modules" ]; then
            npm install
        fi
        
        # Install additional test tools if not present
        npm list jest >/dev/null 2>&1 || npm install --save-dev jest
        npm list @testing-library/react >/dev/null 2>&1 || npm install --save-dev @testing-library/react @testing-library/jest-dom
        npm list cypress >/dev/null 2>&1 || npm install --save-dev cypress
        
        cd ..
    fi
    
    # Install AI Services test dependencies
    if [ -d "packages/ai-services" ]; then
        log_info "Installing AI services test dependencies..."
        cd packages/ai-services
        if [ ! -d "node_modules" ]; then
            npm install
        fi
        
        npm list jest >/dev/null 2>&1 || npm install --save-dev jest
        npm list supertest >/dev/null 2>&1 || npm install --save-dev supertest
        
        cd ../..
    fi
    
    # Install Gateway test dependencies
    if [ -d "packages/gateway" ]; then
        log_info "Installing gateway test dependencies..."
        cd packages/gateway
        if [ ! -d "node_modules" ]; then
            npm install
        fi
        
        npm list jest >/dev/null 2>&1 || npm install --save-dev jest
        npm list supertest >/dev/null 2>&1 || npm install --save-dev supertest
        
        cd ../..
    fi
    
    # Install Python test dependencies
    if [ -d "backend" ]; then
        log_info "Installing backend test dependencies..."
        cd backend
        
        pip show pytest >/dev/null 2>&1 || pip install pytest
        pip show pytest-cov >/dev/null 2>&1 || pip install pytest-cov
        pip show pytest-asyncio >/dev/null 2>&1 || pip install pytest-asyncio
        pip show httpx >/dev/null 2>&1 || pip install httpx
        pip show factory-boy >/dev/null 2>&1 || pip install factory-boy
        
        cd ..
    fi
    
    log_success "Test dependencies installed"
}

run_frontend_tests() {
    log_test "Running frontend tests..."
    
    if [ ! -d "frontend" ]; then
        log_warning "Frontend directory not found - skipping frontend tests"
        return
    fi
    
    cd frontend
    
    echo "### Frontend Tests" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    # Run Jest tests
    log_info "Running Jest unit tests..."
    echo "#### Unit Tests (Jest)" >> "../$REPORT_FILE"
    echo "\`\`\`" >> "../$REPORT_FILE"
    
    local jest_exit_code=0
    if timeout $TEST_TIMEOUT npm test -- --coverage --watchAll=false --passWithNoTests >> "../$REPORT_FILE" 2>&1; then
        log_success "Frontend unit tests passed"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        jest_exit_code=$?
        log_error "Frontend unit tests failed"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo "\`\`\`" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    # Copy coverage report if available
    if [ -d "coverage" ]; then
        cp -r coverage/* "../$REPORT_DIR/coverage/frontend/" 2>/dev/null || true
        log_coverage "Frontend coverage report saved"
    fi
    
    # Run ESLint
    log_info "Running ESLint code quality checks..."
    echo "#### Code Quality (ESLint)" >> "../$REPORT_FILE"
    echo "\`\`\`" >> "../$REPORT_FILE"
    
    if npm run lint >> "../$REPORT_FILE" 2>&1; then
        log_success "Frontend ESLint checks passed"
    else
        log_warning "Frontend ESLint issues found"
    fi
    
    echo "\`\`\`" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    # Run build test
    log_info "Testing frontend build..."
    echo "#### Build Test" >> "../$REPORT_FILE"
    echo "\`\`\`" >> "../$REPORT_FILE"
    
    if timeout $TEST_TIMEOUT npm run build >> "../$REPORT_FILE" 2>&1; then
        log_success "Frontend build test passed"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        log_error "Frontend build test failed"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo "\`\`\`" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    cd ..
}

run_backend_tests() {
    log_test "Running backend tests..."
    
    if [ ! -d "backend" ]; then
        log_warning "Backend directory not found - skipping backend tests"
        return
    fi
    
    cd backend
    
    echo "### Backend Tests" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    # Run pytest
    log_info "Running pytest unit and integration tests..."
    echo "#### Unit & Integration Tests (pytest)" >> "../$REPORT_FILE"
    echo "\`\`\`" >> "../$REPORT_FILE"
    
    local pytest_exit_code=0
    if timeout $TEST_TIMEOUT python -m pytest tests/ -v --cov=app --cov-report=html --cov-report=term >> "../$REPORT_FILE" 2>&1; then
        log_success "Backend tests passed"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        pytest_exit_code=$?
        log_error "Backend tests failed"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo "\`\`\`" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    # Copy coverage report if available
    if [ -d "htmlcov" ]; then
        mkdir -p "../$REPORT_DIR/coverage/backend"
        cp -r htmlcov/* "../$REPORT_DIR/coverage/backend/" 2>/dev/null || true
        log_coverage "Backend coverage report saved"
    fi
    
    # Run flake8 for code quality
    log_info "Running flake8 code quality checks..."
    echo "#### Code Quality (flake8)" >> "../$REPORT_FILE"
    echo "\`\`\`" >> "../$REPORT_FILE"
    
    if command -v flake8 >/dev/null 2>&1; then
        if flake8 app/ --max-line-length=88 --extend-ignore=E203,W503 >> "../$REPORT_FILE" 2>&1; then
            log_success "Backend flake8 checks passed"
        else
            log_warning "Backend flake8 issues found"
        fi
    else
        echo "flake8 not installed - skipping code quality check" >> "../$REPORT_FILE"
        log_warning "flake8 not installed"
    fi
    
    echo "\`\`\`" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    # Run mypy for type checking
    log_info "Running mypy type checking..."
    echo "#### Type Checking (mypy)" >> "../$REPORT_FILE"
    echo "\`\`\`" >> "../$REPORT_FILE"
    
    if command -v mypy >/dev/null 2>&1; then
        if mypy app/ --ignore-missing-imports >> "../$REPORT_FILE" 2>&1; then
            log_success "Backend mypy checks passed"
        else
            log_warning "Backend mypy issues found"
        fi
    else
        echo "mypy not installed - skipping type checking" >> "../$REPORT_FILE"
        log_warning "mypy not installed"
    fi
    
    echo "\`\`\`" >> "../$REPORT_FILE"
    echo "" >> "../$REPORT_FILE"
    
    cd ..
}

run_ai_services_tests() {
    log_test "Running AI services tests..."
    
    if [ ! -d "packages/ai-services" ]; then
        log_warning "AI services directory not found - skipping AI services tests"
        return
    fi
    
    cd packages/ai-services
    
    echo "### AI Services Tests" >> "../../$REPORT_FILE"
    echo "" >> "../../$REPORT_FILE"
    
    # Run Jest tests
    log_info "Running AI services Jest tests..."
    echo "#### Unit Tests (Jest)" >> "../../$REPORT_FILE"
    echo "\`\`\`" >> "../../$REPORT_FILE"
    
    if timeout $TEST_TIMEOUT npm test -- --coverage --watchAll=false --passWithNoTests >> "../../$REPORT_FILE" 2>&1; then
        log_success "AI services tests passed"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        log_error "AI services tests failed"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo "\`\`\`" >> "../../$REPORT_FILE"
    echo "" >> "../../$REPORT_FILE"
    
    # Copy coverage report if available
    if [ -d "coverage" ]; then
        mkdir -p "../../$REPORT_DIR/coverage/ai-services"
        cp -r coverage/* "../../$REPORT_DIR/coverage/ai-services/" 2>/dev/null || true
        log_coverage "AI services coverage report saved"
    fi
    
    # Run ESLint
    log_info "Running AI services ESLint checks..."
    echo "#### Code Quality (ESLint)" >> "../../$REPORT_FILE"
    echo "\`\`\`" >> "../../$REPORT_FILE"
    
    if npm run lint >> "../../$REPORT_FILE" 2>&1; then
        log_success "AI services ESLint checks passed"
    else
        log_warning "AI services ESLint issues found"
    fi
    
    echo "\`\`\`" >> "../../$REPORT_FILE"
    echo "" >> "../../$REPORT_FILE"
    
    cd ../..
}

run_gateway_tests() {
    log_test "Running gateway tests..."
    
    if [ ! -d "packages/gateway" ]; then
        log_warning "Gateway directory not found - skipping gateway tests"
        return
    fi
    
    cd packages/gateway
    
    echo "### Gateway Tests" >> "../../$REPORT_FILE"
    echo "" >> "../../$REPORT_FILE"
    
    # Run Jest tests
    log_info "Running gateway Jest tests..."
    echo "#### Unit Tests (Jest)" >> "../../$REPORT_FILE"
    echo "\`\`\`" >> "../../$REPORT_FILE"
    
    if timeout $TEST_TIMEOUT npm test -- --coverage --watchAll=false --passWithNoTests >> "../../$REPORT_FILE" 2>&1; then
        log_success "Gateway tests passed"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        log_error "Gateway tests failed"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo "\`\`\`" >> "../../$REPORT_FILE"
    echo "" >> "../../$REPORT_FILE"
    
    # Copy coverage report if available
    if [ -d "coverage" ]; then
        mkdir -p "../../$REPORT_DIR/coverage/gateway"
        cp -r coverage/* "../../$REPORT_DIR/coverage/gateway/" 2>/dev/null || true
        log_coverage "Gateway coverage report saved"
    fi
    
    # Run ESLint
    log_info "Running gateway ESLint checks..."
    echo "#### Code Quality (ESLint)" >> "../../$REPORT_FILE"
    echo "\`\`\`" >> "../../$REPORT_FILE"
    
    if npm run lint >> "../../$REPORT_FILE" 2>&1; then
        log_success "Gateway ESLint checks passed"
    else
        log_warning "Gateway ESLint issues found"
    fi
    
    echo "\`\`\`" >> "../../$REPORT_FILE"
    echo "" >> "../../$REPORT_FILE"
    
    cd ../..
}

run_integration_tests() {
    log_test "Running integration tests..."
    
    echo "### Integration Tests" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Check if services are running
    log_info "Checking if services are running for integration tests..."
    
    local services_running=true
    local service_urls=(
        "http://localhost:3000"  # Frontend
        "http://localhost:8000"  # Backend
        "http://localhost:3002"  # AI Services
        "http://localhost:3001"  # Gateway
    )
    
    echo "#### Service Connectivity Tests" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    for url in "${service_urls[@]}"; do
        local service_name=$(echo "$url" | sed 's/.*://')
        
        if curl -s -f "$url/health" >/dev/null 2>&1 || curl -s -f "$url" >/dev/null 2>&1; then
            echo "✓ Service at $url is accessible" >> "$REPORT_FILE"
            log_success "Service at $url is accessible"
        else
            echo "✗ Service at $url is not accessible" >> "$REPORT_FILE"
            log_warning "Service at $url is not accessible"
            services_running=false
        fi
    done
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    if [ "$services_running" = true ]; then
        log_success "All services are running - integration tests can proceed"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        log_warning "Some services are not running - integration tests may fail"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    # Run API integration tests
    if [ -f "tests/integration/api_tests.py" ]; then
        log_info "Running API integration tests..."
        echo "#### API Integration Tests" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        if timeout $TEST_TIMEOUT python -m pytest tests/integration/api_tests.py -v >> "$REPORT_FILE" 2>&1; then
            log_success "API integration tests passed"
            PASSED_TESTS=$((PASSED_TESTS + 1))
        else
            log_error "API integration tests failed"
            FAILED_TESTS=$((FAILED_TESTS + 1))
        fi
        TOTAL_TESTS=$((TOTAL_TESTS + 1))
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    fi
}

run_e2e_tests() {
    log_test "Running end-to-end tests..."
    
    echo "### End-to-End Tests" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Run Cypress E2E tests if available
    if [ -d "frontend/cypress" ] || [ -d "e2e" ]; then
        log_info "Running Cypress E2E tests..."
        
        echo "#### Cypress E2E Tests" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        cd frontend 2>/dev/null || cd .
        
        if command -v cypress >/dev/null 2>&1 || npm list cypress >/dev/null 2>&1; then
            if timeout $((TEST_TIMEOUT * 2)) npx cypress run --headless >> "../$REPORT_FILE" 2>&1; then
                log_success "Cypress E2E tests passed"
                PASSED_TESTS=$((PASSED_TESTS + 1))
            else
                log_error "Cypress E2E tests failed"
                FAILED_TESTS=$((FAILED_TESTS + 1))
            fi
            TOTAL_TESTS=$((TOTAL_TESTS + 1))
            
            # Copy screenshots if available
            if [ -d "cypress/screenshots" ]; then
                cp -r cypress/screenshots/* "../$REPORT_DIR/screenshots/" 2>/dev/null || true
                log_info "E2E test screenshots saved"
            fi
        else
            echo "Cypress not installed - skipping E2E tests" >> "../$REPORT_FILE"
            log_warning "Cypress not installed"
            SKIPPED_TESTS=$((SKIPPED_TESTS + 1))
        fi
        
        echo "\`\`\`" >> "../$REPORT_FILE"
        echo "" >> "../$REPORT_FILE"
        
        cd .. 2>/dev/null || true
    else
        echo "No E2E test configuration found - skipping E2E tests" >> "$REPORT_FILE"
        log_info "No E2E test configuration found"
        SKIPPED_TESTS=$((SKIPPED_TESTS + 1))
    fi
}

run_performance_tests() {
    log_test "Running performance tests..."
    
    echo "### Performance Tests" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Simple load test using curl
    log_info "Running basic load tests..."
    
    echo "#### Load Test Results" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    local endpoints=(
        "http://localhost:3000"
        "http://localhost:8000/health"
        "http://localhost:3002/health"
        "http://localhost:3001/health"
    )
    
    for endpoint in "${endpoints[@]}"; do
        log_info "Testing $endpoint..."
        
        local response_times=()
        local success_count=0
        local total_requests=10
        
        for i in $(seq 1 $total_requests); do
            local response_time
            if response_time=$(curl -o /dev/null -s -w "%{time_total}" -m 5 "$endpoint" 2>/dev/null); then
                response_times+=("$response_time")
                success_count=$((success_count + 1))
            fi
        done
        
        if [ ${#response_times[@]} -gt 0 ]; then
            local avg_time
            avg_time=$(printf "%s\n" "${response_times[@]}" | awk '{sum+=$1} END {print sum/NR}')
            local success_rate=$((success_count * 100 / total_requests))
            
            echo "$endpoint: Avg Response Time: ${avg_time}s, Success Rate: ${success_rate}%" >> "$REPORT_FILE"
            
            if (( $(echo "$avg_time < 2.0" | bc -l) )) && [ $success_rate -ge 95 ]; then
                log_success "$endpoint performance test passed"
            else
                log_warning "$endpoint performance test shows issues"
            fi
        else
            echo "$endpoint: Failed to connect" >> "$REPORT_FILE"
            log_error "$endpoint performance test failed"
        fi
    done
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

run_security_tests() {
    log_test "Running security tests..."
    
    echo "### Security Tests" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Basic security checks
    log_info "Running basic security checks..."
    
    echo "#### Security Scan Results" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    # Check for npm audit issues
    local npm_dirs=("frontend" "packages/ai-services" "packages/gateway")
    
    for dir in "${npm_dirs[@]}"; do
        if [ -d "$dir" ]; then
            log_info "Running npm audit for $dir..."
            cd "$dir"
            
            if npm audit --audit-level=moderate >> "../$REPORT_FILE" 2>&1; then
                echo "$dir: No security vulnerabilities found" >> "../$REPORT_FILE"
                log_success "$dir npm audit passed"
            else
                echo "$dir: Security vulnerabilities found" >> "../$REPORT_FILE"
                log_warning "$dir npm audit found issues"
            fi
            
            cd ..
        fi
    done
    
    # Check for Python security issues
    if [ -d "backend" ]; then
        log_info "Running Python security checks..."
        cd backend
        
        if command -v safety >/dev/null 2>&1; then
            if pip freeze | safety check >> "../$REPORT_FILE" 2>&1; then
                echo "Backend: No Python security vulnerabilities found" >> "../$REPORT_FILE"
                log_success "Backend safety check passed"
            else
                echo "Backend: Python security vulnerabilities found" >> "../$REPORT_FILE"
                log_warning "Backend safety check found issues"
            fi
        else
            echo "Backend: safety tool not installed" >> "../$REPORT_FILE"
            log_warning "safety tool not installed"
        fi
        
        cd ..
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

generate_coverage_summary() {
    log_coverage "Generating coverage summary..."
    
    echo "### Code Coverage Summary" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Extract coverage information from reports
    local coverage_data=()
    
    # Frontend coverage
    if [ -f "$REPORT_DIR/coverage/frontend/lcov-report/index.html" ]; then
        local frontend_coverage
        frontend_coverage=$(grep -o "[0-9]\+\.[0-9]\+%" "$REPORT_DIR/coverage/frontend/lcov-report/index.html" | head -1 | tr -d '%' || echo "N/A")
        coverage_data+=("Frontend:$frontend_coverage")
    fi
    
    # Backend coverage
    if [ -f "$REPORT_DIR/coverage/backend/index.html" ]; then
        local backend_coverage
        backend_coverage=$(grep -o "[0-9]\+%" "$REPORT_DIR/coverage/backend/index.html" | head -1 | tr -d '%' || echo "N/A")
        coverage_data+=("Backend:$backend_coverage")
    fi
    
    # AI Services coverage
    if [ -f "$REPORT_DIR/coverage/ai-services/lcov-report/index.html" ]; then
        local ai_coverage
        ai_coverage=$(grep -o "[0-9]\+\.[0-9]\+%" "$REPORT_DIR/coverage/ai-services/lcov-report/index.html" | head -1 | tr -d '%' || echo "N/A")
        coverage_data+=("AI Services:$ai_coverage")
    fi
    
    # Gateway coverage
    if [ -f "$REPORT_DIR/coverage/gateway/lcov-report/index.html" ]; then
        local gateway_coverage
        gateway_coverage=$(grep -o "[0-9]\+\.[0-9]\+%" "$REPORT_DIR/coverage/gateway/lcov-report/index.html" | head -1 | tr -d '%' || echo "N/A")
        coverage_data+=("Gateway:$gateway_coverage")
    fi
    
    echo "| Component | Coverage |" >> "$REPORT_FILE"
    echo "|-----------|----------|" >> "$REPORT_FILE"
    
    for data in "${coverage_data[@]}"; do
        local component=$(echo "$data" | cut -d':' -f1)
        local coverage=$(echo "$data" | cut -d':' -f2)
        
        echo "| $component | $coverage% |" >> "$REPORT_FILE"
        
        if [ "$coverage" != "N/A" ] && [ "$coverage" -ge "$COVERAGE_THRESHOLD" ]; then
            log_success "$component coverage ($coverage%) meets threshold"
        elif [ "$coverage" != "N/A" ]; then
            log_warning "$component coverage ($coverage%) below threshold ($COVERAGE_THRESHOLD%)"
        fi
    done
    
    echo "" >> "$REPORT_FILE"
}

generate_test_summary() {
    log_info "Generating test summary..."
    
    # Calculate success rate
    local success_rate=0
    if [ $TOTAL_TESTS -gt 0 ]; then
        success_rate=$((PASSED_TESTS * 100 / TOTAL_TESTS))
    fi
    
    # Update test results overview
    sed -i '/## Test Results Overview/,/### /c\
## Test Results Overview\
\
**Total Tests:** '$TOTAL_TESTS'\
**Passed:** '$PASSED_TESTS'\
**Failed:** '$FAILED_TESTS'\
**Skipped:** '$SKIPPED_TESTS'\
**Success Rate:** '$success_rate'%\
\
**Overall Status:** '$([ "$success_rate" -ge 90 ] && echo "✅ EXCELLENT" || [ "$success_rate" -ge 80 ] && echo "✅ GOOD" || [ "$success_rate" -ge 70 ] && echo "⚠️ FAIR" || echo "❌ POOR")'\
\
### ' "$REPORT_FILE"
    
    # Display summary
    echo ""
    echo "=== TEST EXECUTION SUMMARY ==="
    echo "Total Tests: $TOTAL_TESTS"
    echo "Passed: $PASSED_TESTS"
    echo "Failed: $FAILED_TESTS"
    echo "Skipped: $SKIPPED_TESTS"
    echo "Success Rate: $success_rate%"
    echo ""
    
    if [ $FAILED_TESTS -eq 0 ]; then
        log_success "All tests passed successfully!"
    elif [ $success_rate -ge 80 ]; then
        log_warning "Most tests passed, but some issues found"
    else
        log_error "Multiple test failures detected - review required"
    fi
    
    log_info "Full test report available at: $REPORT_FILE"
    
    if [ -d "$REPORT_DIR/coverage" ]; then
        log_coverage "Coverage reports available in: $REPORT_DIR/coverage/"
    fi
}

main() {
    log_info "Starting comprehensive testing..."
    
    check_requirements
    setup_test_environment
    install_test_dependencies
    
    # Run all test suites
    run_frontend_tests
    run_backend_tests
    run_ai_services_tests
    run_gateway_tests
    run_integration_tests
    run_e2e_tests
    run_performance_tests
    run_security_tests
    
    # Generate reports
    generate_coverage_summary
    generate_test_summary
    
    log_success "Comprehensive testing completed!"
    
    # Exit with appropriate code
    if [ $FAILED_TESTS -eq 0 ]; then
        exit 0
    else
        exit 1
    fi
}

# Script execution
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo "Usage: $0 [options]"
    echo "Options:"
    echo "  --help, -h          Show this help message"
    echo "  --frontend-only     Run frontend tests only"
    echo "  --backend-only      Run backend tests only"
    echo "  --ai-only           Run AI services tests only"
    echo "  --gateway-only      Run gateway tests only"
    echo "  --integration-only  Run integration tests only"
    echo "  --e2e-only          Run E2E tests only"
    echo "  --performance-only  Run performance tests only"
    echo "  --security-only     Run security tests only"
    echo "  --coverage-only     Generate coverage report only"
    echo "  --quick             Quick test run (skip E2E and performance)"
    echo "  --timeout SECONDS   Set test timeout (default: 300)"
    exit 0
fi

if [ "$1" = "--timeout" ] && [ -n "$2" ]; then
    TEST_TIMEOUT="$2"
    log_info "Setting test timeout to: ${TEST_TIMEOUT}s"
    shift 2
fi

if [ "$1" = "--frontend-only" ]; then
    log_info "Running frontend tests only..."
    check_requirements
    setup_test_environment
    install_test_dependencies
    run_frontend_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--backend-only" ]; then
    log_info "Running backend tests only..."
    check_requirements
    setup_test_environment
    install_test_dependencies
    run_backend_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--ai-only" ]; then
    log_info "Running AI services tests only..."
    check_requirements
    setup_test_environment
    install_test_dependencies
    run_ai_services_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--gateway-only" ]; then
    log_info "Running gateway tests only..."
    check_requirements
    setup_test_environment
    install_test_dependencies
    run_gateway_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--integration-only" ]; then
    log_info "Running integration tests only..."
    check_requirements
    setup_test_environment
    run_integration_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--e2e-only" ]; then
    log_info "Running E2E tests only..."
    check_requirements
    setup_test_environment
    install_test_dependencies
    run_e2e_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--performance-only" ]; then
    log_info "Running performance tests only..."
    check_requirements
    setup_test_environment
    run_performance_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--security-only" ]; then
    log_info "Running security tests only..."
    check_requirements
    setup_test_environment
    install_test_dependencies
    run_security_tests
    generate_test_summary
    exit $?
fi

if [ "$1" = "--coverage-only" ]; then
    log_info "Generating coverage report only..."
    setup_test_environment
    generate_coverage_summary
    log_info "Coverage report generated"
    exit 0
fi

if [ "$1" = "--quick" ]; then
    log_info "Running quick test suite..."
    check_requirements
    setup_test_environment
    install_test_dependencies
    run_frontend_tests
    run_backend_tests
    run_ai_services_tests
    run_gateway_tests
    run_integration_tests
    run_security_tests
    generate_coverage_summary
    generate_test_summary
    exit $?
fi

# Run main function
main "$@"