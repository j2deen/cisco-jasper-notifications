"""
Unit tests for Cisco Jasper notifications library.
"""

import pytest
import json
import hmac
import hashlib
from datetime import datetime, timedelta

from jasper_notifications import (
    WebhookReceiver,
    WebhookValidator,
    NotificationPayload,
    DeviceInfo,
    SignatureError,
    PayloadError,
    ConfigurationError
)


class TestWebhookValidator:
    """Tests for WebhookValidator class."""
    
    def test_init_with_valid_secret(self):
        """Test validator initialization with valid secret."""
        validator = WebhookValidator("test-secret")
        assert validator.shared_secret == b"test-secret"
    
    def test_init_with_empty_secret_raises_error(self):
        """Test validator initialization with empty secret raises ConfigurationError."""
        with pytest.raises(ConfigurationError):
            WebhookValidator("")
    
    def test_compute_signature(self):
        """Test signature computation."""
        validator = WebhookValidator("test-secret")
        timestamp = "1234567890"
        
        # Compute signature
        signature = validator._compute_signature(timestamp)
        
        # Verify it's a hex string
        assert isinstance(signature, str)
        assert len(signature) == 64  # SHA256 hex digest length
        
        # Verify it matches expected HMAC
        expected = hmac.new(
            b"test-secret",
            timestamp.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        assert signature == expected
    
    def test_validate_signature_success(self):
        """Test successful signature validation."""
        validator = WebhookValidator("test-secret")
        timestamp = str(int(datetime.utcnow().timestamp()))
        signature = validator._compute_signature(timestamp)
        
        # Should not raise
        result = validator.validate_signature(timestamp, signature)
        assert result is True
    
    def test_validate_signature_invalid_signature(self):
        """Test validation fails with invalid signature."""
        validator = WebhookValidator("test-secret")
        timestamp = str(int(datetime.utcnow().timestamp()))
        invalid_signature = "invalid_signature_hex"
        
        with pytest.raises(SignatureError, match="Signature verification failed"):
            validator.validate_signature(timestamp, invalid_signature)
    
    def test_validate_signature_missing_timestamp(self):
        """Test validation fails with missing timestamp."""
        validator = WebhookValidator("test-secret")
        
        with pytest.raises(SignatureError, match="Missing timestamp"):
            validator.validate_signature("", "signature")
    
    def test_validate_signature_old_timestamp(self):
        """Test validation fails with old timestamp."""
        validator = WebhookValidator("test-secret")
        
        # Create old timestamp (10 minutes ago)
        old_time = datetime.utcnow() - timedelta(minutes=10)
        old_timestamp = str(int(old_time.timestamp()))
        signature = validator._compute_signature(old_timestamp)
        
        with pytest.raises(SignatureError, match="too old"):
            validator.validate_signature(old_timestamp, signature, max_age_seconds=300)
    
    def test_validate_signature_future_timestamp(self):
        """Test validation fails with future timestamp."""
        validator = WebhookValidator("test-secret")
        
        # Create future timestamp (10 minutes ahead)
        future_time = datetime.utcnow() + timedelta(minutes=10)
        future_timestamp = str(int(future_time.timestamp()))
        signature = validator._compute_signature(future_timestamp)
        
        with pytest.raises(SignatureError, match="too old or in future"):
            validator.validate_signature(future_timestamp, signature, max_age_seconds=300)
    
    def test_validate_signature_invalid_timestamp_format(self):
        """Test validation fails with invalid timestamp format."""
        validator = WebhookValidator("test-secret")
        
        with pytest.raises(SignatureError, match="Invalid timestamp format"):
            validator.validate_signature("not-a-timestamp", "signature")


class TestWebhookReceiver:
    """Tests for WebhookReceiver class."""
    
    @pytest.fixture
    def receiver(self):
        """Create a receiver for testing."""
        return WebhookReceiver(shared_secret="test-secret", validate_signatures=False)
    
    @pytest.fixture
    def sample_payload(self):
        """Create a sample notification payload."""
        return {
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
                "duration": 900,
                "dataUsage": 15.5,
                "dataUsageBytes": 16252928,
                "ipAddress": "10.0.0.123"
            }
        }
    
    def test_init(self):
        """Test receiver initialization."""
        receiver = WebhookReceiver(shared_secret="test-secret")
        assert receiver.validate_signatures is True
        assert receiver.max_request_age == 300
        assert receiver._handlers == {}
        assert receiver._default_handler is None
    
    def test_register_handler(self, receiver):
        """Test handler registration."""
        handler_called = []
        
        def test_handler(payload):
            handler_called.append(True)
        
        receiver.register_handler("SessionEnd", test_handler)
        assert "SessionEnd" in receiver._handlers
    
    def test_register_default_handler(self, receiver):
        """Test default handler registration."""
        def default_handler(payload):
            pass
        
        receiver.register_default_handler(default_handler)
        assert receiver._default_handler is not None
    
    def test_process_notification_dict(self, receiver, sample_payload):
        """Test processing notification from dict."""
        notification = receiver.process_notification(payload=sample_payload)
        
        assert isinstance(notification, NotificationPayload)
        assert notification.notification_type == "SessionEnd"
        assert notification.device.iccid == "8988216716970004975"
        assert notification.session.duration == 900
    
    def test_process_notification_json_string(self, receiver, sample_payload):
        """Test processing notification from JSON string."""
        json_payload = json.dumps(sample_payload)
        notification = receiver.process_notification(payload=json_payload)
        
        assert isinstance(notification, NotificationPayload)
        assert notification.notification_type == "SessionEnd"
    
    def test_process_notification_bytes(self, receiver, sample_payload):
        """Test processing notification from bytes."""
        bytes_payload = json.dumps(sample_payload).encode('utf-8')
        notification = receiver.process_notification(payload=bytes_payload)
        
        assert isinstance(notification, NotificationPayload)
        assert notification.notification_type == "SessionEnd"
    
    def test_process_notification_invalid_json(self, receiver):
        """Test processing invalid JSON raises PayloadError."""
        with pytest.raises(PayloadError, match="Invalid JSON"):
            receiver.process_notification(payload="not valid json")
    
    def test_process_notification_with_signature_validation(self, sample_payload):
        """Test processing with signature validation enabled."""
        receiver = WebhookReceiver(shared_secret="test-secret", validate_signatures=True)
        
        timestamp = str(int(datetime.utcnow().timestamp()))
        signature = receiver.validator._compute_signature(timestamp)
        
        notification = receiver.process_notification(
            payload=sample_payload,
            timestamp=timestamp,
            signature=signature
        )
        
        assert isinstance(notification, NotificationPayload)
    
    def test_process_notification_signature_validation_fails(self, sample_payload):
        """Test processing fails with invalid signature."""
        receiver = WebhookReceiver(shared_secret="test-secret", validate_signatures=True)
        
        timestamp = str(int(datetime.utcnow().timestamp()))
        
        with pytest.raises(SignatureError):
            receiver.process_notification(
                payload=sample_payload,
                timestamp=timestamp,
                signature="invalid"
            )
    
    def test_handler_routing(self, receiver, sample_payload):
        """Test notification is routed to correct handler."""
        handler_called = []
        
        def session_end_handler(payload):
            handler_called.append(payload.notification_type)
        
        receiver.register_handler("SessionEnd", session_end_handler)
        receiver.process_notification(payload=sample_payload)
        
        assert "SessionEnd" in handler_called
    
    def test_default_handler_routing(self, receiver):
        """Test notification is routed to default handler if no specific handler."""
        default_called = []
        
        def default_handler(payload):
            default_called.append(payload.notification_type)
        
        receiver.register_default_handler(default_handler)
        
        payload = {
            "notificationType": "UnknownType",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "device": {"iccid": "123"}
        }
        
        receiver.process_notification(payload=payload)
        assert "UnknownType" in default_called
    
    def test_create_success_response(self, receiver):
        """Test success response creation."""
        response = receiver.create_success_response()
        
        assert response["status"] == "success"
        assert "message" in response
    
    def test_create_error_response(self, receiver):
        """Test error response creation."""
        response = receiver.create_error_response("Test error", 400)
        
        assert response["status"] == "error"
        assert response["message"] == "Test error"
        assert response["code"] == 400


