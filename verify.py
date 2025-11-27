#!/usr/bin/env python3
"""
Verification script to test the cisco-jasper-notifications package.

Run this after installation to verify everything works correctly.
"""

import sys
import json
from datetime import datetime


def test_imports():
    """Test that all imports work."""
    print("Testing imports...", end=" ")
    try:
        from jasper_notifications import (
            WebhookReceiver,
            WebhookValidator,
            NotificationPayload,
            DeviceInfo,
            SessionInfo,
            RatePlanInfo,
            UsageInfo,
            ValidationError,
            SignatureError,
            PayloadError,
        )
        print("✓ OK")
        return True
    except ImportError as e:
        print(f"✗ FAILED: {e}")
        return False


def test_validator():
    """Test WebhookValidator."""
    print("Testing WebhookValidator...", end=" ")
    try:
        from jasper_notifications import WebhookValidator
        
        validator = WebhookValidator("test-secret")
        timestamp = str(int(datetime.utcnow().timestamp()))
        signature = validator._compute_signature(timestamp)
        
        # Should succeed
        validator.validate_signature(timestamp, signature)
        
        print("✓ OK")
        return True
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False


def test_receiver():
    """Test WebhookReceiver."""
    print("Testing WebhookReceiver...", end=" ")
    try:
        from jasper_notifications import WebhookReceiver, NotificationPayload
        
        receiver = WebhookReceiver(
            shared_secret="test-secret",
            validate_signatures=False
        )
        
        # Test handler registration
        handler_called = []
        
        def test_handler(payload):
            handler_called.append(True)
        
        receiver.register_handler("SessionEnd", test_handler)
        
        # Test processing
        test_payload = {
            "notificationType": "SessionEnd",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "device": {
                "iccid": "8988216716970004975",
                "status": "ACTIVATED"
            },
            "session": {
                "duration": 900,
                "dataUsage": 15.5
            }
        }
        
        notification = receiver.process_notification(payload=test_payload)
        
        assert isinstance(notification, NotificationPayload)
        assert notification.device.iccid == "8988216716970004975"
        assert len(handler_called) == 1
        
        print("✓ OK")
        return True
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False


def test_data_models():
    """Test data models."""
    print("Testing data models...", end=" ")
    try:
        from jasper_notifications import NotificationPayload, DeviceInfo
        
        data = {
            "notificationType": "DataLimit",
            "timestamp": "2024-01-15T10:30:00Z",
            "device": {
                "iccid": "8988216716970004975",
                "imsi": "310170123456789",
                "status": "ACTIVATED"
            },
            "usage": {
                "ctdData": 950.0,
                "dataLimit": 1000.0,
                "percentageUsed": 95.0,
                "overageLimitReached": False
            }
        }
        
        payload = NotificationPayload.from_dict(data)
        
        assert payload.notification_type == "DataLimit"
        assert payload.device.iccid == "8988216716970004975"
        assert payload.usage.percentage_used == 95.0
        
        print("✓ OK")
        return True
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False


def test_signature_validation():
    """Test signature validation."""
    print("Testing signature validation...", end=" ")
    try:
        from jasper_notifications import WebhookReceiver, SignatureError
        
        receiver = WebhookReceiver(
            shared_secret="test-secret",
            validate_signatures=True
        )
        
        timestamp = str(int(datetime.utcnow().timestamp()))
        signature = receiver.validator._compute_signature(timestamp)
        
        # Should succeed with correct signature
        test_payload = {
            "notificationType": "SessionEnd",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "device": {"iccid": "123"}
        }
        
        notification = receiver.process_notification(
            payload=test_payload,
            timestamp=timestamp,
            signature=signature
        )
        
        # Should fail with invalid signature
        try:
            receiver.process_notification(
                payload=test_payload,
                timestamp=timestamp,
                signature="invalid_signature"
            )
            print("✗ FAILED: Should have raised SignatureError")
            return False
        except SignatureError:
            pass  # Expected
        
        print("✓ OK")
        return True
    except Exception as e:
        print(f"✗ FAILED: {e}")
        return False


def main():
    """Run all verification tests."""
    print("=" * 60)
    print("Cisco Jasper Notifications Library - Verification")
    print("=" * 60)
    print()
    
    tests = [
        test_imports,
        test_validator,
        test_receiver,
        test_data_models,
        test_signature_validation,
    ]
    
    results = []
    for test_func in tests:
        results.append(test_func())
    
    print()
    print("=" * 60)
    
    if all(results):
        print("✓ All tests passed!")
        print()
        print("The library is working correctly.")
        print("Check examples/ directory for usage examples.")
        return 0
    else:
        failed = len([r for r in results if not r])
        print(f"✗ {failed} test(s) failed")
        print()
        print("Some tests failed. Please check the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
