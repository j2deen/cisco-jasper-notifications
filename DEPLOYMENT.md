# Production Deployment Guide

Complete guide for deploying the Cisco Jasper webhook receiver to production.

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Environment Setup](#environment-setup)
3. [Deployment Options](#deployment-options)
4. [Security Configuration](#security-configuration)
5. [Monitoring & Logging](#monitoring--logging)
6. [Scaling & Performance](#scaling--performance)
7. [Troubleshooting](#troubleshooting)

## Pre-Deployment Checklist

- [ ] Shared secret obtained from Control Center
- [ ] Webhook endpoint URL decided (must be HTTPS)
- [ ] SSL/TLS certificate configured
- [ ] Server/hosting environment selected
- [ ] Database for storing notifications (if needed)
- [ ] Monitoring solution configured
- [ ] Backup and disaster recovery plan
- [ ] Testing completed in Control Center sandbox

## Environment Setup

### Environment Variables

Create a `.env` file (never commit to git):

```bash
# Required
JASPER_SHARED_SECRET=your-actual-secret-from-control-center

# Optional
PORT=8000
LOG_LEVEL=INFO
VALIDATE_SIGNATURES=true
MAX_REQUEST_AGE=300
WORKERS=4

# Database (if using)
DATABASE_URL=postgresql://user:pass@localhost/jasper_webhooks

# Monitoring
SENTRY_DSN=https://your-sentry-dsn
```

### Load Environment Variables

```python
import os
from dotenv import load_dotenv

load_dotenv()

SHARED_SECRET = os.environ['JASPER_SHARED_SECRET']
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
```

## Deployment Options

### Option 1: Docker Deployment (Recommended)

**Dockerfile:**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Install package
RUN pip install -e .

# Non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

**docker-compose.yml:**

```yaml
version: '3.8'

services:
  webhook:
    build: .
    ports:
      - "8000:8000"
    environment:
      - JASPER_SHARED_SECRET=${JASPER_SHARED_SECRET}
      - LOG_LEVEL=INFO
    env_file:
      - .env
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 3s
      retries: 3
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

**Deploy:**

```bash
docker-compose up -d
docker-compose logs -f
```

### Option 2: Kubernetes Deployment

**deployment.yaml:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: jasper-webhook
spec:
  replicas: 3
  selector:
    matchLabels:
      app: jasper-webhook
  template:
    metadata:
      labels:
        app: jasper-webhook
    spec:
      containers:
      - name: webhook
        image: your-registry/jasper-webhook:latest
        ports:
        - containerPort: 8000
        env:
        - name: JASPER_SHARED_SECRET
          valueFrom:
            secretKeyRef:
              name: jasper-secrets
              key: shared-secret
        - name: LOG_LEVEL
          value: "INFO"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: jasper-webhook
spec:
  selector:
    app: jasper-webhook
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
---
apiVersion: v1
kind: Secret
metadata:
  name: jasper-secrets
type: Opaque
stringData:
  shared-secret: your-actual-secret
```

### Option 3: Traditional Server (systemd)

**systemd service file:** `/etc/systemd/system/jasper-webhook.service`

```ini
[Unit]
Description=Cisco Jasper Webhook Receiver
After=network.target

[Service]
Type=notify
User=appuser
Group=appuser
WorkingDirectory=/opt/jasper-webhook
Environment="JASPER_SHARED_SECRET=your-secret"
ExecStart=/opt/jasper-webhook/venv/bin/gunicorn \
    --workers 4 \
    --bind 0.0.0.0:8000 \
    --worker-class uvicorn.workers.UvicornWorker \
    --access-logfile /var/log/jasper-webhook/access.log \
    --error-logfile /var/log/jasper-webhook/error.log \
    app:app

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Enable and start:**

```bash
sudo systemctl enable jasper-webhook
sudo systemctl start jasper-webhook
sudo systemctl status jasper-webhook
```

### Option 4: Cloud Platforms

#### AWS Lambda

Use with AWS API Gateway:

```python
# lambda_handler.py
from jasper_notifications import WebhookReceiver
import os
import json

receiver = WebhookReceiver(shared_secret=os.environ['JASPER_SHARED_SECRET'])

def lambda_handler(event, context):
    try:
        notification = receiver.process_notification(
            payload=event['body'],
            headers=event['headers']
        )
        
        # Process notification
        handle_notification(notification)
        
        return {
            'statusCode': 200,
            'body': json.dumps({'status': 'success'})
        }
    except Exception as e:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': str(e)})
        }
```

#### Google Cloud Run

```bash
gcloud run deploy jasper-webhook \
  --image gcr.io/your-project/jasper-webhook \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars JASPER_SHARED_SECRET=your-secret
```

#### Azure Container Instances

```bash
az container create \
  --resource-group jasper-rg \
  --name jasper-webhook \
  --image your-registry/jasper-webhook:latest \
  --dns-name-label jasper-webhook \
  --ports 80 \
  --environment-variables JASPER_SHARED_SECRET=your-secret
```

## Security Configuration

### SSL/TLS Setup

**Always use HTTPS in production.**

Using nginx as reverse proxy:

```nginx
server {
    listen 443 ssl http2;
    server_name webhook.yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/webhook.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/webhook.yourdomain.com/privkey.pem;
    
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    
    location /webhook/jasper {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Firewall Rules

```bash
# Allow only Control Center IPs (example)
sudo ufw allow from 52.0.0.0/8 to any port 443
sudo ufw allow from 54.0.0.0/8 to any port 443

# Allow monitoring
sudo ufw allow from 10.0.0.0/8 to any port 8000
```

### Secrets Management

#### AWS Secrets Manager

```python
import boto3
import json

def get_secret():
    client = boto3.client('secretsmanager', region_name='us-east-1')
    response = client.get_secret_value(SecretId='jasper/webhook/secret')
    return json.loads(response['SecretString'])['shared_secret']

SHARED_SECRET = get_secret()
```

#### HashiCorp Vault

```python
import hvac

client = hvac.Client(url='http://vault:8200')
client.token = os.environ['VAULT_TOKEN']

secret = client.secrets.kv.v2.read_secret_version(
    path='jasper/webhook'
)
SHARED_SECRET = secret['data']['data']['shared_secret']
```

## Monitoring & Logging

### Logging Configuration

```python
import logging
from logging.handlers import RotatingFileHandler, SysLogHandler

# Console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# File handler
file_handler = RotatingFileHandler(
    'logs/webhook.log',
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5
)
file_handler.setLevel(logging.DEBUG)

# Syslog handler (for centralized logging)
syslog_handler = SysLogHandler(address='/dev/log')
syslog_handler.setLevel(logging.WARNING)

# Configure root logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[console_handler, file_handler, syslog_handler]
)
```

### Metrics & Monitoring

Using Prometheus:

```python
from prometheus_client import Counter, Histogram, Gauge
import time

# Metrics
notifications_total = Counter(
    'jasper_notifications_total',
    'Total notifications received',
    ['type', 'status']
)

processing_time = Histogram(
    'jasper_processing_seconds',
    'Time to process notification',
    ['type']
)

active_handlers = Gauge(
    'jasper_active_handlers',
    'Number of active handlers'
)

# Usage in handler
def handle_notification(payload):
    start_time = time.time()
    try:
        # Process
        process_payload(payload)
        notifications_total.labels(
            type=payload.notification_type,
            status='success'
        ).inc()
    except Exception as e:
        notifications_total.labels(
            type=payload.notification_type,
            status='error'
        ).inc()
        raise
    finally:
        duration = time.time() - start_time
        processing_time.labels(type=payload.notification_type).observe(duration)
```

### Health Checks

```python
from fastapi import FastAPI

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0"
    }

@app.get("/readiness")
async def readiness_check():
    # Check dependencies
    checks = {
        "database": check_database(),
        "receiver": check_receiver(),
    }
    
    if all(checks.values()):
        return {"status": "ready", "checks": checks}
    else:
        return {"status": "not_ready", "checks": checks}, 503
```

## Scaling & Performance

### Horizontal Scaling

```yaml
# Kubernetes HPA
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: jasper-webhook-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: jasper-webhook
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### Performance Tuning

```python
# Use async processing
import asyncio
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=10)

async def handle_notification_async(payload):
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(
        executor,
        process_heavy_work,
        payload
    )
```

### Caching

```python
from functools import lru_cache
import redis

# Redis cache
redis_client = redis.Redis(host='localhost', port=6379)

@lru_cache(maxsize=1000)
def get_device_info(iccid):
    cached = redis_client.get(f"device:{iccid}")
    if cached:
        return json.loads(cached)
    
    # Fetch and cache
    info = fetch_device_info(iccid)
    redis_client.setex(
        f"device:{iccid}",
        3600,  # 1 hour TTL
        json.dumps(info)
    )
    return info
```

## Troubleshooting

### Common Issues

1. **Signature Validation Failures**
   ```bash
   # Check time sync
   ntpdate -q pool.ntp.org
   
   # Verify secret
   echo -n "timestamp" | openssl dgst -sha256 -hmac "your-secret"
   ```

2. **High Latency**
   ```python
   # Add request ID for tracking
   import uuid
   
   request_id = str(uuid.uuid4())
   logger.info(f"[{request_id}] Processing notification")
   ```

3. **Memory Leaks**
   ```python
   # Use memory profiler
   from memory_profiler import profile
   
   @profile
   def handle_notification(payload):
       # Your code
       pass
   ```

### Debug Mode

```python
# Enable debug logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Disable signature validation for testing
receiver = WebhookReceiver(
    shared_secret="test",
    validate_signatures=False  # NEVER in production!
)
```

### Monitoring Dashboards

Create Grafana dashboard for:
- Notification rate
- Processing time
- Error rate
- Handler performance
- Queue depth (if using)

## Backup & Disaster Recovery

```bash
# Backup configuration
tar -czf webhook-config-$(date +%Y%m%d).tar.gz \
    .env \
    config/ \
    docker-compose.yml

# Backup database (if using)
pg_dump jasper_webhooks > backup-$(date +%Y%m%d).sql
```

## Maintenance

### Rolling Updates

```bash
# Kubernetes
kubectl rollout restart deployment/jasper-webhook
kubectl rollout status deployment/jasper-webhook

# Docker Compose
docker-compose pull
docker-compose up -d
```

### Log Rotation

```bash
# /etc/logrotate.d/jasper-webhook
/var/log/jasper-webhook/*.log {
    daily
    rotate 7
    compress
    delaycompress
    notifempty
    create 0640 appuser appuser
    sharedscripts
    postrotate
        systemctl reload jasper-webhook
    endscript
}
```

---

## Checklist Before Going Live

- [ ] HTTPS configured with valid certificate
- [ ] Shared secret securely stored
- [ ] Signature validation enabled
- [ ] Logging configured
- [ ] Monitoring set up
- [ ] Health checks working
- [ ] Backup strategy in place
- [ ] Load testing completed
- [ ] Documentation updated
- [ ] Team trained
- [ ] Rollback plan ready
- [ ] Control Center rules configured
- [ ] Tested with real notifications

---

For additional support, see the main README.md or contact your DevOps team.
