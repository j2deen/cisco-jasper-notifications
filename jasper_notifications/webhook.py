"""
Webhook receiver and validator for Cisco Jasper push notifications.
"""

import hmac
import hashlib
import json
import logging
from typing import Optional, Callable, Dict, Any, Union
from datetime import datetime, timedelta

from .models import NotificationPayload
from .exceptions import SignatureError, PayloadError, ConfigurationError


logger = logging.getLogger(__name__)


class WebhookValidator:
    """
    Validates webhook requests from Cisco Jasper Control Center.
    
    Implements HMAC SHA256 signature verification to ensure requests
    are authentic and from a trusted source.
    """

    def __init__(self, shared_secret: str):
        """
        Initialize validator with shared secret.
        
        Args:
            shared_secret: The Push API Shared Secret configured in
                          Control Center (Admin > Account Profile > Edit)
        
        Raises:
            ConfigurationError: If shared_secret is empty
        """
        if not shared_secret:
            raise ConfigurationError("Shared secret cannot be empty")
        
        self.shared_secret = shared_secret.encode('utf-8')

    def validate_signature(
        self,
        timestamp: str,
        signature: str,
        max_age_seconds: int = 300
    ) -> bool:
        """
        Validate the HMAC signature of a webhook request.
        
        Args:
            timestamp: The timestamp from X-Cisco-Timestamp header
            signature: The signature from X-Cisco-Signature header
            max_age_seconds: Maximum age of request in seconds (default 5 minutes)
        
        Returns:
            True if signature is valid
            
        Raises:
            SignatureError: If signature validation fails
        """
        if not timestamp or not signature:
            raise SignatureError("Missing timestamp or signature")

        # Verify timestamp is recent to prevent replay attacks
        try:
            ts = int(timestamp)
            current_time = int(datetime.utcnow().timestamp())
            
            if abs(current_time - ts) > max_age_seconds:
                raise SignatureError(
                    f"Timestamp too old or in future. "
                    f"Difference: {abs(current_time - ts)} seconds"
                )
        except ValueError:
            raise SignatureError("Invalid timestamp format")

        # Compute expected signature
        expected_signature = self._compute_signature(timestamp)

        # Compare signatures (constant-time comparison)
        if not hmac.compare_digest(expected_signature, signature):
            raise SignatureError("Signature verification failed")

        return True

    def _compute_signature(self, timestamp: str) -> str:
        """
        Compute HMAC SHA256 signature for given timestamp.
        
        Args:
            timestamp: Unix timestamp as string
            
        Returns:
            Hexadecimal signature string
        """
        message = timestamp.encode('utf-8')
        signature = hmac.new(
            self.shared_secret,
            message,
            hashlib.sha256
        ).hexdigest()
        return signature


