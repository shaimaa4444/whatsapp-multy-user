#!/bin/bash

# SaaS AI WhatsApp - Monitoring Script
# This script monitors the health and performance of all services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
CHECK_INTERVAL=30
LOG_FILE="logs/monitoring.log"
ALERT_EMAIL="admin@example.com"
SLACK_WEBHOOK=""

# Service endpoints
FRONTEND_URL="http://localhost:3000"
BACKEND_URL="http://localhost:8000/health"
AI_SERVICES_URL="http://localhost:3002/health"
GATEWAY_URL="http://localhost:3001/health"
REDIS_HOST="localhost"
REDIS_PORT="6379"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
    echo "$(date '+%Y-%m-%d %H:%M:%S') [INFO] $1" >> "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SUCCESS] $1" >> "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
    echo "$(date '+%Y-%m-%d %H:%M:%S') [WARNING] $1" >> "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
    echo "$(date '+%Y-%m-%d %H:%M:%S') [ERROR] $1" >> "$LOG_FILE"
}

send_alert() {
    local service="$1"
    local message="$2"
    local severity="$3"
    
    log_error "ALERT: $service - $message"
    
    # Send email alert (if configured)
    if [ -n "$ALERT_EMAIL" ] && command -v mail &> /dev/null; then
        echo "$message" | mail -s "[$severity] SaaS AI WhatsApp Alert: $service" "$ALERT_EMAIL"
    fi
    
    # Send Slack alert (if configured)
    if [ -n "$SLACK_WEBHOOK" ]; then
        curl -X POST -H 'Content-type: application/json' \
            --data "{\"text\":\"🚨 [$severity] SaaS AI WhatsApp Alert\\n**Service:** $service\\n**Message:** $message\"}" \
            "$SLACK_WEBHOOK" &> /dev/null
    fi
}

check_http_service() {
    local service_name="$1"
    local url="$2"
    local timeout="${3:-10}"
    
    local response_code
    local response_time
    
    response_code=$(curl -s -o /dev/null -w "%{http_code}" --max-time "$timeout" "$url" 2>/dev/null || echo "000")
    response_time=$(curl -s -o /dev/null -w "%{time_total}" --max-time "$timeout" "$url" 2>/dev/null || echo "0")
    
    if [ "$response_code" = "200" ]; then
        log_success "$service_name is healthy (${response_time}s)"
        return 0
    else
        log_error "$service_name is unhealthy (HTTP $response_code)"
        send_alert "$service_name" "Service returned HTTP $response_code" "CRITICAL"
        return 1
    fi
}

check_redis() {
    if command -v redis-cli &> /dev/null; then
        if redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping &> /dev/null; then
            log_success "Redis is healthy"
            return 0
        else
            log_error "Redis is not responding"
            send_alert "Redis" "Redis server is not responding" "CRITICAL"
            return 1
        fi
    else
        log_warning "redis-cli not found, skipping Redis check"
        return 0
    fi
}

check_docker_containers() {
    local unhealthy_containers
    unhealthy_containers=$(docker ps --filter "health=unhealthy" --format "table {{.Names}}" | tail -n +2)
    
    if [ -n "$unhealthy_containers" ]; then
        log_error "Unhealthy Docker containers found: $unhealthy_containers"
        send_alert "Docker" "Unhealthy containers: $unhealthy_containers" "WARNING"
        return 1
    else
        log_success "All Docker containers are healthy"
        return 0
    fi
}

check_disk_space() {
    local usage
    usage=$(df / | awk 'NR==2 {print $5}' | sed 's/%//')
    
    if [ "$usage" -gt 90 ]; then
        log_error "Disk usage is critical: ${usage}%"
        send_alert "System" "Disk usage is critical: ${usage}%" "CRITICAL"
        return 1
    elif [ "$usage" -gt 80 ]; then
        log_warning "Disk usage is high: ${usage}%"
        send_alert "System" "Disk usage is high: ${usage}%" "WARNING"
        return 1
    else
        log_success "Disk usage is normal: ${usage}%"
        return 0
    fi
}

check_memory_usage() {
    local usage
    usage=$(free | awk 'NR==2{printf "%.0f", $3*100/$2}')
    
    if [ "$usage" -gt 90 ]; then
        log_error "Memory usage is critical: ${usage}%"
        send_alert "System" "Memory usage is critical: ${usage}%" "CRITICAL"
        return 1
    elif [ "$usage" -gt 80 ]; then
        log_warning "Memory usage is high: ${usage}%"
        send_alert "System" "Memory usage is high: ${usage}%" "WARNING"
        return 1
    else
        log_success "Memory usage is normal: ${usage}%"
        return 0
    fi
}

check_cpu_usage() {
    local usage
    usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | awk -F'%' '{print $1}')
    
    if (( $(echo "$usage > 90" | bc -l) )); then
        log_error "CPU usage is critical: ${usage}%"
        send_alert "System" "CPU usage is critical: ${usage}%" "CRITICAL"
        return 1
    elif (( $(echo "$usage > 80" | bc -l) )); then
        log_warning "CPU usage is high: ${usage}%"
        send_alert "System" "CPU usage is high: ${usage}%" "WARNING"
        return 1
    else
        log_success "CPU usage is normal: ${usage}%"
        return 0
    fi
}

