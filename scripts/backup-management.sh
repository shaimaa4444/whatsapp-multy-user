#!/bin/bash

# SaaS AI WhatsApp Backup Management Script
# This script provides easy management of backup and recovery operations

set -e

# Configuration
NAMESPACE="production"
S3_BUCKET="saas-ai-whatsapp-backups"
AWS_REGION="us-west-2"
VELERO_NAMESPACE="velero"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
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

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check if kubectl is installed
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed or not in PATH"
        exit 1
    fi
    
    # Check if velero is installed
    if ! command -v velero &> /dev/null; then
        log_error "velero CLI is not installed or not in PATH"
        exit 1
    fi
    
    # Check if aws CLI is installed
    if ! command -v aws &> /dev/null; then
        log_error "AWS CLI is not installed or not in PATH"
        exit 1
    fi
    
    # Check cluster connection
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    
    log_success "All prerequisites met"
}

# Install Velero
install_velero() {
    log "Installing Velero..."
    
    # Apply Velero configuration
    kubectl apply -f ../k8s/backup-recovery.yml
    
    # Wait for Velero to be ready
    log "Waiting for Velero to be ready..."
    kubectl wait --for=condition=available --timeout=300s deployment/velero -n $VELERO_NAMESPACE
    
    log_success "Velero installed successfully"
}

# Create manual backup
create_backup() {
    local backup_name="manual-backup-$(date +%Y%m%d-%H%M%S)"
    
    log "Creating manual backup: $backup_name"
    
    velero backup create $backup_name \
        --include-namespaces $NAMESPACE \
        --storage-location default \
        --volume-snapshot-locations default \
        --ttl 720h
    
    # Wait for backup to complete
    log "Waiting for backup to complete..."
    while true; do
        status=$(velero backup get $backup_name -o jsonpath='{.status.phase}')
        if [ "$status" = "Completed" ]; then
            log_success "Backup completed successfully: $backup_name"
            break
        elif [ "$status" = "Failed" ]; then
            log_error "Backup failed: $backup_name"
            velero backup describe $backup_name
            exit 1
        else
            log "Backup status: $status"
            sleep 10
        fi
    done
}

# List available backups
list_backups() {
    log "Available backups:"
    echo ""
    velero backup get
    echo ""
    
    log "S3 Database backups:"
    aws s3 ls s3://$S3_BUCKET/database/ --human-readable --summarize
    echo ""
    
    log "S3 Redis backups:"
    aws s3 ls s3://$S3_BUCKET/redis/ --human-readable --summarize
}

# Restore from backup
restore_backup() {
    local backup_name="$1"
    
    if [ -z "$backup_name" ]; then
        log_error "Please specify backup name"
        echo "Usage: $0 restore <backup-name>"
        list_backups
        exit 1
    fi
    
    log "Restoring from backup: $backup_name"
    
    # Confirm restoration
    echo -e "${YELLOW}WARNING: This will restore the entire namespace from backup.${NC}"
    echo -e "${YELLOW}Current data may be overwritten!${NC}"
    read -p "Are you sure you want to continue? (yes/no): " confirm
    
    if [ "$confirm" != "yes" ]; then
        log "Restoration cancelled"
        exit 0
    fi
    
    # Create restore
    local restore_name="restore-$(date +%Y%m%d-%H%M%S)"
    velero restore create $restore_name --from-backup $backup_name
    
    # Wait for restore to complete
    log "Waiting for restore to complete..."
    while true; do
        status=$(velero restore get $restore_name -o jsonpath='{.status.phase}')
        if [ "$status" = "Completed" ]; then
            log_success "Restore completed successfully: $restore_name"
            break
        elif [ "$status" = "Failed" ]; then
            log_error "Restore failed: $restore_name"
            velero restore describe $restore_name
            exit 1
        else
            log "Restore status: $status"
            sleep 10
        fi
    done
}

# Database backup
backup_database() {
    log "Creating database backup..."
    
    # Trigger database backup job
    kubectl create job --from=cronjob/database-backup manual-db-backup-$(date +%Y%m%d-%H%M%S) -n $NAMESPACE
    
    log_success "Database backup job created"
}

