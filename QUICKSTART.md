# Quick Start Guide

Get up and running with Cisco Jasper push notifications in 5 minutes.

## Prerequisites

- Python 3.7+
- Access to Cisco Jasper IoT Control Center
- A publicly accessible server/endpoint for webhooks

## Step 1: Install the Library

```bash
pip install cisco-jasper-notifications
```

## Step 2: Get Your Shared Secret

1. Log into Cisco Jasper Control Center
2. Navigate to: **Admin > Account Profile > Edit**
3. Find or set your **Push API Shared Secret**
4. Save it securely (you'll need this for your code)

## Step 3: Create a Simple Webhook Receiver

Create a file `webhook_server.py`:

```python
from flask import Flask
from jasper_notifications import WebhookReceiver, create_flask_endpoint
import os

app = Flask(__name__)

# Initialize receiver with your shared secret
receiver = WebhookReceiver(
    shared_secret=os.environ['JASPER_SHARED_SECRET']
)

# Define a handler for session end events
def handle_session(payload):
    print(f"Session ended: {payload.device.iccid}")
    print(f"Data used: {payload.session.data_usage} MB")

# Register the handler
receiver.register_handler("SessionEnd", handle_session)

# Create webhook endpoint
@app.route('/webhook/jasper', methods=['POST'])
def jasper_webhook():
    return create_flask_endpoint(receiver)()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
```

## Step 4: Run Your Server

```bash
# Set your shared secret
export JASPER_SHARED_SECRET="your-secret-from-step-2"

# Install Flask
pip install flask

# Run the server
python webhook_server.py
```

Your webhook is now running at `http://your-server:5000/webhook/jasper`

## Step 5: Configure Control Center

1. In Control Center, go to **Automation > Rules**
2. Click **Create Rule**
3. Set trigger conditions (e.g., "Session ends")
4. Choose action: **Push an API message**
5. Enter your webhook URL: `https://your-domain.com/webhook/jasper`
6. Save and activate the rule

## Step 6: Test It!

When a device triggers your rule (e.g., ends a data session), you'll see output:

```
Session ended: 8988216716970004975
Data used: 15.5 MB
```

## Next Steps

### Add More Handlers

```python
# Handle data limit alerts
def handle_data_limit(payload):
    if payload.usage.percentage_used >= 90:
        print(f"⚠️ Device {payload.device.iccid} at {payload.usage.percentage_used}%")

receiver.register_handler("DataLimit", handle_data_limit)
```

### Production Deployment

For production, use a proper WSGI server:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 webhook_server:app
```

### Add Logging

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Store Data

```python
def handle_session(payload):
    # Save to database
    db.sessions.insert({
        'iccid': payload.device.iccid,
        'data_usage': payload.session.data_usage,
        'timestamp': payload.timestamp
    })
```

## Common Issues

### 1. Signature Validation Fails

**Problem**: Getting `SignatureError` on every request

**Solution**: 
- Verify shared secret matches Control Center exactly
- Check no proxy is modifying headers
- Ensure your clock is synchronized (NTP)

### 2. Endpoint Not Reachable

**Problem**: Control Center can't reach your webhook

**Solution**:
- Verify URL is publicly accessible
- Check firewall rules
- Use HTTPS in production
- Test with `curl` from outside your network

### 3. Request Timeouts

**Problem**: Control Center shows delivery failures

**Solution**:
- Return HTTP 200 quickly
- Process heavy work asynchronously
- Optimize handler code

## Getting Help

- **Documentation**: See full [README.md](README.md)
- **Examples**: Check the `examples/` directory
- **Issues**: https://github.com/your-username/cisco-jasper-notifications/issues
- **Cisco DevNet**: https://developer.cisco.com/docs/control-center/

## What's Next?

Check out the complete examples:

- `examples/flask_app.py` - Full Flask application
- `examples/fastapi_app.py` - FastAPI with async support
- `examples/standalone_example.py` - Testing without web framework

Read the [full documentation](README.md) to learn about:
- All notification types
- Data models and structure
- Security best practices
- Production deployment
- Error handling