class TestNotificationPayload:
    """Tests for NotificationPayload and related models."""
    
    def test_from_dict_basic(self):
        """Test creating payload from basic dict."""
        data = {
            "notificationType": "SessionEnd",
            "timestamp": "2024-01-15T10:30:00Z",
            "device": {
                "iccid": "8988216716970004975"
            }
        }
        
        payload = NotificationPayload.from_dict(data)
        
        assert payload.notification_type == "SessionEnd"
        assert payload.device.iccid == "8988216716970004975"
    
    def test_from_dict_with_session(self):
        """Test creating payload with session info."""
        data = {
            "notificationType": "SessionEnd",
            "timestamp": "2024-01-15T10:30:00Z",
            "device": {"iccid": "123"},
            "session": {
                "sessionId": "session-1",
                "duration": 900,
                "dataUsage": 15.5,
                "ipAddress": "10.0.0.1"
            }
        }
        
        payload = NotificationPayload.from_dict(data)
        
        assert payload.session is not None
        assert payload.session.session_id == "session-1"
        assert payload.session.duration == 900
        assert payload.session.data_usage == 15.5
    
    def test_from_dict_with_usage(self):
        """Test creating payload with usage info."""
        data = {
            "notificationType": "DataLimit",
            "timestamp": "2024-01-15T10:30:00Z",
            "device": {"iccid": "123"},
            "usage": {
                "ctdData": 950.0,
                "dataLimit": 1000.0,
                "percentageUsed": 95.0,
                "overageLimitReached": False
            }
        }
        
        payload = NotificationPayload.from_dict(data)
        
        assert payload.usage is not None
        assert payload.usage.cycle_to_date_data == 950.0
        assert payload.usage.data_limit == 1000.0
        assert payload.usage.percentage_used == 95.0
        assert payload.usage.overage_limit_reached is False
    
    def test_from_dict_with_rate_plan(self):
        """Test creating payload with rate plan info."""
        data = {
            "notificationType": "RatePlanChange",
            "timestamp": "2024-01-15T10:30:00Z",
            "device": {"iccid": "123"},
            "ratePlan": {
                "ratePlan": "Premium Plan",
                "previousRatePlan": "Basic Plan",
                "changeDate": "2024-01-15T10:30:00Z"
            }
        }
        
        payload = NotificationPayload.from_dict(data)
        
        assert payload.rate_plan is not None
        assert payload.rate_plan.rate_plan == "Premium Plan"
        assert payload.rate_plan.previous_rate_plan == "Basic Plan"
    
    def test_parse_datetime_formats(self):
        """Test datetime parsing with various formats."""
        formats = [
            "2024-01-15T10:30:00.123Z",
            "2024-01-15T10:30:00Z",
            "2024-01-15T10:30:00",
            "2024-01-15 10:30:00",
        ]
        
        for dt_str in formats:
            dt = NotificationPayload._parse_datetime(dt_str)
            assert dt is not None
            assert isinstance(dt, datetime)
    
    def test_parse_datetime_invalid(self):
        """Test datetime parsing with invalid format returns None."""
        dt = NotificationPayload._parse_datetime("invalid")
        assert dt is None
    
    def test_get_type_enum(self):
        """Test getting notification type as enum."""
        data = {
            "notificationType": "SessionEnd",
            "timestamp": "2024-01-15T10:30:00Z",
            "device": {"iccid": "123"}
        }
        
        payload = NotificationPayload.from_dict(data)
        type_enum = payload.get_type_enum()
        
        from jasper_notifications.models import NotificationType
        assert type_enum == NotificationType.SESSION_END


class TestDeviceInfo:
    """Tests for DeviceInfo model."""
    
    def test_get_status_enum(self):
        """Test getting device status as enum."""
        device = DeviceInfo(
            iccid="123",
            status="ACTIVATED"
        )
        
        status_enum = device.get_status_enum()
        
        from jasper_notifications.models import DeviceStatus
        assert status_enum == DeviceStatus.ACTIVATED
    
    def test_get_status_enum_invalid(self):
        """Test getting status enum with invalid status returns None."""
        device = DeviceInfo(
            iccid="123",
            status="INVALID_STATUS"
        )
        
        status_enum = device.get_status_enum()
        assert status_enum is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
