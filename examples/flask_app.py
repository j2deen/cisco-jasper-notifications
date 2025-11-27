"""
Example Flask application for receiving Cisco Jasper push notifications.

This example demonstrates how to:
1. Set up a webhook endpoint
2. Validate incoming notifications
3. Handle different notification types
4. Integrate with your application logic
"""

from flask import Flask, request, jsonify
import logging
import os

from jasper_notifications import (
    WebhookReceiver,
    NotificationPayload,
    create_flask_endpoint
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Get shared secret from environment variable
SHARED_SECRET = os.environ.get('JASPER_SHARED_SECRET', 'your-secret-here')

# Initialize webhook receiver
receiver = WebhookReceiver(
    shared_secret=SHARED_SECRET,
    validate_signatures=True,  # Enable signature validation
    max_request_age=300  # 5 minutes
)


# Handler for session end events
def handle_session_end(payload: NotificationPayload):
    """Handle session end notifications."""
    logger.info(f"Session ended for device {payload.device.iccid}")
    
    if payload.session:
        logger.info(f"  Duration: {payload.session.duration}s")
        logger.info(f"  Data usage: {payload.session.data_usage} MB")
        logger.info(f"  IP: {payload.session.ip_address}")
    
    # Add your business logic here
    # - Store session data in database
    # - Trigger billing calculations
    # - Send alerts if usage is high
    # - etc.


# Handler for data limit alerts
def handle_data_limit(payload: NotificationPayload):
    """Handle data limit notifications."""
    logger.warning(f"Data limit alert for device {payload.device.iccid}")
    
    if payload.usage:
        logger.info(f"  Used: {payload.usage.percentage_used}%")
        logger.info(f"  CTD Data: {payload.usage.cycle_to_date_data} MB")
        logger.info(f"  Limit: {payload.usage.data_limit} MB")
        logger.info(f"  Overage: {payload.usage.overage_limit_reached}")
    
    # Add your business logic here
    # - Send email/SMS alerts to customer
    # - Automatically upgrade rate plan
    # - Throttle device if over limit
    # - etc.


# Handler for rate plan changes
def handle_rate_plan_change(payload: NotificationPayload):
    """Handle rate plan change notifications."""
    logger.info(f"Rate plan changed for device {payload.device.iccid}")
    
    if payload.rate_plan:
        logger.info(f"  Old: {payload.rate_plan.previous_rate_plan}")
        logger.info(f"  New: {payload.rate_plan.rate_plan}")
        logger.info(f"  Date: {payload.rate_plan.change_date}")
    
    # Add your business logic here
    # - Update billing records
    # - Notify customer of change
    # - Update internal inventory
    # - etc.


# Handler for device status changes
def handle_status_change(payload: NotificationPayload):
    """Handle device status change notifications."""
    logger.info(f"Device status changed: {payload.device.iccid}")
    logger.info(f"  New status: {payload.device.status}")
    
    # Add your business logic here
    # - Update device inventory
    # - Trigger provisioning workflows
    # - Send notifications
    # - etc.


# Default handler for unhandled notification types
def handle_default(payload: NotificationPayload):
    """Handle any unregistered notification types."""
    logger.info(f"Received notification type: {payload.notification_type}")
    logger.debug(f"Raw data: {payload.raw_data}")
    
    # Add your business logic here
    # - Log unknown events
    # - Store for later analysis
    # - etc.


# Register all handlers
receiver.register_handler("SessionEnd", handle_session_end)
receiver.register_handler("DataLimit", handle_data_limit)
receiver.register_handler("RatePlanChange", handle_rate_plan_change)
receiver.register_handler("StatusChange", handle_status_change)
receiver.register_default_handler(handle_default)


# Create webhook endpoint using helper function
@app.route('/webhook/jasper', methods=['POST'])
def jasper_webhook():
    """
    Webhook endpoint for Cisco Jasper notifications.
    
    Configure this URL in Control Center automation rules.
    Example: https://your-domain.com/webhook/jasper
    """
    return create_flask_endpoint(receiver)()


# Alternative: Manual implementation without helper
@app.route('/webhook/jasper/manual', methods=['POST'])
def jasper_webhook_manual():
    """
    Alternative manual implementation of webhook endpoint.
    
    This shows how to manually handle the request if you need
    more control over the processing.
    """
    try:
        # Get request data
        payload = request.get_data()
        headers = dict(request.headers)
        
        # Process notification
        notification = receiver.process_notification(
            payload=payload,
            headers=headers
        )
        
        # You can access the parsed notification here
        logger.info(f"Processed: {notification.notification_type}")
        
        # Return success response
        return jsonify(receiver.create_success_response()), 200
        
    except Exception as e:
        logger.error(f"Error processing notification: {e}")
        return jsonify(receiver.create_error_response(str(e))), 400


# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "jasper-webhook-receiver"
    }), 200


# Root endpoint with documentation
@app.route('/', methods=['GET'])
def index():
    """Display endpoint information."""
    return jsonify({
        "service": "Cisco Jasper Webhook Receiver",
        "endpoints": {
            "webhook": "/webhook/jasper",
            "health": "/health"
        },
        "documentation": "https://github.com/your-repo/cisco-jasper-notifications"
    }), 200


if __name__ == '__main__':
    # Run the Flask app
    # For production, use a proper WSGI server like gunicorn or uwsgi
    port = int(os.environ.get('PORT', 5000))
    app.run(
        host='0.0.0.0',
        port=port,
        debug=False  # Set to False in production
    )