class WebhookReceiver:
    """
    Main webhook receiver for processing Cisco Jasper push notifications.
    
    Handles validation, parsing, and routing of notifications to
    appropriate handlers.
    """

    def __init__(
        self,
        shared_secret: str,
        validate_signatures: bool = True,
        max_request_age: int = 300
    ):
        """
        Initialize webhook receiver.
        
        Args:
            shared_secret: Push API Shared Secret from Control Center
            validate_signatures: Whether to validate HMAC signatures (default True)
            max_request_age: Maximum age of requests in seconds (default 300)
        """
        self.validator = WebhookValidator(shared_secret)
        self.validate_signatures = validate_signatures
        self.max_request_age = max_request_age
        self._handlers: Dict[str, Callable] = {}
        self._default_handler: Optional[Callable] = None

    def register_handler(
        self,
        notification_type: str,
        handler: Callable[[NotificationPayload], Any]
    ):
        """
        Register a handler function for a specific notification type.
        
        Args:
            notification_type: Type of notification (e.g., "SessionEnd")
            handler: Callable that takes NotificationPayload as argument
            
        Example:
            def handle_session_end(payload):
                print(f"Session ended for device {payload.device.iccid}")
            
            receiver.register_handler("SessionEnd", handle_session_end)
        """
        self._handlers[notification_type] = handler
        logger.debug(f"Registered handler for {notification_type}")

    def register_default_handler(self, handler: Callable[[NotificationPayload], Any]):
        """
        Register a default handler for unregistered notification types.
        
        Args:
            handler: Callable that takes NotificationPayload as argument
        """
        self._default_handler = handler
        logger.debug("Registered default handler")

    def process_notification(
        self,
        payload: Union[str, bytes, Dict[str, Any]],
        timestamp: Optional[str] = None,
        signature: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> NotificationPayload:
        """
        Process an incoming webhook notification.
        
        Args:
            payload: The notification payload (JSON string, bytes, or dict)
            timestamp: X-Cisco-Timestamp header value
            signature: X-Cisco-Signature header value
            headers: Optional dict of all headers (alternative to timestamp/signature)
        
        Returns:
            Parsed NotificationPayload
            
        Raises:
            SignatureError: If signature validation fails
            PayloadError: If payload parsing fails
        """
        # Extract headers if provided as dict
        if headers:
            timestamp = headers.get('X-Cisco-Timestamp') or headers.get('x-cisco-timestamp')
            signature = headers.get('X-Cisco-Signature') or headers.get('x-cisco-signature')

        # Validate signature if enabled
        if self.validate_signatures:
            if not timestamp or not signature:
                raise SignatureError(
                    "Missing required headers: X-Cisco-Timestamp and X-Cisco-Signature"
                )
            self.validator.validate_signature(timestamp, signature, self.max_request_age)

        # Parse payload
        try:
            if isinstance(payload, bytes):
                payload = payload.decode('utf-8')
            
            if isinstance(payload, str):
                data = json.loads(payload)
            else:
                data = payload

            notification = NotificationPayload.from_dict(data)
            
        except json.JSONDecodeError as e:
            raise PayloadError(f"Invalid JSON payload: {e}")
        except Exception as e:
            raise PayloadError(f"Failed to parse payload: {e}")

        # Route to appropriate handler
        self._route_notification(notification)

        return notification

    def _route_notification(self, notification: NotificationPayload):
        """
        Route notification to registered handler.
        
        Args:
            notification: Parsed notification payload
        """
        notification_type = notification.notification_type
        
        handler = self._handlers.get(notification_type)
        
        if handler:
            try:
                handler(notification)
            except Exception as e:
                logger.error(
                    f"Error in handler for {notification_type}: {e}",
                    exc_info=True
                )
        elif self._default_handler:
            try:
                self._default_handler(notification)
            except Exception as e:
                logger.error(
                    f"Error in default handler for {notification_type}: {e}",
                    exc_info=True
                )
        else:
            logger.warning(f"No handler registered for {notification_type}")

    def create_success_response(self) -> Dict[str, Any]:
        """
        Create a successful HTTP 200 response.
        
        Control Center expects HTTP 200 OK for successful processing.
        
        Returns:
            Dict with status and message
        """
        return {
            "status": "success",
            "message": "Notification processed successfully"
        }

    def create_error_response(
        self,
        error_message: str,
        status_code: int = 400
    ) -> Dict[str, Any]:
        """
        Create an error response.
        
        Args:
            error_message: Description of the error
            status_code: HTTP status code
            
        Returns:
            Dict with status, message, and code
        """
        return {
            "status": "error",
            "message": error_message,
            "code": status_code
        }


# Flask integration helper
def create_flask_endpoint(receiver: WebhookReceiver):
    """
    Create a Flask view function for the webhook endpoint.
    
    Args:
        receiver: Configured WebhookReceiver instance
        
    Returns:
        Flask view function
        
    Example:
        from flask import Flask, request
        from jasper_notifications import WebhookReceiver, create_flask_endpoint
        
        app = Flask(__name__)
        receiver = WebhookReceiver(shared_secret="your-secret")
        
        @app.route('/webhook/jasper', methods=['POST'])
        def jasper_webhook():
            return create_flask_endpoint(receiver)()
    """
    def flask_view():
        from flask import request, jsonify
        
        try:
            payload = request.get_data()
            headers = dict(request.headers)
            
            receiver.process_notification(
                payload=payload,
                headers=headers
            )
            
            return jsonify(receiver.create_success_response()), 200
            
        except SignatureError as e:
            logger.warning(f"Signature validation failed: {e}")
            return jsonify(receiver.create_error_response(str(e), 401)), 401
            
        except PayloadError as e:
            logger.error(f"Payload parsing failed: {e}")
            return jsonify(receiver.create_error_response(str(e), 400)), 400
            
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            return jsonify(receiver.create_error_response(
                "Internal server error", 500
            )), 500
    
    return flask_view


# FastAPI integration helper
def create_fastapi_endpoint(receiver: WebhookReceiver):
    """
    Create a FastAPI endpoint function for the webhook.
    
    Args:
        receiver: Configured WebhookReceiver instance
        
    Returns:
        FastAPI endpoint function
        
    Example:
        from fastapi import FastAPI, Request
        from jasper_notifications import WebhookReceiver, create_fastapi_endpoint
        
        app = FastAPI()
        receiver = WebhookReceiver(shared_secret="your-secret")
        
        @app.post('/webhook/jasper')
        async def jasper_webhook(request: Request):
            return await create_fastapi_endpoint(receiver)(request)
    """
    async def fastapi_endpoint(request):
        from fastapi import Request, HTTPException
        from fastapi.responses import JSONResponse
        
        try:
            body = await request.body()
            headers = dict(request.headers)
            
            receiver.process_notification(
                payload=body,
                headers=headers
            )
            
            return JSONResponse(
                content=receiver.create_success_response(),
                status_code=200
            )
            
        except SignatureError as e:
            logger.warning(f"Signature validation failed: {e}")
            raise HTTPException(status_code=401, detail=str(e))
            
        except PayloadError as e:
            logger.error(f"Payload parsing failed: {e}")
            raise HTTPException(status_code=400, detail=str(e))
            
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")
    
    return fastapi_endpoint
