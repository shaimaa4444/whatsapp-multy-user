#!/bin/bash

# SaaS AI WhatsApp - Performance Monitoring and Optimization Script
# This script monitors system performance and provides optimization recommendations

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
REPORT_DIR="performance-reports"
DATE=$(date +%Y%m%d_%H%M%S)
REPORT_FILE="$REPORT_DIR/performance_report_$DATE.md"
MONITOR_DURATION=60  # seconds
SAMPLE_INTERVAL=5    # seconds

# Performance thresholds
CPU_THRESHOLD=80
MEMORY_THRESHOLD=85
DISK_THRESHOLD=90
RESPONSE_TIME_THRESHOLD=2000  # milliseconds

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

log_monitor() {
    echo -e "${CYAN}[MONITOR]${NC} $1"
}

log_perf() {
    echo -e "${PURPLE}[PERF]${NC} $1"
}

check_requirements() {
    log_info "Checking performance monitoring requirements..."
    
    local missing_tools=()
    
    # Check for required tools
    command -v docker >/dev/null 2>&1 || missing_tools+=("docker")
    command -v curl >/dev/null 2>&1 || missing_tools+=("curl")
    command -v ps >/dev/null 2>&1 || missing_tools+=("ps")
    command -v free >/dev/null 2>&1 || missing_tools+=("free")
    command -v df >/dev/null 2>&1 || missing_tools+=("df")
    
    # Check for optional tools
    if ! command -v htop >/dev/null 2>&1; then
        log_warning "htop not found - install for better monitoring"
    fi
    
    if ! command -v iotop >/dev/null 2>&1; then
        log_warning "iotop not found - install for I/O monitoring"
    fi
    
    if [ ${#missing_tools[@]} -ne 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        log_info "Please install missing tools and try again"
        exit 1
    fi
    
    log_success "All required tools are available"
}

setup_report() {
    log_info "Setting up performance report..."
    
    mkdir -p "$REPORT_DIR"
    
    cat > "$REPORT_FILE" << EOF
# Performance Monitoring Report

**Date:** $(date)
**Project:** SaaS AI WhatsApp
**Monitoring Duration:** ${MONITOR_DURATION}s
**Sample Interval:** ${SAMPLE_INTERVAL}s

## Executive Summary

This report contains performance metrics and optimization recommendations for the SaaS AI WhatsApp platform.

## System Overview

**Host Information:**
- Hostname: $(hostname)
- OS: $(uname -s) $(uname -r)
- Architecture: $(uname -m)
- Uptime: $(uptime -p 2>/dev/null || uptime)

## Performance Metrics

EOF
    
    log_success "Performance report initialized: $REPORT_FILE"
}

monitor_system_resources() {
    log_monitor "Monitoring system resources..."
    
    echo "### System Resource Usage" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # CPU Usage
    log_info "Monitoring CPU usage..."
    echo "#### CPU Usage" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    local cpu_usage
    if command -v top >/dev/null 2>&1; then
        cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1 | cut -d',' -f1)
        echo "Current CPU Usage: ${cpu_usage}%" >> "$REPORT_FILE"
        
        if (( $(echo "$cpu_usage > $CPU_THRESHOLD" | bc -l) )); then
            log_warning "High CPU usage detected: ${cpu_usage}%"
            echo "WARNING: High CPU usage detected" >> "$REPORT_FILE"
        else
            log_success "CPU usage normal: ${cpu_usage}%"
        fi
    fi
    
    # CPU Load Average
    echo "\nLoad Average:" >> "$REPORT_FILE"
    uptime >> "$REPORT_FILE"
    
    # CPU Info
    echo "\nCPU Information:" >> "$REPORT_FILE"
    if [ -f "/proc/cpuinfo" ]; then
        grep -E "(model name|cpu cores|siblings)" /proc/cpuinfo | head -3 >> "$REPORT_FILE"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Memory Usage
    log_info "Monitoring memory usage..."
    echo "#### Memory Usage" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    if command -v free >/dev/null 2>&1; then
        free -h >> "$REPORT_FILE"
        
        local memory_usage
        memory_usage=$(free | grep Mem | awk '{printf "%.1f", $3/$2 * 100.0}')
        echo "\nMemory Usage: ${memory_usage}%" >> "$REPORT_FILE"
        
        if (( $(echo "$memory_usage > $MEMORY_THRESHOLD" | bc -l) )); then
            log_warning "High memory usage detected: ${memory_usage}%"
            echo "WARNING: High memory usage detected" >> "$REPORT_FILE"
        else
            log_success "Memory usage normal: ${memory_usage}%"
        fi
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Disk Usage
    log_info "Monitoring disk usage..."
    echo "#### Disk Usage" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    df -h >> "$REPORT_FILE"
    
    # Check for high disk usage
    local high_disk_usage
    high_disk_usage=$(df | awk 'NR>1 {gsub(/%/,""); if($5 > '$DISK_THRESHOLD') print $6 " (" $5 "%)"}')
    
    if [ -n "$high_disk_usage" ]; then
        echo "\nWARNING: High disk usage detected:" >> "$REPORT_FILE"
        echo "$high_disk_usage" >> "$REPORT_FILE"
        log_warning "High disk usage detected"
    else
        log_success "Disk usage normal"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

monitor_docker_containers() {
    log_monitor "Monitoring Docker containers..."
    
    if ! command -v docker >/dev/null 2>&1; then
        log_warning "Docker not available - skipping container monitoring"
        return
    fi
    
    echo "### Docker Container Performance" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Container Status
    echo "#### Container Status" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    if docker ps >/dev/null 2>&1; then
        docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" >> "$REPORT_FILE"
        
        local running_containers
        running_containers=$(docker ps -q | wc -l)
        echo "\nRunning Containers: $running_containers" >> "$REPORT_FILE"
        log_info "Found $running_containers running containers"
    else
        echo "No Docker containers running or Docker daemon not accessible" >> "$REPORT_FILE"
        log_info "No Docker containers running"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Container Resource Usage
    echo "#### Container Resource Usage" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    if docker ps -q >/dev/null 2>&1 && [ "$(docker ps -q | wc -l)" -gt 0 ]; then
        docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.NetIO}}\t{{.BlockIO}}" >> "$REPORT_FILE"
        
        # Check for high resource usage containers
        local high_cpu_containers
        high_cpu_containers=$(docker stats --no-stream --format "{{.Name}} {{.CPUPerc}}" | awk '{gsub(/%/,""); if($2 > 80) print $1 " (" $2 "%)"}')
        
        if [ -n "$high_cpu_containers" ]; then
            echo "\nWARNING: High CPU usage containers:" >> "$REPORT_FILE"
            echo "$high_cpu_containers" >> "$REPORT_FILE"
            log_warning "High CPU usage detected in containers"
        fi
        
        local high_mem_containers
        high_mem_containers=$(docker stats --no-stream --format "{{.Name}} {{.MemPerc}}" | awk '{gsub(/%/,""); if($2 > 85) print $1 " (" $2 "%)"}')
        
        if [ -n "$high_mem_containers" ]; then
            echo "\nWARNING: High memory usage containers:" >> "$REPORT_FILE"
            echo "$high_mem_containers" >> "$REPORT_FILE"
            log_warning "High memory usage detected in containers"
        fi
    else
        echo "No containers to monitor" >> "$REPORT_FILE"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

monitor_application_performance() {
    log_monitor "Monitoring application performance..."
    
    echo "### Application Performance" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Define service endpoints
    local services=(
        "Frontend:http://localhost:3000/api/health"
        "Backend:http://localhost:8000/health"
        "AI Services:http://localhost:3002/health"
        "Gateway:http://localhost:3001/health"
    )
    
    echo "#### Service Health Checks" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    for service in "${services[@]}"; do
        local name=$(echo "$service" | cut -d':' -f1)
        local url=$(echo "$service" | cut -d':' -f2-)
        
        log_info "Checking $name health..."
        
        local response_time
        local status_code
        
        if response_time=$(curl -o /dev/null -s -w "%{time_total}" -m 10 "$url" 2>/dev/null); then
            status_code=$(curl -o /dev/null -s -w "%{http_code}" -m 10 "$url" 2>/dev/null)
            response_time_ms=$(echo "$response_time * 1000" | bc -l | cut -d'.' -f1)
            
            echo "$name: HTTP $status_code, Response Time: ${response_time_ms}ms" >> "$REPORT_FILE"
            
            if [ "$status_code" = "200" ]; then
                if [ "$response_time_ms" -gt "$RESPONSE_TIME_THRESHOLD" ]; then
                    log_warning "$name: Slow response time (${response_time_ms}ms)"
                    echo "  WARNING: Slow response time" >> "$REPORT_FILE"
                else
                    log_success "$name: Healthy (${response_time_ms}ms)"
                fi
            else
                log_error "$name: Unhealthy (HTTP $status_code)"
                echo "  ERROR: Service unhealthy" >> "$REPORT_FILE"
            fi
        else
            echo "$name: Connection failed" >> "$REPORT_FILE"
            log_error "$name: Connection failed"
        fi
    done
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

monitor_database_performance() {
    log_monitor "Monitoring database performance..."
    
    echo "### Database Performance" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Check SQLite database
    if [ -f "backend/app.db" ]; then
        log_info "Checking SQLite database..."
        
        echo "#### SQLite Database" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        local db_size
        db_size=$(du -h "backend/app.db" | cut -f1)
        echo "Database Size: $db_size" >> "$REPORT_FILE"
        
        # Check database integrity
        if command -v sqlite3 >/dev/null 2>&1; then
            local integrity_check
            integrity_check=$(sqlite3 "backend/app.db" "PRAGMA integrity_check;" 2>/dev/null || echo "error")
            echo "Integrity Check: $integrity_check" >> "$REPORT_FILE"
            
            if [ "$integrity_check" = "ok" ]; then
                log_success "SQLite database integrity OK"
            else
                log_error "SQLite database integrity issues detected"
            fi
            
            # Get table count
            local table_count
            table_count=$(sqlite3 "backend/app.db" ".tables" 2>/dev/null | wc -w)
            echo "Tables Count: $table_count" >> "$REPORT_FILE"
        fi
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    fi
    
    # Check Redis if running
    if docker ps --format "{{.Names}}" | grep -q redis; then
        log_info "Checking Redis performance..."
        
        echo "#### Redis Performance" >> "$REPORT_FILE"
        echo "\`\`\`" >> "$REPORT_FILE"
        
        if command -v redis-cli >/dev/null 2>&1; then
            local redis_info
            redis_info=$(redis-cli info memory 2>/dev/null | grep -E "(used_memory_human|used_memory_peak_human)" || echo "Redis not accessible")
            echo "$redis_info" >> "$REPORT_FILE"
            
            local redis_clients
            redis_clients=$(redis-cli info clients 2>/dev/null | grep connected_clients || echo "Redis not accessible")
            echo "$redis_clients" >> "$REPORT_FILE"
        else
            echo "Redis CLI not available" >> "$REPORT_FILE"
        fi
        
        echo "\`\`\`" >> "$REPORT_FILE"
        echo "" >> "$REPORT_FILE"
    fi
}

monitor_network_performance() {
    log_monitor "Monitoring network performance..."
    
    echo "### Network Performance" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    echo "#### Network Connections" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    # Check active connections
    if command -v netstat >/dev/null 2>&1; then
        local tcp_connections
        tcp_connections=$(netstat -an | grep ESTABLISHED | wc -l)
        echo "Active TCP Connections: $tcp_connections" >> "$REPORT_FILE"
        
        local listening_ports
        listening_ports=$(netstat -tln | grep LISTEN | wc -l)
        echo "Listening Ports: $listening_ports" >> "$REPORT_FILE"
        
        # Show application ports
        echo "\nApplication Ports:" >> "$REPORT_FILE"
        netstat -tln | grep -E ":(3000|3001|3002|8000|6379|5432)" >> "$REPORT_FILE" 2>/dev/null || echo "No application ports found" >> "$REPORT_FILE"
    elif command -v ss >/dev/null 2>&1; then
        local tcp_connections
        tcp_connections=$(ss -t state established | wc -l)
        echo "Active TCP Connections: $tcp_connections" >> "$REPORT_FILE"
        
        local listening_ports
        listening_ports=$(ss -tln | wc -l)
        echo "Listening Ports: $listening_ports" >> "$REPORT_FILE"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

analyze_logs() {
    log_monitor "Analyzing application logs..."
    
    echo "### Log Analysis" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    # Check for error patterns in logs
    local log_dirs=("logs" "backend/logs" "packages/*/logs")
    
    echo "#### Error Analysis (Last 1000 lines)" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    
    local errors_found=false
    
    for log_dir in "${log_dirs[@]}"; do
        if [ -d "$log_dir" ]; then
            local error_count
            error_count=$(find "$log_dir" -name "*.log" -exec tail -1000 {} \; 2>/dev/null | grep -i -E "(error|exception|failed|timeout)" | wc -l)
            
            if [ "$error_count" -gt 0 ]; then
                echo "$log_dir: $error_count errors found" >> "$REPORT_FILE"
                errors_found=true
                
                # Show recent errors
                echo "Recent errors from $log_dir:" >> "$REPORT_FILE"
                find "$log_dir" -name "*.log" -exec tail -100 {} \; 2>/dev/null | grep -i -E "(error|exception|failed|timeout)" | tail -5 >> "$REPORT_FILE"
                echo "" >> "$REPORT_FILE"
            fi
        fi
    done
    
    if [ "$errors_found" = false ]; then
        echo "No recent errors found in logs" >> "$REPORT_FILE"
        log_success "No recent errors found in logs"
    else
        log_warning "Errors found in application logs"
    fi
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
}

generate_optimization_recommendations() {
    log_info "Generating optimization recommendations..."
    
    cat >> "$REPORT_FILE" << 'EOF'
### Performance Optimization Recommendations

#### System Level Optimizations

1. **CPU Optimization**
   - Monitor CPU-intensive processes
   - Implement CPU affinity for critical services
   - Consider horizontal scaling for high CPU usage
   - Use process monitoring and auto-restart

2. **Memory Optimization**
   - Implement memory pooling
   - Use memory-efficient data structures
   - Monitor for memory leaks
   - Configure appropriate swap settings
   - Implement garbage collection tuning

3. **Disk I/O Optimization**
   - Use SSD storage for databases
   - Implement disk caching strategies
   - Monitor disk I/O patterns
   - Use log rotation to manage disk space
   - Consider database partitioning

#### Application Level Optimizations

4. **Frontend Performance**
   - Implement code splitting
   - Use lazy loading for components
   - Optimize bundle size
   - Implement service workers for caching
   - Use CDN for static assets
   - Implement image optimization

5. **Backend Performance**
   - Implement database connection pooling
   - Use caching strategies (Redis)
   - Optimize database queries
   - Implement API rate limiting
   - Use async processing for heavy tasks
   - Implement proper indexing

6. **AI Services Optimization**
   - Implement model caching
   - Use batch processing for AI requests
   - Optimize model loading times
   - Implement request queuing
   - Use GPU acceleration if available
   - Implement model versioning

7. **WhatsApp Gateway Optimization**
   - Implement connection pooling
   - Use message queuing
   - Optimize webhook processing
   - Implement retry mechanisms
   - Use connection keep-alive

#### Database Optimizations

8. **SQLite Optimizations**
   - Enable WAL mode for better concurrency
   - Implement proper indexing
   - Use VACUUM regularly
   - Optimize query patterns
   - Consider database sharding

9. **Redis Optimizations**
   - Configure appropriate memory policies
   - Use Redis clustering for scaling
   - Implement key expiration strategies
   - Monitor Redis memory usage
   - Use Redis pipelining

#### Container Optimizations

10. **Docker Performance**
    - Use multi-stage builds
    - Optimize image sizes
    - Implement health checks
    - Use appropriate resource limits
    - Implement container monitoring
    - Use Docker layer caching

#### Network Optimizations

11. **Network Performance**
    - Implement HTTP/2
    - Use compression (gzip)
    - Implement connection pooling
    - Use load balancing
    - Implement CDN
    - Optimize DNS resolution

#### Monitoring and Alerting

12. **Performance Monitoring**
    - Implement APM (Application Performance Monitoring)
    - Set up performance alerts
    - Use distributed tracing
    - Implement custom metrics
    - Regular performance testing
    - Capacity planning

### Performance Testing Strategy

1. **Load Testing**
   - Use tools like Apache JMeter or k6
   - Test individual services
   - Test end-to-end workflows
   - Simulate realistic user patterns

2. **Stress Testing**
   - Test system limits
   - Identify breaking points
   - Test recovery mechanisms
   - Validate auto-scaling

3. **Performance Benchmarking**
   - Establish baseline metrics
   - Regular performance regression testing
   - Compare different configurations
   - Track performance over time

### Scaling Strategies

1. **Horizontal Scaling**
   - Load balancer configuration
   - Database read replicas
   - Microservices architecture
   - Container orchestration

2. **Vertical Scaling**
   - Resource allocation optimization
   - Hardware upgrades
   - Performance tuning

3. **Auto-scaling**
   - CPU-based scaling
   - Memory-based scaling
   - Custom metrics scaling
   - Predictive scaling

EOF
}

generate_performance_summary() {
    log_info "Generating performance summary..."
    
    # Calculate overall performance score
    local performance_score=100
    local issues_found=()
    
    # Check for performance issues
    if grep -q "WARNING: High CPU usage" "$REPORT_FILE"; then
        performance_score=$((performance_score - 20))
        issues_found+=("High CPU Usage")
    fi
    
    if grep -q "WARNING: High memory usage" "$REPORT_FILE"; then
        performance_score=$((performance_score - 20))
        issues_found+=("High Memory Usage")
    fi
    
    if grep -q "WARNING: High disk usage" "$REPORT_FILE"; then
        performance_score=$((performance_score - 15))
        issues_found+=("High Disk Usage")
    fi
    
    if grep -q "WARNING: Slow response time" "$REPORT_FILE"; then
        performance_score=$((performance_score - 25))
        issues_found+=("Slow Response Times")
    fi
    
    if grep -q "ERROR: Service unhealthy" "$REPORT_FILE"; then
        performance_score=$((performance_score - 30))
        issues_found+=("Service Health Issues")
    fi
    
    # Update executive summary
    sed -i '/## Executive Summary/,/## System Overview/c\
## Executive Summary\
\
This report contains performance metrics and optimization recommendations for the SaaS AI WhatsApp platform.\
\
**Performance Score:** '$performance_score'/100\
**Issues Found:** '${#issues_found[@]}'\
**Status:** '$([ "$performance_score" -ge 80 ] && echo "GOOD" || [ "$performance_score" -ge 60 ] && echo "FAIR" || echo "POOR")'\
\
**Issues Detected:**\
'$(printf "- %s\\\n" "${issues_found[@]}" | head -5)'\
\
## System Overview\
' "$REPORT_FILE"
    
    # Display summary
    echo ""
    echo "=== PERFORMANCE MONITORING SUMMARY ==="
    echo "Performance Score: $performance_score/100"
    echo "Issues Found: ${#issues_found[@]}"
    
    if [ "$performance_score" -ge 80 ]; then
        log_success "System performance is GOOD"
    elif [ "$performance_score" -ge 60 ]; then
        log_warning "System performance is FAIR - consider optimizations"
    else
        log_error "System performance is POOR - immediate optimization needed"
    fi
    
    if [ ${#issues_found[@]} -gt 0 ]; then
        echo "Issues detected:"
        printf "  - %s\n" "${issues_found[@]}"
    fi
    
    log_info "Full report available at: $REPORT_FILE"
}

real_time_monitoring() {
    log_monitor "Starting real-time monitoring for ${MONITOR_DURATION}s..."
    
    local samples=$((MONITOR_DURATION / SAMPLE_INTERVAL))
    local sample_count=0
    
    echo "### Real-time Monitoring Data" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "Timestamp,CPU%,Memory%,LoadAvg,ActiveConnections" >> "$REPORT_FILE"
    
    while [ $sample_count -lt $samples ]; do
        local timestamp=$(date '+%H:%M:%S')
        local cpu_usage="N/A"
        local memory_usage="N/A"
        local load_avg="N/A"
        local connections="N/A"
        
        # Get CPU usage
        if command -v top >/dev/null 2>&1; then
            cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1 | cut -d',' -f1 2>/dev/null || echo "N/A")
        fi
        
        # Get memory usage
        if command -v free >/dev/null 2>&1; then
            memory_usage=$(free | grep Mem | awk '{printf "%.1f", $3/$2 * 100.0}' 2>/dev/null || echo "N/A")
        fi
        
        # Get load average
        load_avg=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | tr -d ',' 2>/dev/null || echo "N/A")
        
        # Get active connections
        if command -v netstat >/dev/null 2>&1; then
            connections=$(netstat -an | grep ESTABLISHED | wc -l 2>/dev/null || echo "N/A")
        fi
        
        echo "$timestamp,$cpu_usage,$memory_usage,$load_avg,$connections" >> "$REPORT_FILE"
        
        # Display progress
        echo -ne "\rSample $((sample_count + 1))/$samples - CPU: ${cpu_usage}% Memory: ${memory_usage}% Load: ${load_avg}"
        
        sleep $SAMPLE_INTERVAL
        sample_count=$((sample_count + 1))
    done
    
    echo "\`\`\`" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"
    
    echo ""
    log_success "Real-time monitoring completed"
}

main() {
    log_info "Starting performance monitoring..."
    
    check_requirements
    setup_report
    
    monitor_system_resources
    monitor_docker_containers
    monitor_application_performance
    monitor_database_performance
    monitor_network_performance
    analyze_logs
    
    if [ "$1" != "--quick" ]; then
        real_time_monitoring
    fi
    
    generate_optimization_recommendations
    generate_performance_summary
    
    log_success "Performance monitoring completed!"
    log_info "Report saved to: $REPORT_FILE"
}

# Script execution
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo "Usage: $0 [options]"
    echo "Options:"
    echo "  --help, -h          Show this help message"
    echo "  --quick             Quick monitoring (skip real-time data)"
    echo "  --duration SECONDS  Set monitoring duration (default: 60)"
    echo "  --interval SECONDS  Set sample interval (default: 5)"
    echo "  --system-only       Monitor system resources only"
    echo "  --docker-only       Monitor Docker containers only"
    echo "  --app-only          Monitor application performance only"
    echo "  --realtime          Real-time monitoring only"
    exit 0
fi

if [ "$1" = "--duration" ] && [ -n "$2" ]; then
    MONITOR_DURATION="$2"
    log_info "Setting monitoring duration to: ${MONITOR_DURATION}s"
    shift 2
fi

if [ "$1" = "--interval" ] && [ -n "$2" ]; then
    SAMPLE_INTERVAL="$2"
    log_info "Setting sample interval to: ${SAMPLE_INTERVAL}s"
    shift 2
fi

if [ "$1" = "--system-only" ]; then
    log_info "Monitoring system resources only..."
    check_requirements
    setup_report
    monitor_system_resources
    generate_performance_summary
    exit 0
fi

if [ "$1" = "--docker-only" ]; then
    log_info "Monitoring Docker containers only..."
    check_requirements
    setup_report
    monitor_docker_containers
    generate_performance_summary
    exit 0
fi

if [ "$1" = "--app-only" ]; then
    log_info "Monitoring application performance only..."
    check_requirements
    setup_report
    monitor_application_performance
    generate_performance_summary
    exit 0
fi

if [ "$1" = "--realtime" ]; then
    log_info "Real-time monitoring only..."
    check_requirements
    setup_report
    real_time_monitoring
    exit 0
fi

# Run main function
main "$@"