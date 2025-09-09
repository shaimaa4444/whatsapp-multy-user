#!/bin/bash

# SaaS AI WhatsApp - Security Audit Script
# This script performs comprehensive security checks and vulnerability scans

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Configuration
REPORT_DIR="security-reports"
DATE=$(date +%Y%m%d_%H%M%S)
REPORT_FILE="$REPORT_DIR/security_report_$DATE.md"
SEVERITY_THRESHOLD="medium"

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

log_critical() {
    echo -e "${RED}[CRITICAL]${NC} $1"
}

log_scan() {
    echo -e "${PURPLE}[SCAN]${NC} $1"
}

check_requirements() {
    log_info "Checking security tools requirements..."
    
    local missing_tools=()
    
    # Check for required tools
    command -v npm >/dev/null 2>&1 || missing_tools+=("npm")
    command -v pip >/dev/null 2>&1 || missing_tools+=("pip")
    command -v docker >/dev/null 2>&1 || missing_tools+=("docker")
    command -v git >/dev/null 2>&1 || missing_tools+=("git")
    
    if [ ${#missing_tools[@]} -ne 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        log_info "Please install missing tools and try again"
        exit 1
    fi
    
    log_success "All required tools are available"
}

setup_security_tools() {
    log_info "Setting up security scanning tools..."
    
    # Install Node.js security tools
    if ! npm list -g audit >/dev/null 2>&1; then
        log_info "Installing npm audit..."
        npm install -g npm@latest
    fi
    
    # Install Python security tools
    if ! pip show safety >/dev/null 2>&1; then
        log_info "Installing Python safety..."
        pip install safety bandit semgrep
    fi
    
    # Install Docker security tools
    if ! command -v trivy >/dev/null 2>&1; then
        log_info "Installing Trivy for container scanning..."
        if [[ "$OSTYPE" == "linux-gnu"* ]]; then
            curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sh -s -- -b /usr/local/bin
        elif [[ "$OSTYPE" == "darwin"* ]]; then
            brew install trivy
        else
            log_warning "Please install Trivy manually for your OS"
        fi
    fi
    
    log_success "Security tools setup completed"
}

setup_report() {
    log_info "Setting up security report..."
    
    mkdir -p "$REPORT_DIR"
    
    cat > "$REPORT_FILE" << EOF
# Security Audit Report

**Date:** $(date)
**Project:** SaaS AI WhatsApp
**Scan Type:** Comprehensive Security Audit

## Executive Summary

This report contains the results of a comprehensive security audit performed on the SaaS AI WhatsApp platform.

## Scan Results

EOF
    
    log_success "Security report initialized: $REPORT_FILE"
}

scan_dependencies() {
    log_scan "Scanning dependencies for vulnerabilities..."
    
    echo "### Dependency Vulnerabilities" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Scan Frontend dependencies
    if [ -d "frontend" ]; then
        log_info "Scanning Frontend (Node.js) dependencies..."
        cd frontend
        
        echo "#### Frontend Dependencies (npm audit)" >> "../$REPORT_FILE"
        echo "\`\`\`" >> "../$REPORT_FILE"
        
        if npm audit --audit-level=moderate >> "../$REPORT_FILE" 2>&1; then
            log_success "Frontend dependencies scan completed - no critical issues"
        else
            log_warning "Frontend dependencies have vulnerabilities - check report"
        fi
        
        echo "\`\`\`" >> "../$REPORT_FILE"
        echo "" >> "../$REPORT_FILE"
        
        cd ..
    fi
    
    # Scan Backend dependencies
    if [ -d "backend" ]; then
        log_info "Scanning Backend (Python) dependencies..."
        cd backend
        
        echo "#### Backend Dependencies (safety check)" >> "../$REPORT_FILE"
        echo "\`\`\`" >> "../$REPORT_FILE"
        
        if pip freeze | safety check >> "../$REPORT_FILE" 2>&1; then
            log_success "Backend dependencies scan completed - no critical issues"
        else
            log_warning "Backend dependencies have vulnerabilities - check report"
        fi
        
        echo "\`\`\`" >> "../$REPORT_FILE"
        echo "" >> "../$REPORT_FILE"
        
        cd ..
    fi
    
    # Scan AI Services dependencies
    if [ -d "packages/ai-services" ]; then
        log_info "Scanning AI Services dependencies..."
        cd packages/ai-services
        
        echo "#### AI Services Dependencies (npm audit)" >> "../../$REPORT_FILE"
        echo "\`\`\`" >> "../../$REPORT_FILE"
        
        if npm audit --audit-level=moderate >> "../../$REPORT_FILE" 2>&1; then
            log_success "AI Services dependencies scan completed - no critical issues"
        else
            log_warning "AI Services dependencies have vulnerabilities - check report"
        fi
        
        echo "\`\`\`" >> "../../$REPORT_FILE"
        echo "" >> "../../$REPORT_FILE"
        
        cd ../..
    fi
    
    # Scan Gateway dependencies
    if [ -d "packages/gateway" ]; then
        log_info "Scanning Gateway dependencies..."
        cd packages/gateway
        
        echo "#### Gateway Dependencies (npm audit)" >> "../../$REPORT_FILE"
        echo "\`\`\`" >> "../../$REPORT_FILE"
        
        if npm audit --audit-level=moderate >> "../../$REPORT_FILE" 2>&1; then
            log_success "Gateway dependencies scan completed - no critical issues"
        else
            log_warning "Gateway dependencies have vulnerabilities - check report"
        fi
        
        echo "\`\`\`" >> "../../$REPORT_FILE"
        echo "" >> "../../$REPORT_FILE"
        
        cd ../..
    fi
}

scan_code_security() {
    log_scan "Scanning code for security issues..."
    
    echo "### Code Security Analysis" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Scan Python code with Bandit
    if [ -d "backend" ]; then
        log_info "Scanning Python code with Bandit..."
        
        echo "#### Python Security Issues (Bandit)" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        if bandit -r backend/ -f txt >> "$REPORT_FILE" 2>&1; then
            log_success "Python code scan completed - no critical issues"
        else
            log_warning "Python code has potential security issues - check report"
        fi
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    fi
    
    # Scan with Semgrep (if available)
    if command -v semgrep >/dev/null 2>&1; then
        log_info "Scanning code with Semgrep..."
        
        echo "#### General Security Issues (Semgrep)" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        if semgrep --config=auto . >> "$REPORT_FILE" 2>&1; then
            log_success "Semgrep scan completed - no critical issues"
        else
            log_warning "Code has potential security issues - check report"
        fi
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    fi
}

scan_secrets() {
    log_scan "Scanning for exposed secrets and credentials..."
    
    echo "### Secret Detection" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Check for common secret patterns
    log_info "Checking for exposed secrets..."
    
    echo "#### Potential Secrets Found" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    # Define patterns to search for
    local secret_patterns=(
        "password\s*=\s*['\"][^'\"]+['\"]"  # password=
        "secret\s*=\s*['\"][^'\"]+['\"]"    # secret=
        "key\s*=\s*['\"][^'\"]+['\"]"       # key=
        "token\s*=\s*['\"][^'\"]+['\"]"     # token=
        "api[_-]?key\s*=\s*['\"][^'\"]+['\"]" # api_key=
        "[A-Za-z0-9]{32,}"                   # Long strings (potential keys)
    )
    
    local secrets_found=false
    
    for pattern in "${secret_patterns[@]}"; do
        if grep -r -i -E "$pattern" . --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=venv --exclude="*.log" 2>/dev/null; then
            secrets_found=true
        fi
    done
    
    if [ "$secrets_found" = false ]; then
        echo "No obvious secrets detected in code" >> "$REPORT_FILE"
        log_success "No obvious secrets found in code"
    else
        log_warning "Potential secrets found - review the report carefully"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Check .env files
    log_info "Checking .env files..."
    
    echo "#### Environment Files Check" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    if find . -name ".env*" -not -name ".env.example" 2>/dev/null | grep -q .; then
        echo "WARNING: .env files found in repository:" >> "$REPORT_FILE"
        find . -name ".env*" -not -name ".env.example" >> "$REPORT_FILE" 2>/dev/null
        log_warning ".env files found in repository - these should not be committed"
    else
        echo "No .env files found in repository (good)" >> "$REPORT_FILE"
        log_success "No .env files found in repository"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

scan_docker_images() {
    log_scan "Scanning Docker images for vulnerabilities..."
    
    if ! command -v trivy >/dev/null 2>&1; then
        log_warning "Trivy not available - skipping Docker image scan"
        return
    fi
    
    echo "### Docker Image Vulnerabilities" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Build images first
    log_info "Building Docker images for scanning..."
    
    if [ -f "docker-compose.yml" ]; then
        docker-compose build --no-cache >/dev/null 2>&1 || log_warning "Failed to build some images"
    fi
    
    # Get list of project images
    local images=()
    if docker images --format "table {{.Repository}}:{{.Tag}}" | grep -E "(saas|whatsapp|ai)" >/dev/null 2>&1; then
        mapfile -t images < <(docker images --format "{{.Repository}}:{{.Tag}}" | grep -E "(saas|whatsapp|ai)")
    fi
    
    if [ ${#images[@]} -eq 0 ]; then
        echo "No project Docker images found to scan" >> "$REPORT_FILE"
        log_info "No project Docker images found"
        return
    fi
    
    for image in "${images[@]}"; do
        log_info "Scanning Docker image: $image"
        
        echo "#### Image: $image" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        if trivy image --severity HIGH,CRITICAL "$image" >> "$REPORT_FILE" 2>&1; then
            log_success "Docker image $image scan completed"
        else
            log_warning "Docker image $image has vulnerabilities"
        fi
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    done
}

check_file_permissions() {
    log_scan "Checking file permissions and ownership..."
    
    echo "### File Permissions Audit" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    echo "#### Sensitive Files Permissions" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    # Check for world-writable files
    log_info "Checking for world-writable files..."
    
    if find . -type f -perm -002 2>/dev/null | grep -v node_modules | grep -v .git; then
        echo "WARNING: World-writable files found" >> "$REPORT_FILE"
        find . -type f -perm -002 2>/dev/null | grep -v node_modules | grep -v .git >> "$REPORT_FILE"
        log_warning "World-writable files found"
    else
        echo "No world-writable files found (good)" >> "$REPORT_FILE"
        log_success "No world-writable files found"
    fi
    
    # Check for executable scripts
    log_info "Checking executable scripts..."
    
    echo "\nExecutable scripts:" >> "$REPORT_FILE"
    find . -type f -executable -name "*.sh" -o -name "*.py" -o -name "*.js" 2>/dev/null | grep -v node_modules | grep -v .git >> "$REPORT_FILE" || echo "No executable scripts found" >> "$REPORT_FILE"
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

check_network_security() {
    log_scan "Checking network security configuration..."
    
    echo "### Network Security Configuration" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Check Docker Compose network configuration
    if [ -f "docker-compose.yml" ]; then
        log_info "Checking Docker Compose network configuration..."
        
        echo "#### Docker Compose Network Analysis" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        # Check for exposed ports
        if grep -E "ports:" docker-compose.yml >/dev/null 2>&1; then
            echo "Exposed ports found in docker-compose.yml:" >> "$REPORT_FILE"
            grep -A 2 -B 1 "ports:" docker-compose.yml >> "$REPORT_FILE"
            log_info "Exposed ports found - review if necessary"
        else
            echo "No exposed ports in docker-compose.yml" >> "$REPORT_FILE"
        fi
        
        # Check for network configuration
        if grep -E "networks:" docker-compose.yml >/dev/null 2>&1; then
            echo "\nNetwork configuration:" >> "$REPORT_FILE"
            grep -A 5 -B 1 "networks:" docker-compose.yml >> "$REPORT_FILE"
        fi
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    fi
    
    # Check Nginx configuration
    if [ -f "nginx/nginx.conf" ]; then
        log_info "Checking Nginx security configuration..."
        
        echo "#### Nginx Security Configuration" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        # Check for security headers
        if grep -E "(X-Frame-Options|X-Content-Type-Options|X-XSS-Protection)" nginx/nginx.conf >/dev/null 2>&1; then
            echo "Security headers found in Nginx config:" >> "$REPORT_FILE"
            grep -E "(X-Frame-Options|X-Content-Type-Options|X-XSS-Protection|Strict-Transport-Security)" nginx/nginx.conf >> "$REPORT_FILE"
            log_success "Security headers configured in Nginx"
        else
            echo "WARNING: No security headers found in Nginx config" >> "$REPORT_FILE"
            log_warning "No security headers found in Nginx config"
        fi
        
        # Check for rate limiting
        if grep -E "limit_req" nginx/nginx.conf >/dev/null 2>&1; then
            echo "\nRate limiting configured:" >> "$REPORT_FILE"
            grep -E "limit_req" nginx/nginx.conf >> "$REPORT_FILE"
            log_success "Rate limiting configured"
        else
            echo "\nWARNING: No rate limiting found" >> "$REPORT_FILE"
            log_warning "No rate limiting configured"
        fi
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    fi
}

generate_recommendations() {
    log_info "Generating security recommendations..."
    
    cat >> "$REPORT_FILE" << 'EOF'
### Security Recommendations

#### High Priority
1. **Secrets Management**
   - Use environment variables for all sensitive data
   - Implement proper secrets management (HashiCorp Vault, AWS Secrets Manager)
   - Never commit .env files to version control
   - Rotate API keys and passwords regularly

2. **Authentication & Authorization**
   - Implement strong password policies
   - Use multi-factor authentication (MFA)
   - Implement proper session management
   - Use JWT tokens with appropriate expiration

3. **Input Validation**
   - Validate all user inputs
   - Implement proper sanitization
   - Use parameterized queries to prevent SQL injection
   - Implement rate limiting on all endpoints

#### Medium Priority
4. **Network Security**
   - Use HTTPS/TLS for all communications
   - Implement proper firewall rules
   - Use VPN for administrative access
   - Implement network segmentation

5. **Container Security**
   - Use minimal base images
   - Regularly update container images
   - Implement container scanning in CI/CD
   - Use non-root users in containers

6. **Monitoring & Logging**
   - Implement comprehensive logging
   - Set up security monitoring and alerting
   - Implement intrusion detection
   - Regular security audits

#### Low Priority
7. **Code Security**
   - Regular dependency updates
   - Static code analysis in CI/CD
   - Code review for security issues
   - Security training for developers

8. **Data Protection**
   - Encrypt data at rest
   - Implement proper backup encryption
   - Data retention policies
   - GDPR/privacy compliance

### Compliance Checklist

- [ ] OWASP Top 10 compliance
- [ ] GDPR compliance (if applicable)
- [ ] SOC 2 compliance (if applicable)
- [ ] Regular penetration testing
- [ ] Security incident response plan
- [ ] Employee security training
- [ ] Third-party security assessments

### Next Steps

1. Review and address all HIGH and CRITICAL vulnerabilities
2. Implement missing security headers
3. Set up automated security scanning in CI/CD
4. Create security incident response procedures
5. Schedule regular security audits

EOF
}

generate_summary() {
    log_info "Generating security summary..."
    
    # Count issues by severity
    local critical_count=$(grep -c "CRITICAL" "$REPORT_FILE" 2>/dev/null || echo "0")
    local high_count=$(grep -c "HIGH" "$REPORT_FILE" 2>/dev/null || echo "0")
    local medium_count=$(grep -c "MEDIUM" "$REPORT_FILE" 2>/dev/null || echo "0")
    local low_count=$(grep -c "LOW" "$REPORT_FILE" 2>/dev/null || echo "0")
    
    # Update executive summary
    sed -i '/## Executive Summary/,/## Scan Results/c\
## Executive Summary\
\
This report contains the results of a comprehensive security audit performed on the SaaS AI WhatsApp platform.\
\
**Vulnerability Summary:**\
- Critical: '$critical_count'\
- High: '$high_count'\
- Medium: '$medium_count'\
- Low: '$low_count'\
\
**Overall Risk Level:** '$([ "$critical_count" -gt 0 ] && echo "CRITICAL" || [ "$high_count" -gt 0 ] && echo "HIGH" || [ "$medium_count" -gt 0 ] && echo "MEDIUM" || echo "LOW")'\
\
## Scan Results\
' "$REPORT_FILE"
    
    # Display summary
    echo ""
    echo "=== SECURITY AUDIT SUMMARY ==="
    echo "Critical Issues: $critical_count"
    echo "High Issues: $high_count"
    echo "Medium Issues: $medium_count"
    echo "Low Issues: $low_count"
    echo ""
    
    if [ "$critical_count" -gt 0 ]; then
        log_critical "CRITICAL vulnerabilities found! Immediate action required."
    elif [ "$high_count" -gt 0 ]; then
        log_error "HIGH severity vulnerabilities found. Address promptly."
    elif [ "$medium_count" -gt 0 ]; then
        log_warning "MEDIUM severity issues found. Plan remediation."
    else
        log_success "No critical security issues found."
    fi
    
    log_info "Full report available at: $REPORT_FILE"
}

main() {
    log_info "Starting comprehensive security audit..."
    
    check_requirements
    setup_security_tools
    setup_report
    
    scan_dependencies
    scan_code_security
    scan_secrets
    scan_docker_images
    check_file_permissions
    check_network_security
    
    generate_recommendations
    generate_summary
    
    log_success "Security audit completed!"
    log_info "Report saved to: $REPORT_FILE"
}

# Script execution
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo "Usage: $0 [options]"
    echo "Options:"
    echo "  --help, -h          Show this help message"
    echo "  --deps-only         Scan dependencies only"
    echo "  --code-only         Scan code only"
    echo "  --docker-only       Scan Docker images only"
    echo "  --secrets-only      Scan for secrets only"
    echo "  --quick             Quick scan (skip Docker images)"
    echo "  --severity LEVEL    Set minimum severity (low, medium, high, critical)"
    exit 0
fi

if [ "$1" = "--deps-only" ]; then
    log_info "Scanning dependencies only..."
    check_requirements
    setup_report
    scan_dependencies
    log_success "Dependency scan completed"
    exit 0
fi

if [ "$1" = "--code-only" ]; then
    log_info "Scanning code only..."
    check_requirements
    setup_security_tools
    setup_report
    scan_code_security
    log_success "Code scan completed"
    exit 0
fi

if [ "$1" = "--docker-only" ]; then
    log_info "Scanning Docker images only..."
    check_requirements
    setup_report
    scan_docker_images
    log_success "Docker scan completed"
    exit 0
fi

if [ "$1" = "--secrets-only" ]; then
    log_info "Scanning for secrets only..."
    setup_report
    scan_secrets
    log_success "Secrets scan completed"
    exit 0
fi

if [ "$1" = "--quick" ]; then
    log_info "Running quick security scan..."
    check_requirements
    setup_security_tools
    setup_report
    scan_dependencies
    scan_code_security
    scan_secrets
    check_file_permissions
    generate_recommendations
    generate_summary
    log_success "Quick scan completed"
    exit 0
fi

if [ "$1" = "--severity" ] && [ -n "$2" ]; then
    SEVERITY_THRESHOLD="$2"
    log_info "Setting severity threshold to: $SEVERITY_THRESHOLD"
    shift 2
fi

# Run main function
main "$@"