# Cisco Jasper IoT Control Center - Push Notifications Library

A Python library for receiving and processing push notifications (webhooks) from Cisco Jasper IoT Control Center automation rules.

## Features

- ✅ **HMAC SHA256 Signature Validation** - Secure verification of webhook authenticity
- ✅ **Structured Data Models** - Type-safe dataclasses for all notification types
- ✅ **Handler Registration** - Easy routing of notifications to appropriate handlers
- ✅ **Flask Integration** - Ready-to-use Flask endpoint helpers
- ✅ **FastAPI Integration** - Async-ready FastAPI endpoint helpers
- ✅ **Automatic Retry Support** - Works with Control Center's exponential backoff retry mechanism
- ✅ **Comprehensive Logging** - Built-in logging for debugging and monitoring
- ✅ **Type Hints** - Full type annotations for better IDE support

## Installation

```bash
pip install cisco-jasper-notifications
```

Or install from source:

```bash
git clone https://github.com/your-username/cisco-jasper-notifications.git
cd cisco-jasper-notifications
pip install -e .
```

## Quick Start

### Basic Usage

```python
from jasper_notifications import WebhookReceiver, NotificationPayload

# Initialize receiver with your shared secret from Control Center
receiver = WebhookReceiver(shared_secret="your-secret-here")

# Register a handler for session end events
def handle_session_end(payload: NotificationPayload):
    print(f"Session ended for device {payload.device.iccid}")
    if payload.session:
        print(f"Data used: {payload.session.data_usage} MB")

receiver.register_handler("SessionEnd", handle_session_end)

# Process an incoming notification
notification = receiver.process_notification(
    payload=request_body,
    timestamp=request_headers['X-Cisco-Timestamp'],
    signature=request_headers['X-Cisco-Signature']
)
```

### Flask Integration

```python
from flask import Flask, request
from jasper_notifications import WebhookReceiver, create_flask_endpoint

app = Flask(__name__)
receiver = WebhookReceiver(shared_secret="your-secret-here")

# Register your handlers
receiver.register_handler("SessionEnd", handle_session_end)
receiver.register_handler("DataLimit", handle_data_limit)

# Create webhook endpoint
@app.route('/webhook/jasper', methods=['POST'])
def jasper_webhook():
    return create_flask_endpoint(receiver)()

if __name__ == '__main__':
    app.run(port=5000)
```

### FastAPI Integration

```python
from fastapi import FastAPI, Request
from jasper_notifications import WebhookReceiver, create_fastapi_endpoint

app = FastAPI()
receiver = WebhookReceiver(shared_secret="your-secret-here")

# Register your handlers
receiver.register_handler("SessionEnd", handle_session_end)
receiver.register_handler("DataLimit", handle_data_limit)

# Create webhook endpoint
@app.post('/webhook/jasper')
async def jasper_webhook(request: Request):
    return await create_fastapi_endpoint(receiver)(request)
```

## Configuration in Control Center

1. **Configure Shared Secret**:
   - Log into Cisco Jasper Control Center
   - Navigate to: Admin > Account Profile > Edit
   - Set your "Push API Shared Secret"
   - Save the secret securely

2. **Create Automation Rule**:
   - Go to: Automation > Rules
   - Create a new rule with desired trigger conditions
   - Select Action: "Push an API message"
   - Enter your webhook URL: `https://your-domain.com/webhook/jasper`
   - Save and activate the rule

3. **Test Your Endpoint**:
   - Control Center will send notifications when conditions are met
   - Check logs to verify signature validation
   - Ensure your endpoint returns HTTP 200 OK

## Notification Types

The library supports all Control Center notification types:

| Type | Description | When Triggered |
|------|-------------|----------------|
| `SessionStart` | Data session begins | Device connects to network |
| `SessionEnd` | Data session ends | Device disconnects |
| `DataLimit` | Data usage threshold | Device reaches usage limit |
| `SMSLimit` | SMS usage threshold | SMS count reaches limit |
| `RatePlanChange` | Rate plan modified | Plan changed manually or automatically |
| `StatusChange` | Device status changes | Activation, deactivation, etc. |
| `DeviceActivated` | Device activated | Device moves to ACTIVATED state |
| `DeviceDeactivated` | Device deactivated | Device deactivated |
| `ConnectionCount` | Connection threshold | Too many connections in period |

