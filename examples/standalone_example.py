"""
Standalone example for processing Cisco Jasper notifications.

This example demonstrates how to use the library without a web framework,
useful for testing or custom integrations.
"""

import json
import logging
from datetime import datetime

from jasper_notifications import (
    WebhookReceiver,
    NotificationPayload,
    SignatureError,
    PayloadError
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Demonstrate standalone usage of the library."""
    
    # Initialize receiver with your shared secret
    receiver = WebhookReceiver(
        shared_secret="your-secret-from-control-center",
        validate_signatures=True
    )
    
    # Register handlers
    receiver.register_handler("SessionEnd", handle_session_end)
    receiver.register_handler("DataLimit", handle_data_limit)
    receiver.register_default_handler(handle_default)
    
    # Example 1: Process a notification with signature validation
    print("\n=== Example 1: With Signature Validation ===")
    example_payload = {
        "notificationType": "SessionEnd",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "accountId": "12345",
        "device": {
            "iccid": "8988216716970004975",
            "imsi": "310170123456789",
            "msisdn": "15551234567",
            "status": "ACTIVATED"
        },
        "session": {
            "sessionId": "session-abc-123",
            "startTime": "2024-01-15T10:30:00Z",
            "endTime": "2024-01-15T10:45:00Z",
            "duration": 900,
            "dataUsage": 15.5,
            "dataUsageBytes": 16252928,
            "ipAddress": "10.0.0.123",
            "apn": "iot.example.com"
        }
    }
    
    # Generate proper signature (in real scenario, this comes from Control Center)
    timestamp = str(int(datetime.utcnow().timestamp()))
    signature = receiver.validator._compute_signature(timestamp)
    
    try:
        notification = receiver.process_notification(
            payload=json.dumps(example_payload),
            timestamp=timestamp,
            signature=signature
        )
        print(f"✓ Notification processed: {notification.notification_type}")
    except (SignatureError, PayloadError) as e:
        print(f"✗ Error: {e}")
    
    # Example 2: Process without signature validation (testing only)
    print("\n=== Example 2: Without Signature Validation ===")
    receiver_no_validation = WebhookReceiver(
        shared_secret="test-secret",
        validate_signatures=False
    )
    receiver_no_validation.register_handler("DataLimit", handle_data_limit)
    
    data_limit_payload = {
        "notificationType": "DataLimit",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "accountId": "12345",
        "device": {
            "iccid": "8988216716970004976",
            "status": "ACTIVATED"
        },
        "usage": {
            "ctdData": 950.0,
            "dataLimit": 1000.0,
            "percentageUsed": 95.0,
            "overageLimitReached": False,
            "cycleStartDate": "2024-01-01T00:00:00Z",
            "cycleEndDate": "2024-01-31T23:59:59Z"
        }
    }
    
    try:
        notification = receiver_no_validation.process_notification(
            payload=data_limit_payload
        )
        print(f"✓ Notification processed: {notification.notification_type}")
    except PayloadError as e:
        print(f"✗ Error: {e}")
    
    # Example 3: Manually create and inspect notification
    print("\n=== Example 3: Manual Notification Parsing ===")
    rate_plan_data = {
        "notificationType": "RatePlanChange",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "device": {
            "iccid": "8988216716970004977"
        },
        "ratePlan": {
            "ratePlan": "Premium Data Plan",
            "previousRatePlan": "Basic Data Plan",
            "changeDate": "2024-01-15T14:30:00Z"
        }
    }
    
    notification = NotificationPayload.from_dict(rate_plan_data)
    print(f"Device: {notification.device.iccid}")
    print(f"Type: {notification.notification_type}")
    print(f"Timestamp: {notification.timestamp}")
    if notification.rate_plan:
        print(f"New Plan: {notification.rate_plan.rate_plan}")
        print(f"Old Plan: {notification.rate_plan.previous_rate_plan}")


def handle_session_end(payload: NotificationPayload):
    """Handle session end notifications."""
    logger.info(f"📱 Session ended for {payload.device.iccid}")
    if payload.session:
        logger.info(f"   Duration: {payload.session.duration}s")
        logger.info(f"   Data: {payload.session.data_usage} MB")


def handle_data_limit(payload: NotificationPayload):
    """Handle data limit notifications."""
    logger.warning(f"⚠️  Data limit alert for {payload.device.iccid}")
    if payload.usage:
        logger.info(f"   Used: {payload.usage.percentage_used}%")
        logger.info(f"   CTD: {payload.usage.cycle_to_date_data} MB")


def handle_default(payload: NotificationPayload):
    """Handle any other notification types."""
    logger.info(f"📨 Received: {payload.notification_type}")


if __name__ == "__main__":
    main()