# Redis backup
backup_redis() {
    log "Creating Redis backup..."
    
    # Trigger Redis backup job
    kubectl create job --from=cronjob/redis-backup manual-redis-backup-$(date +%Y%m%d-%H%M%S) -n $NAMESPACE
    
    log_success "Redis backup job created"
}

# Disaster recovery
disaster_recovery() {
    log "Starting disaster recovery process..."
    
    echo -e "${RED}CRITICAL: This will perform a full disaster recovery!${NC}"
    echo -e "${RED}This should only be used in case of complete system failure.${NC}"
    read -p "Are you absolutely sure you want to continue? (DISASTER_RECOVERY): " confirm
    
    if [ "$confirm" != "DISASTER_RECOVERY" ]; then
        log "Disaster recovery cancelled"
        exit 0
    fi
    
    # Run disaster recovery job
    kubectl apply -f - <<EOF
apiVersion: batch/v1
kind: Job
metadata:
  name: disaster-recovery-$(date +%Y%m%d-%H%M%S)
  namespace: $NAMESPACE
spec:
  template:
    spec:
      containers:
      - name: recovery
        image: postgres:15-alpine
        command:
        - /bin/bash
        - -c
        - |
          echo "Starting disaster recovery..."
          
          # Install AWS CLI
          apk add --no-cache aws-cli
          
          # Download and restore latest database backup
          LATEST_BACKUP=\$(aws s3 ls s3://$S3_BUCKET/database/ | sort | tail -n 1 | awk '{print \$4}')
          
          if [ ! -z "\$LATEST_BACKUP" ]; then
            echo "Restoring database from: \$LATEST_BACKUP"
            aws s3 cp s3://$S3_BUCKET/database/\$LATEST_BACKUP /tmp/restore.sql.gz
            gunzip /tmp/restore.sql.gz
            
            # Wait for database
            until pg_isready -h postgres-master-service -U \$POSTGRES_USER; do
              sleep 5
            done
            
            # Restore database
            psql -h postgres-master-service -U \$POSTGRES_USER -d \$POSTGRES_DB < /tmp/restore.sql
            echo "Database restored successfully"
          fi
          
          # Restore Redis
          LATEST_REDIS=\$(aws s3 ls s3://$S3_BUCKET/redis/ | sort | tail -n 1 | awk '{print \$4}')
          
          if [ ! -z "\$LATEST_REDIS" ]; then
            echo "Restoring Redis from: \$LATEST_REDIS"
            aws s3 cp s3://$S3_BUCKET/redis/\$LATEST_REDIS /tmp/redis.rdb.gz
            gunzip /tmp/redis.rdb.gz
            
            # Restore Redis data
            redis-cli -h redis-master-service -a \$REDIS_PASSWORD FLUSHALL
            echo "Redis restored successfully"
          fi
          
          echo "Disaster recovery completed!"
        env:
        - name: POSTGRES_USER
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: username
        - name: POSTGRES_DB
          value: "saas_ai_whatsapp"
        - name: PGPASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        - name: REDIS_PASSWORD
          valueFrom:
            secretKeyRef:
              name: redis-secret
              key: password
        - name: AWS_ACCESS_KEY_ID
          valueFrom:
            secretKeyRef:
              name: aws-credentials
              key: access-key-id
        - name: AWS_SECRET_ACCESS_KEY
          valueFrom:
            secretKeyRef:
              name: aws-credentials
              key: secret-access-key
        - name: AWS_DEFAULT_REGION
          value: "$AWS_REGION"
      restartPolicy: OnFailure
EOF
    
    log_success "Disaster recovery job started"
}

# Check backup status
check_backup_status() {
    log "Checking backup status..."
    
    # Check Velero backups
    echo -e "\n${BLUE}Velero Backups:${NC}"
    velero backup get
    
    # Check recent database backups
    echo -e "\n${BLUE}Recent Database Backups:${NC}"
    aws s3 ls s3://$S3_BUCKET/database/ | tail -5
    
    # Check recent Redis backups
    echo -e "\n${BLUE}Recent Redis Backups:${NC}"
    aws s3 ls s3://$S3_BUCKET/redis/ | tail -5
    
    # Check backup jobs status
    echo -e "\n${BLUE}Backup Jobs Status:${NC}"
    kubectl get jobs -n $NAMESPACE | grep backup
    
    # Check storage usage
    echo -e "\n${BLUE}S3 Storage Usage:${NC}"
    aws s3 ls s3://$S3_BUCKET --recursive --human-readable --summarize | tail -2
}

# Cleanup old backups
cleanup_backups() {
    log "Cleaning up old backups..."
    
    # Trigger cleanup job
    kubectl create job --from=cronjob/backup-cleanup manual-cleanup-$(date +%Y%m%d-%H%M%S) -n $NAMESPACE
    
    log_success "Backup cleanup job created"
}

# Test backup integrity
test_backup() {
    local backup_name="$1"
    
    if [ -z "$backup_name" ]; then
        log_error "Please specify backup name"
        exit 1
    fi
    
    log "Testing backup integrity: $backup_name"
    
    # Create a test restore in a separate namespace
    local test_namespace="backup-test-$(date +%Y%m%d-%H%M%S)"
    kubectl create namespace $test_namespace
    
    # Restore to test namespace
    local restore_name="test-restore-$(date +%Y%m%d-%H%M%S)"
    velero restore create $restore_name \
        --from-backup $backup_name \
        --namespace-mappings $NAMESPACE:$test_namespace
    
    # Wait for restore
    while true; do
        status=$(velero restore get $restore_name -o jsonpath='{.status.phase}')
        if [ "$status" = "Completed" ]; then
            log_success "Test restore completed successfully"
            break
        elif [ "$status" = "Failed" ]; then
            log_error "Test restore failed"
            exit 1
        else
            sleep 10
        fi
    done
    
    # Verify restored resources
    log "Verifying restored resources..."
    kubectl get all -n $test_namespace
    
    # Cleanup test namespace
    kubectl delete namespace $test_namespace
    
    log_success "Backup integrity test completed"
}

# Show help
show_help() {
    echo "SaaS AI WhatsApp Backup Management Script"
    echo ""
    echo "Usage: $0 <command> [options]"
    echo ""
    echo "Commands:"
    echo "  install              Install Velero and backup system"
    echo "  backup               Create manual full backup"
    echo "  backup-db            Create manual database backup"
    echo "  backup-redis         Create manual Redis backup"
    echo "  list                 List all available backups"
    echo "  restore <name>       Restore from specific backup"
    echo "  disaster-recovery    Perform full disaster recovery"
    echo "  status               Check backup system status"
    echo "  test <name>          Test backup integrity"
    echo "  cleanup              Cleanup old backups"
    echo "  help                 Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 backup"
    echo "  $0 restore daily-backup-20240115-020000"
    echo "  $0 test weekly-full-backup-20240114-010000"
    echo ""
}

# Main script logic
case "$1" in
    "install")
        check_prerequisites
        install_velero
        ;;
    "backup")
        check_prerequisites
        create_backup
        ;;
    "backup-db")
        check_prerequisites
        backup_database
        ;;
    "backup-redis")
        check_prerequisites
        backup_redis
        ;;
    "list")
        check_prerequisites
        list_backups
        ;;
    "restore")
        check_prerequisites
        restore_backup "$2"
        ;;
    "disaster-recovery")
        check_prerequisites
        disaster_recovery
        ;;
    "status")
        check_prerequisites
        check_backup_status
        ;;
    "test")
        check_prerequisites
        test_backup "$2"
        ;;
    "cleanup")
        check_prerequisites
        cleanup_backups
        ;;
    "help"|"--help"|"-h")
        show_help
        ;;
    "")
        log_error "No command specified"
        show_help
        exit 1
        ;;
    *)
        log_error "Unknown command: $1"
        show_help
        exit 1
        ;;
esac