check_log_errors() {
    local error_count
    
    # Check for errors in the last 5 minutes
    error_count=$(find logs/ -name "*.log" -mmin -5 -exec grep -i "error\|exception\|fatal" {} \; 2>/dev/null | wc -l)
    
    if [ "$error_count" -gt 10 ]; then
        log_error "High error rate detected: $error_count errors in last 5 minutes"
        send_alert "Logs" "High error rate: $error_count errors in last 5 minutes" "WARNING"
        return 1
    elif [ "$error_count" -gt 0 ]; then
        log_warning "Errors detected: $error_count errors in last 5 minutes"
        return 1
    else
        log_success "No recent errors in logs"
        return 0
    fi
}

generate_report() {
    local report_file="reports/health-report-$(date +%Y%m%d-%H%M%S).json"
    mkdir -p reports
    
    cat > "$report_file" << EOF
{
    "timestamp": "$(date -Iseconds)",
    "services": {
        "frontend": {
            "status": "$(check_http_service "Frontend" "$FRONTEND_URL" 5 &>/dev/null && echo 'healthy' || echo 'unhealthy')",
            "url": "$FRONTEND_URL"
        },
        "backend": {
            "status": "$(check_http_service "Backend" "$BACKEND_URL" 5 &>/dev/null && echo 'healthy' || echo 'unhealthy')",
            "url": "$BACKEND_URL"
        },
        "ai_services": {
            "status": "$(check_http_service "AI Services" "$AI_SERVICES_URL" 5 &>/dev/null && echo 'healthy' || echo 'unhealthy')",
            "url": "$AI_SERVICES_URL"
        },
        "gateway": {
            "status": "$(check_http_service "Gateway" "$GATEWAY_URL" 5 &>/dev/null && echo 'healthy' || echo 'unhealthy')",
            "url": "$GATEWAY_URL"
        },
        "redis": {
            "status": "$(check_redis &>/dev/null && echo 'healthy' || echo 'unhealthy')"
        }
    },
    "system": {
        "disk_usage": "$(df / | awk 'NR==2 {print $5}')",
        "memory_usage": "$(free | awk 'NR==2{printf "%.0f%%", $3*100/$2}')",
        "cpu_usage": "$(top -bn1 | grep 'Cpu(s)' | awk '{print $2}')"
    }
}
EOF
    
    log_info "Health report generated: $report_file"
}

run_health_checks() {
    log_info "Starting health checks..."
    
    local failed_checks=0
    
    # Check HTTP services
    check_http_service "Frontend" "$FRONTEND_URL" || ((failed_checks++))
    check_http_service "Backend" "$BACKEND_URL" || ((failed_checks++))
    check_http_service "AI Services" "$AI_SERVICES_URL" || ((failed_checks++))
    check_http_service "Gateway" "$GATEWAY_URL" || ((failed_checks++))
    
    # Check Redis
    check_redis || ((failed_checks++))
    
    # Check Docker containers
    check_docker_containers || ((failed_checks++))
    
    # Check system resources
    check_disk_space || ((failed_checks++))
    check_memory_usage || ((failed_checks++))
    check_cpu_usage || ((failed_checks++))
    
    # Check logs for errors
    check_log_errors || ((failed_checks++))
    
    if [ "$failed_checks" -eq 0 ]; then
        log_success "All health checks passed"
    else
        log_warning "$failed_checks health check(s) failed"
    fi
    
    return "$failed_checks"
}

monitor_continuous() {
    log_info "Starting continuous monitoring (interval: ${CHECK_INTERVAL}s)"
    
    while true; do
        run_health_checks
        generate_report
        
        echo ""
        log_info "Next check in ${CHECK_INTERVAL} seconds..."
        sleep "$CHECK_INTERVAL"
    done
}

setup_monitoring() {
    # Create necessary directories
    mkdir -p logs reports
    
    # Create log file if it doesn't exist
    touch "$LOG_FILE"
    
    log_info "Monitoring setup completed"
}

show_status() {
    echo "=== SaaS AI WhatsApp - System Status ==="
    echo ""
    
    run_health_checks
    
    echo ""
    echo "=== Docker Containers ==="
    docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
    
    echo ""
    echo "=== System Resources ==="
    echo "Disk Usage: $(df / | awk 'NR==2 {print $5}')"
    echo "Memory Usage: $(free | awk 'NR==2{printf "%.0f%%", $3*100/$2}')"
    echo "CPU Usage: $(top -bn1 | grep 'Cpu(s)' | awk '{print $2}')"
    
    echo ""
    echo "=== Recent Logs ==="
    if [ -f "$LOG_FILE" ]; then
        tail -10 "$LOG_FILE"
    else
        echo "No log file found"
    fi
}

# Main function
main() {
    case "$1" in
        "status")
            show_status
            ;;
        "check")
            setup_monitoring
            run_health_checks
            ;;
        "monitor")
            setup_monitoring
            monitor_continuous
            ;;
        "report")
            setup_monitoring
            generate_report
            ;;
        "help"|"--help"|"-h")
            echo "SaaS AI WhatsApp - Monitoring Script"
            echo ""
            echo "Usage: $0 [command]"
            echo ""
            echo "Commands:"
            echo "  status   - Show current system status"
            echo "  check    - Run health checks once"
            echo "  monitor  - Start continuous monitoring"
            echo "  report   - Generate health report"
            echo "  help     - Show this help message"
            echo ""
            echo "Configuration:"
            echo "  CHECK_INTERVAL=$CHECK_INTERVAL seconds"
            echo "  LOG_FILE=$LOG_FILE"
            echo "  ALERT_EMAIL=$ALERT_EMAIL"
            ;;
        *)
            echo "Usage: $0 {status|check|monitor|report|help}"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"