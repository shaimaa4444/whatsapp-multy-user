#!/bin/bash

# SaaS AI WhatsApp - Backup Script
# This script creates backups of database, Redis data, and uploaded files

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BACKUP_DIR="backups"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30
COMPRESSION_LEVEL=6

# Database configuration
DB_HOST="localhost"
DB_PORT="5432"
DB_NAME="saas_ai_whatsapp"
DB_USER="postgres"
DB_PASSWORD=""

# Redis configuration
REDIS_HOST="localhost"
REDIS_PORT="6379"
REDIS_PASSWORD=""

# Directories to backup
UPLOADS_DIR="uploads"
LOGS_DIR="logs"
DATA_DIR="data"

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
    log_info "Checking backup requirements..."
    
    # Check if backup directory exists
    if [ ! -d "$BACKUP_DIR" ]; then
        mkdir -p "$BACKUP_DIR"
        log_info "Created backup directory: $BACKUP_DIR"
    fi
    
    # Check required tools
    local missing_tools=()
    
    if ! command -v tar &> /dev/null; then
        missing_tools+=("tar")
    fi
    
    if ! command -v gzip &> /dev/null; then
        missing_tools+=("gzip")
    fi
    
    if [ ${#missing_tools[@]} -gt 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        log_error "Please install missing tools and try again"
        exit 1
    fi
    
    log_success "All requirements satisfied"
}

backup_database() {
    log_info "Starting database backup..."
    
    local backup_file="$BACKUP_DIR/database_$DATE.sql"
    
    # Check if PostgreSQL tools are available
    if command -v pg_dump &> /dev/null; then
        # PostgreSQL backup
        local pg_dump_cmd="pg_dump"
        
        if [ -n "$DB_PASSWORD" ]; then
            export PGPASSWORD="$DB_PASSWORD"
        fi
        
        if $pg_dump_cmd -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" > "$backup_file" 2>/dev/null; then
            # Compress the backup
            gzip -"$COMPRESSION_LEVEL" "$backup_file"
            log_success "Database backup completed: ${backup_file}.gz"
            
            # Get backup size
            local backup_size
            backup_size=$(du -h "${backup_file}.gz" | cut -f1)
            log_info "Backup size: $backup_size"
            
            return 0
        else
            log_error "Database backup failed"
            return 1
        fi
    elif [ -f "backend/database.db" ]; then
        # SQLite backup
        local sqlite_file="backend/database.db"
        cp "$sqlite_file" "$backup_file"
        
        # Compress the backup
        gzip -"$COMPRESSION_LEVEL" "$backup_file"
        log_success "SQLite database backup completed: ${backup_file}.gz"
        
        # Get backup size
        local backup_size
        backup_size=$(du -h "${backup_file}.gz" | cut -f1)
        log_info "Backup size: $backup_size"
        
        return 0
    else
        log_warning "No database found to backup"
        return 0
    fi
}

backup_redis() {
    log_info "Starting Redis backup..."
    
    local backup_file="$BACKUP_DIR/redis_$DATE.rdb"
    
    if command -v redis-cli &> /dev/null; then
        # Trigger Redis save
        local redis_cmd="redis-cli -h $REDIS_HOST -p $REDIS_PORT"
        
        if [ -n "$REDIS_PASSWORD" ]; then
            redis_cmd="$redis_cmd -a $REDIS_PASSWORD"
        fi
        
        if $redis_cmd BGSAVE &> /dev/null; then
            # Wait for background save to complete
            while [ "$($redis_cmd LASTSAVE)" = "$($redis_cmd LASTSAVE)" ]; do
                sleep 1
            done
            
            # Copy the RDB file
            local redis_dir
            redis_dir=$($redis_cmd CONFIG GET dir | tail -1)
            local rdb_file="$redis_dir/dump.rdb"
            
            if [ -f "$rdb_file" ]; then
                cp "$rdb_file" "$backup_file"
                
                # Compress the backup
                gzip -"$COMPRESSION_LEVEL" "$backup_file"
                log_success "Redis backup completed: ${backup_file}.gz"
                
                # Get backup size
                local backup_size
                backup_size=$(du -h "${backup_file}.gz" | cut -f1)
                log_info "Backup size: $backup_size"
                
                return 0
            else
                log_error "Redis RDB file not found: $rdb_file"
                return 1
            fi
        else
            log_error "Failed to trigger Redis backup"
            return 1
        fi
    else
        log_warning "redis-cli not found, skipping Redis backup"
        return 0
    fi
}

backup_files() {
    log_info "Starting file backup..."
    
    local backup_file="$BACKUP_DIR/files_$DATE.tar.gz"
    local dirs_to_backup=()
    
    # Check which directories exist
    for dir in "$UPLOADS_DIR" "$LOGS_DIR" "$DATA_DIR"; do
        if [ -d "$dir" ]; then
            dirs_to_backup+=("$dir")
        fi
    done
    
    if [ ${#dirs_to_backup[@]} -eq 0 ]; then
        log_warning "No file directories found to backup"
        return 0
    fi
    
    # Create tar archive with compression
    if tar -czf "$backup_file" "${dirs_to_backup[@]}" 2>/dev/null; then
        log_success "File backup completed: $backup_file"
        
        # Get backup size
        local backup_size
        backup_size=$(du -h "$backup_file" | cut -f1)
        log_info "Backup size: $backup_size"
        
        # List backed up directories
        log_info "Backed up directories: ${dirs_to_backup[*]}"
        
        return 0
    else
        log_error "File backup failed"
        return 1
    fi
}

backup_docker_volumes() {
    log_info "Starting Docker volumes backup..."
    
    local backup_file="$BACKUP_DIR/docker_volumes_$DATE.tar.gz"
    
    if command -v docker &> /dev/null; then
        # Get list of volumes
        local volumes
        volumes=$(docker volume ls -q | grep -E "saas.*ai.*whatsapp|whatsapp.*ai.*saas" 2>/dev/null || true)
        
        if [ -n "$volumes" ]; then
            # Create temporary directory for volume exports
            local temp_dir
            temp_dir=$(mktemp -d)
            
            # Export each volume
            for volume in $volumes; do
                log_info "Backing up volume: $volume"
                docker run --rm -v "$volume:/data" -v "$temp_dir:/backup" alpine tar -czf "/backup/$volume.tar.gz" -C /data . 2>/dev/null
            done
            
            # Create final archive
            if tar -czf "$backup_file" -C "$temp_dir" . 2>/dev/null; then
                log_success "Docker volumes backup completed: $backup_file"
                
                # Get backup size
                local backup_size
                backup_size=$(du -h "$backup_file" | cut -f1)
                log_info "Backup size: $backup_size"
            else
                log_error "Failed to create Docker volumes archive"
                rm -rf "$temp_dir"
                return 1
            fi
            
            # Cleanup
            rm -rf "$temp_dir"
            return 0
        else
            log_warning "No Docker volumes found to backup"
            return 0
        fi
    else
        log_warning "Docker not found, skipping volumes backup"
        return 0
    fi
}

cleanup_old_backups() {
    log_info "Cleaning up old backups (older than $RETENTION_DAYS days)..."
    
    local deleted_count=0
    
    # Find and delete old backup files
    while IFS= read -r -d '' file; do
        rm "$file"
        ((deleted_count++))
        log_info "Deleted old backup: $(basename "$file")"
    done < <(find "$BACKUP_DIR" -name "*.gz" -type f -mtime +"$RETENTION_DAYS" -print0 2>/dev/null)
    
    if [ "$deleted_count" -gt 0 ]; then
        log_success "Deleted $deleted_count old backup(s)"
    else
        log_info "No old backups to delete"
    fi
}

generate_backup_manifest() {
    log_info "Generating backup manifest..."
    
    local manifest_file="$BACKUP_DIR/manifest_$DATE.json"
    
    cat > "$manifest_file" << EOF
{
    "timestamp": "$(date -Iseconds)",
    "backup_date": "$DATE",
    "retention_days": $RETENTION_DAYS,
    "files": [
EOF
    
    # List all backup files created today
    local first=true
    for file in "$BACKUP_DIR"/*_"$DATE".*; do
        if [ -f "$file" ]; then
            if [ "$first" = true ]; then
                first=false
            else
                echo "," >> "$manifest_file"
            fi
            
            local size
            size=$(du -h "$file" | cut -f1)
            
            cat >> "$manifest_file" << EOF
        {
            "filename": "$(basename "$file")",
            "size": "$size",
            "type": "$(echo "$(basename "$file")" | cut -d'_' -f1)",
            "checksum": "$(sha256sum "$file" | cut -d' ' -f1)"
        }EOF
        fi
    done
    
    cat >> "$manifest_file" << EOF

    ]
}
EOF
    
    log_success "Backup manifest created: $manifest_file"
}

verify_backups() {
    log_info "Verifying backup integrity..."
    
    local failed_verifications=0
    
    # Check each backup file
    for file in "$BACKUP_DIR"/*_"$DATE".*.gz; do
        if [ -f "$file" ]; then
            if gzip -t "$file" 2>/dev/null; then
                log_success "Backup verified: $(basename "$file")"
            else
                log_error "Backup verification failed: $(basename "$file")"
                ((failed_verifications++))
            fi
        fi
    done
    
    if [ "$failed_verifications" -eq 0 ]; then
        log_success "All backups verified successfully"
        return 0
    else
        log_error "$failed_verifications backup(s) failed verification"
        return 1
    fi
}

show_backup_status() {
    echo "=== SaaS AI WhatsApp - Backup Status ==="
    echo ""
    
    if [ ! -d "$BACKUP_DIR" ]; then
        log_warning "Backup directory does not exist: $BACKUP_DIR"
        return 1
    fi
    
    echo "Backup Directory: $BACKUP_DIR"
    echo "Retention Period: $RETENTION_DAYS days"
    echo ""
    
    # Show recent backups
    echo "=== Recent Backups ==="
    ls -lah "$BACKUP_DIR"/*.gz 2>/dev/null | tail -10 || echo "No backup files found"
    
    echo ""
    echo "=== Backup Summary ==="
    local total_backups
    total_backups=$(find "$BACKUP_DIR" -name "*.gz" -type f 2>/dev/null | wc -l)
    echo "Total backups: $total_backups"
    
    local total_size
    total_size=$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1 || echo "0")
    echo "Total size: $total_size"
    
    # Show oldest and newest backups
    local oldest
    oldest=$(find "$BACKUP_DIR" -name "*.gz" -type f -printf '%T@ %p\n' 2>/dev/null | sort -n | head -1 | cut -d' ' -f2- | xargs basename 2>/dev/null || echo "None")
    echo "Oldest backup: $oldest"
    
    local newest
    newest=$(find "$BACKUP_DIR" -name "*.gz" -type f -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -1 | cut -d' ' -f2- | xargs basename 2>/dev/null || echo "None")
    echo "Newest backup: $newest"
}

restore_backup() {
    local backup_date="$1"
    
    if [ -z "$backup_date" ]; then
        log_error "Please specify backup date (format: YYYYMMDD_HHMMSS)"
        log_info "Available backups:"
        ls "$BACKUP_DIR"/*_*.gz 2>/dev/null | sed 's/.*_\([0-9]\{8\}_[0-9]\{6\}\).*/\1/' | sort -u || echo "No backups found"
        return 1
    fi
    
    log_info "Starting restore from backup date: $backup_date"
    
    # Restore database
    local db_backup="$BACKUP_DIR/database_${backup_date}.sql.gz"
    if [ -f "$db_backup" ]; then
        log_info "Restoring database..."
        if command -v psql &> /dev/null; then
            # PostgreSQL restore
            gunzip -c "$db_backup" | psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" &>/dev/null
            log_success "Database restored"
        else
            log_warning "PostgreSQL tools not found, skipping database restore"
        fi
    else
        log_warning "Database backup not found: $db_backup"
    fi
    
    # Restore files
    local files_backup="$BACKUP_DIR/files_${backup_date}.tar.gz"
    if [ -f "$files_backup" ]; then
        log_info "Restoring files..."
        tar -xzf "$files_backup" 2>/dev/null
        log_success "Files restored"
    else
        log_warning "Files backup not found: $files_backup"
    fi
    
    log_success "Restore completed"
}

run_full_backup() {
    log_info "Starting full backup process..."
    
    local start_time
    start_time=$(date +%s)
    
    local failed_backups=0
    
    # Run all backup operations
    backup_database || ((failed_backups++))
    backup_redis || ((failed_backups++))
    backup_files || ((failed_backups++))
    backup_docker_volumes || ((failed_backups++))
    
    # Generate manifest and verify
    generate_backup_manifest
    verify_backups || ((failed_backups++))
    
    # Cleanup old backups
    cleanup_old_backups
    
    local end_time
    end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    if [ "$failed_backups" -eq 0 ]; then
        log_success "Full backup completed successfully in ${duration}s"
    else
        log_warning "Backup completed with $failed_backups failure(s) in ${duration}s"
    fi
    
    return "$failed_backups"
}

# Main function
main() {
    case "$1" in
        "full")
            check_requirements
            run_full_backup
            ;;
        "database")
            check_requirements
            backup_database
            ;;
        "redis")
            check_requirements
            backup_redis
            ;;
        "files")
            check_requirements
            backup_files
            ;;
        "docker")
            check_requirements
            backup_docker_volumes
            ;;
        "status")
            show_backup_status
            ;;
        "restore")
            check_requirements
            restore_backup "$2"
            ;;
        "cleanup")
            cleanup_old_backups
            ;;
        "verify")
            if [ -n "$2" ]; then
                DATE="$2"
            fi
            verify_backups
            ;;
        "help"|"--help"|"-h")
            echo "SaaS AI WhatsApp - Backup Script"
            echo ""
            echo "Usage: $0 [command] [options]"
            echo ""
            echo "Commands:"
            echo "  full      - Run full backup (database, redis, files, docker)"
            echo "  database  - Backup database only"
            echo "  redis     - Backup Redis data only"
            echo "  files     - Backup files only"
            echo "  docker    - Backup Docker volumes only"
            echo "  status    - Show backup status and statistics"
            echo "  restore   - Restore from backup (requires date: YYYYMMDD_HHMMSS)"
            echo "  cleanup   - Remove old backups"
            echo "  verify    - Verify backup integrity"
            echo "  help      - Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0 full                    # Run full backup"
            echo "  $0 restore 20240115_143022 # Restore from specific backup"
            echo "  $0 verify 20240115_143022  # Verify specific backup"
            echo ""
            echo "Configuration:"
            echo "  BACKUP_DIR=$BACKUP_DIR"
            echo "  RETENTION_DAYS=$RETENTION_DAYS"
            echo "  COMPRESSION_LEVEL=$COMPRESSION_LEVEL"
            ;;
        *)
            echo "Usage: $0 {full|database|redis|files|docker|status|restore|cleanup|verify|help}"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"