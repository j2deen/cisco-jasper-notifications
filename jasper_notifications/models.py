"""
Data models for Cisco Jasper push notification payloads.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class NotificationType(Enum):
    """Types of notifications from Control Center."""
    SESSION_START = "SessionStart"
    SESSION_END = "SessionEnd"
    DATA_LIMIT = "DataLimit"
    SMS_LIMIT = "SMSLimit"
    RATE_PLAN_CHANGE = "RatePlanChange"
    STATUS_CHANGE = "StatusChange"
    DEVICE_ACTIVATED = "DeviceActivated"
    DEVICE_DEACTIVATED = "DeviceDeactivated"
    CONNECTION_COUNT = "ConnectionCount"
    UNKNOWN = "Unknown"


class DeviceStatus(Enum):
    """Device status states."""
    ACTIVATION_READY = "ACTIVATION_READY"
    ACTIVATED = "ACTIVATED"
    DEACTIVATED = "DEACTIVATED"
    RETIRED = "RETIRED"
    SUSPENDED = "SUSPENDED"
    TEST_READY = "TEST_READY"
    INVENTORY = "INVENTORY"


@dataclass
class DeviceInfo:
    """Device information from notification."""
    iccid: str
    imsi: Optional[str] = None
    msisdn: Optional[str] = None
    imei: Optional[str] = None
    status: Optional[str] = None
    device_id: Optional[str] = None
    custom_fields: Dict[str, Any] = field(default_factory=dict)

    def get_status_enum(self) -> Optional[DeviceStatus]:
        """Get status as enum if valid."""
        if self.status:
            try:
                return DeviceStatus(self.status)
            except ValueError:
                return None
        return None


@dataclass
class SessionInfo:
    """Session information for data/voice events."""
    session_id: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration: Optional[int] = None  # seconds
    data_usage: Optional[float] = None  # MB
    data_usage_bytes: Optional[int] = None
    sms_count: Optional[int] = None
    voice_minutes: Optional[float] = None
    ip_address: Optional[str] = None
    apn: Optional[str] = None
    carrier: Optional[str] = None


@dataclass
class RatePlanInfo:
    """Rate plan information."""
    rate_plan: Optional[str] = None
    rate_plan_id: Optional[str] = None
    previous_rate_plan: Optional[str] = None
    change_date: Optional[datetime] = None
    communication_plan: Optional[str] = None


@dataclass
class UsageInfo:
    """Usage information and thresholds."""
    cycle_to_date_data: Optional[float] = None  # MB
    cycle_to_date_sms: Optional[int] = None
    cycle_to_date_voice: Optional[float] = None  # minutes
    data_limit: Optional[float] = None
    sms_limit: Optional[int] = None
    voice_limit: Optional[float] = None
    overage_limit_reached: bool = False
    percentage_used: Optional[float] = None
    cycle_start_date: Optional[datetime] = None
    cycle_end_date: Optional[datetime] = None


@dataclass
class NotificationPayload:
    """
    Complete notification payload from Cisco Jasper Control Center.
    
    This represents the parsed data from a push API notification sent
    when an automation rule triggers.
    """
    notification_type: str
    timestamp: datetime
    account_id: Optional[str] = None
    device: Optional[DeviceInfo] = None
    session: Optional[SessionInfo] = None
    rate_plan: Optional[RatePlanInfo] = None
    usage: Optional[UsageInfo] = None
    raw_data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_type_enum(self) -> NotificationType:
        """Get notification type as enum."""
        try:
            return NotificationType(self.notification_type)
        except ValueError:
            return NotificationType.UNKNOWN

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NotificationPayload":
        """
        Create NotificationPayload from dictionary (parsed JSON/XML).
        
        Args:
            data: Dictionary containing notification data
            
        Returns:
            NotificationPayload instance
        """
        # Extract device info
        device_data = data.get("device", {})
        device = DeviceInfo(
            iccid=device_data.get("iccid", ""),
            imsi=device_data.get("imsi"),
            msisdn=device_data.get("msisdn"),
            imei=device_data.get("imei"),
            status=device_data.get("status"),
            device_id=device_data.get("deviceId"),
            custom_fields=device_data.get("customFields", {})
        )

        # Extract session info if present
        session_data = data.get("session", {})
        session = None
        if session_data:
            session = SessionInfo(
                session_id=session_data.get("sessionId"),
                start_time=cls._parse_datetime(session_data.get("startTime")),
                end_time=cls._parse_datetime(session_data.get("endTime")),
                duration=session_data.get("duration"),
                data_usage=session_data.get("dataUsage"),
                data_usage_bytes=session_data.get("dataUsageBytes"),
                sms_count=session_data.get("smsCount"),
                voice_minutes=session_data.get("voiceMinutes"),
                ip_address=session_data.get("ipAddress"),
                apn=session_data.get("apn"),
                carrier=session_data.get("carrier")
            )

        # Extract rate plan info if present
        rate_plan_data = data.get("ratePlan", {})
        rate_plan = None
        if rate_plan_data:
            rate_plan = RatePlanInfo(
                rate_plan=rate_plan_data.get("ratePlan"),
                rate_plan_id=rate_plan_data.get("ratePlanId"),
                previous_rate_plan=rate_plan_data.get("previousRatePlan"),
                change_date=cls._parse_datetime(rate_plan_data.get("changeDate")),
                communication_plan=rate_plan_data.get("communicationPlan")
            )

        # Extract usage info if present
        usage_data = data.get("usage", {})
        usage = None
        if usage_data:
            usage = UsageInfo(
                cycle_to_date_data=usage_data.get("ctdData"),
                cycle_to_date_sms=usage_data.get("ctdSms"),
                cycle_to_date_voice=usage_data.get("ctdVoice"),
                data_limit=usage_data.get("dataLimit"),
                sms_limit=usage_data.get("smsLimit"),
                voice_limit=usage_data.get("voiceLimit"),
                overage_limit_reached=usage_data.get("overageLimitReached", False),
                percentage_used=usage_data.get("percentageUsed"),
                cycle_start_date=cls._parse_datetime(usage_data.get("cycleStartDate")),
                cycle_end_date=cls._parse_datetime(usage_data.get("cycleEndDate"))
            )

        return cls(
            notification_type=data.get("notificationType", "Unknown"),
            timestamp=cls._parse_datetime(data.get("timestamp")) or datetime.utcnow(),
            account_id=data.get("accountId"),
            device=device,
            session=session,
            rate_plan=rate_plan,
            usage=usage,
            raw_data=data,
            metadata=data.get("metadata", {})
        )

    @staticmethod
    def _parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
        """Parse datetime string to datetime object."""
        if not dt_str:
            return None
        
        # Try common ISO formats
        formats = [
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(dt_str, fmt)
            except ValueError:
                continue
        
        return None