## Handler Examples

### Session End Handler

```python
def handle_session_end(payload: NotificationPayload):
    """Process session end notifications."""
    device = payload.device
    session = payload.session
    
    print(f"Session ended for device {device.iccid}")
    print(f"  IMSI: {device.imsi}")
    print(f"  Duration: {session.duration} seconds")
    print(f"  Data usage: {session.data_usage} MB")
    print(f"  IP address: {session.ip_address}")
    
    # Store in database
    db.sessions.insert({
        'iccid': device.iccid,
        'end_time': session.end_time,
        'data_usage': session.data_usage,
        'duration': session.duration
    })
    
    # Trigger billing calculation
    calculate_session_charges(device.iccid, session)
```

### Data Limit Handler

```python
def handle_data_limit(payload: NotificationPayload):
    """Process data limit alerts."""
    device = payload.device
    usage = payload.usage
    
    if usage.percentage_used >= 95:
        # Send alert to customer
        send_email_alert(
            device.iccid,
            f"Device has used {usage.percentage_used}% of data limit"
        )
        
        # Log for billing system
        logger.warning(
            f"Device {device.iccid} at {usage.percentage_used}% "
            f"({usage.cycle_to_date_data}/{usage.data_limit} MB)"
        )
        
        # Auto-upgrade if over limit
        if usage.overage_limit_reached:
            upgrade_rate_plan(device.iccid, "unlimited")
```

### Rate Plan Change Handler

```python
def handle_rate_plan_change(payload: NotificationPayload):
    """Process rate plan changes."""
    device = payload.device
    rate_plan = payload.rate_plan
    
    print(f"Rate plan changed for {device.iccid}")
    print(f"  From: {rate_plan.previous_rate_plan}")
    print(f"  To: {rate_plan.rate_plan}")
    print(f"  Date: {rate_plan.change_date}")
    
    # Update billing system
    billing_system.update_plan(
        device.iccid,
        rate_plan.rate_plan,
        rate_plan.change_date
    )
    
    # Notify customer
    send_notification(
        device.iccid,
        f"Your plan has been changed to {rate_plan.rate_plan}"
    )
```

## Data Models

### NotificationPayload

Main notification payload containing all event data:

```python
@dataclass
class NotificationPayload:
    notification_type: str
    timestamp: datetime
    account_id: Optional[str]
    device: Optional[DeviceInfo]
    session: Optional[SessionInfo]
    rate_plan: Optional[RatePlanInfo]
    usage: Optional[UsageInfo]
    raw_data: Dict[str, Any]
    metadata: Dict[str, Any]
```

### DeviceInfo

Device details:

```python
@dataclass
class DeviceInfo:
    iccid: str  # Primary identifier
    imsi: Optional[str]
    msisdn: Optional[str]  # Phone number
    imei: Optional[str]
    status: Optional[str]
    device_id: Optional[str]
    custom_fields: Dict[str, Any]
```

### SessionInfo

Data session details:

```python
@dataclass
class SessionInfo:
    session_id: Optional[str]
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    duration: Optional[int]  # seconds
    data_usage: Optional[float]  # MB
    data_usage_bytes: Optional[int]
    sms_count: Optional[int]
    voice_minutes: Optional[float]
    ip_address: Optional[str]
    apn: Optional[str]
    carrier: Optional[str]
```

### UsageInfo

Usage tracking and limits:

```python
@dataclass
class UsageInfo:
    cycle_to_date_data: Optional[float]  # MB
    cycle_to_date_sms: Optional[int]
    cycle_to_date_voice: Optional[float]  # minutes
    data_limit: Optional[float]
    sms_limit: Optional[int]
    voice_limit: Optional[float]
    overage_limit_reached: bool
    percentage_used: Optional[float]
    cycle_start_date: Optional[datetime]
    cycle_end_date: Optional[datetime]
```

## Security

### Signature Validation

The library validates HMAC SHA256 signatures to ensure notifications are authentic:

```python
# Signature validation is enabled by default
receiver = WebhookReceiver(
    shared_secret="your-secret",
    validate_signatures=True,  # Default
    max_request_age=300  # Reject requests older than 5 minutes
)
```

### Replay Attack Prevention

- Timestamps are verified to be recent (default: 5 minutes)
- Old or future-dated requests are rejected
- Protects against replay attacks

