# Deployment Guide

## Running the Server

### Development Mode

The MCP server runs as a subprocess of the client. When you run the client, it automatically starts the server:

```bash
uv run --env-file .env client_gemini.py
```

The server automatically stops when you quit the client (type 'q').

### Standalone Server

To run the server standalone (e.g., for integration with other MCP clients):

```bash
# Make sure migrations are applied
uv run migrate.py

# Run the server
DB_FILE=leetcode_srs.db uv run server.py
```

The server will run and wait for stdio connections from MCP clients.

### Process Management

For production environments, use a process manager:

#### Using systemd (Linux)

Create `/etc/systemd/system/leetcode-srs.service`:

```ini
[Unit]
Description=LeetCode SRS MCP Server
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/path/to/leetcode-srs
Environment="DB_FILE=leetcode_srs.db"
ExecStart=/path/to/uv run server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable leetcode-srs
sudo systemctl start leetcode-srs
sudo systemctl status leetcode-srs
```

Stop the server:
```bash
sudo systemctl stop leetcode-srs
```

#### Using supervisor (Linux/Mac)

Create `/etc/supervisor/conf.d/leetcode-srs.conf`:

```ini
[program:leetcode-srs]
command=/path/to/uv run server.py
directory=/path/to/leetcode-srs
environment=DB_FILE="leetcode_srs.db"
user=youruser
autostart=true
autorestart=true
stderr_logfile=/var/log/leetcode-srs.err.log
stdout_logfile=/var/log/leetcode-srs.out.log
```

Control the server:
```bash
supervisorctl start leetcode-srs
supervisorctl stop leetcode-srs
supervisorctl restart leetcode-srs
supervisorctl status leetcode-srs
```

#### Using Docker

Create `Dockerfile`:

```dockerfile
FROM python:3.14-slim

WORKDIR /app

# Install uv
RUN pip install uv

# Copy project files
COPY . .

# Install dependencies
RUN uv sync

# Run migrations
RUN uv run migrate.py

# Expose stdio (no ports needed for MCP)
CMD ["uv", "run", "server.py"]
```

Build and run:
```bash
docker build -t leetcode-srs .
docker run -it --rm \
  -e DB_FILE=leetcode_srs.db \
  -v $(pwd)/data:/app/data \
  leetcode-srs
```

### Manual Process Control

If you need to manually stop a running server:

```bash
# Find the process
ps aux | grep server.py

# Kill it
kill <PID>

# Or force kill
kill -9 <PID>
```

### Health Checks

The MCP server doesn't expose HTTP endpoints, so health checks depend on your deployment method:

- **systemd**: Check with `systemctl status leetcode-srs`
- **supervisor**: Check with `supervisorctl status leetcode-srs`
- **Docker**: Check with `docker ps` and container health status

## Logging

### Application Logs

The server uses stdio for MCP communication. For production, redirect logs:

```bash
DB_FILE=leetcode_srs.db uv run server.py 2>&1 | tee server.log
```

### Database Logs

SQLite doesn't have separate logs. For audit trails, consider:
- Regular database backups
- Adding a `logs` table to track operations
- Using SQLite triggers for audit logging

## Backup and Recovery

### Backup Database

```bash
# Simple copy
cp leetcode_srs.db leetcode_srs.db.backup

# SQLite backup
sqlite3 leetcode_srs.db ".backup leetcode_srs.db.backup"

# Automated backup script
cat > backup.sh << 'BACKUP'
#!/bin/bash
BACKUP_DIR="./backups"
mkdir -p $BACKUP_DIR
DATE=$(date +%Y%m%d_%H%M%S)
sqlite3 leetcode_srs.db ".backup $BACKUP_DIR/leetcode_srs_$DATE.db"
# Keep only last 7 days
find $BACKUP_DIR -name "*.db" -mtime +7 -delete
BACKUP
chmod +x backup.sh

# Add to crontab for daily backup at 2 AM
# crontab -e
# 0 2 * * * /path/to/leetcode-srs/backup.sh
```

### Restore Database

```bash
# Stop the server first
# Then restore:
cp leetcode_srs.db.backup leetcode_srs.db
```

## Security Considerations

1. **Database Access**: Set proper file permissions
   ```bash
   chmod 600 leetcode_srs.db
   ```

2. **Environment Variables**: Never commit `.env` to version control

3. **API Keys**: Rotate your Gemini API key regularly

4. **User Isolation**: Run the server as a non-root user

## Monitoring

### Basic Monitoring Script

```bash
#!/bin/bash
# monitor.sh
while true; do
    if ! pgrep -f "server.py" > /dev/null; then
        echo "$(date): Server is down! Restarting..."
        DB_FILE=leetcode_srs.db uv run server.py &
    fi
    sleep 60
done
```

### Database Size Monitoring

```bash
# Check database size
du -h leetcode_srs.db

# Check number of problems
sqlite3 leetcode_srs.db "SELECT COUNT(*) FROM problems"

# Check pending reviews
sqlite3 leetcode_srs.db "SELECT COUNT(*) FROM problems WHERE next_review <= date('now')"
```