### Secure Secret Storage

Always store your shared secret securely:

```python
import os

# Use environment variables
SHARED_SECRET = os.environ['JASPER_SHARED_SECRET']

# Or use a secrets management service
from your_secrets_manager import get_secret
SHARED_SECRET = get_secret('jasper-webhook-secret')
```

## Error Handling

The library raises specific exceptions for different error conditions:

```python
from jasper_notifications.exceptions import (
    SignatureError,
    PayloadError,
    ConfigurationError
)

try:
    notification = receiver.process_notification(
        payload=data,
        timestamp=timestamp,
        signature=signature
    )
except SignatureError as e:
    # Invalid signature or timestamp
    logger.warning(f"Signature validation failed: {e}")
    return {"error": "Unauthorized"}, 401
    
except PayloadError as e:
    # Invalid JSON or structure
    logger.error(f"Payload parsing failed: {e}")
    return {"error": "Bad request"}, 400
    
except ConfigurationError as e:
    # Missing shared secret
    logger.error(f"Configuration error: {e}")
    return {"error": "Server error"}, 500
```

## Testing

### Unit Tests

```bash
# Install test dependencies
pip install -e ".[test]"

# Run tests
pytest

# Run with coverage
pytest --cov=jasper_notifications --cov-report=html
```

### Manual Testing

Disable signature validation for local testing:

```python
receiver = WebhookReceiver(
    shared_secret="test-secret",
    validate_signatures=False  # Only for testing!
)
```

### Test Payload

```python
test_payload = {
    "notificationType": "SessionEnd",
    "timestamp": "2024-01-15T10:30:00Z",
    "device": {
        "iccid": "8988216716970004975",
        "status": "ACTIVATED"
    },
    "session": {
        "duration": 900,
        "dataUsage": 15.5
    }
}

receiver.process_notification(payload=test_payload)
```

## Deployment

### Production Considerations

1. **Use HTTPS**: Always use HTTPS for webhook endpoints
2. **Validate Signatures**: Never disable signature validation in production
3. **Logging**: Configure appropriate log levels
4. **Monitoring**: Monitor endpoint health and error rates
5. **Scaling**: Use load balancers for high-volume deployments

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

ENV JASPER_SHARED_SECRET=your-secret
ENV PORT=8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables

```bash
# Required
export JASPER_SHARED_SECRET="your-secret-from-control-center"

# Optional
export PORT=5000
export LOG_LEVEL=INFO
export VALIDATE_SIGNATURES=true
export MAX_REQUEST_AGE=300
```

## Troubleshooting

### Signature Validation Fails

**Problem**: All notifications fail with `SignatureError`

**Solutions**:
- Verify shared secret matches Control Center configuration
- Check timestamp is recent (within 5 minutes)
- Ensure timestamp header is being passed correctly
- Verify no proxy is modifying headers

### No Notifications Received

**Problem**: Automation rule created but no webhooks arrive

**Solutions**:
- Verify webhook URL is accessible from internet
- Check firewall rules allow Control Center IPs
- Ensure endpoint returns HTTP 200
- Review Control Center rule conditions
- Check Control Center logs for delivery errors

### Notifications Timeout

**Problem**: Control Center shows delivery failures

**Solutions**:
- Optimize handler processing time
- Return HTTP 200 quickly, process asynchronously
- Check server performance and capacity
- Review timeout settings

## Examples

Complete working examples are available in the `examples/` directory:

- `flask_app.py` - Full Flask application
- `fastapi_app.py` - Full FastAPI application
- `standalone_example.py` - CLI tool without web framework

## API Reference

Full API documentation is available at: [docs/api.md](docs/api.md)

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

MIT License - see [LICENSE](LICENSE) for details.

## Support

- **Issues**: https://github.com/your-username/cisco-jasper-notifications/issues
- **Documentation**: https://cisco-jasper-notifications.readthedocs.io
- **Cisco DevNet**: https://developer.cisco.com/docs/control-center/

## Related Resources

- [Cisco IoT Control Center Documentation](https://developer.cisco.com/docs/control-center/)
- [Control Center REST API](https://developer.cisco.com/docs/control-center/rest-api-functions/)
- [Automation Rules Guide](https://developer.cisco.com/docs/control-center/)

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.

---

Made with ❤️ for IoT developers working with Cisco Jasper Control Center
