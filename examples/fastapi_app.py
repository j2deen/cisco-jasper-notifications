"""
Example FastAPI application for receiving Cisco Jasper push notifications.

This example demonstrates how to:
1. Set up a webhook endpoint with FastAPI
2. Validate incoming notifications
3. Handle different notification types asynchronously
4. Integrate with async workflows
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import logging
import os
from typing import Dict, Any

from jasper_notifications import (
    WebhookReceiver,
    NotificationPayload,
    create_fastapi_endpoint
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Cisco Jasper Webhook Receiver",
    description="API for receiving push notifications from Cisco Jasper IoT Control Center",
    version="0.1.0"
)

# Get shared secret from environment variable
SHARED_SECRET = os.environ.get('JASPER_SHARED_SECRET', 'your-secret-here')

# Initialize webhook receiver
receiver = WebhookReceiver(
    shared_secret=SHARED_SECRET,
    validate_signatures=True,
    max_request_age=300
)


# Handler for session end events
async def handle_session_end(payload: NotificationPayload):
    """Handle session end notifications asynchronously."""
    logger.info(f"Session ended for device {payload.device.iccid}")
    
    if payload.session:
        logger.info(f"  Duration: {payload.session.duration}s")
        logger.info(f"  Data usage: {payload.session.data_usage} MB")
        logger.info(f"  IP: {payload.session.ip_address}")
    
    # Add your async business logic here
    # - Store session data in async database
    # - Send async notifications
    # - Trigger async workflows
    # - etc.


# Handler for data limit alerts
async def handle_data_limit(payload: NotificationPayload):
    """Handle data limit notifications asynchronously."""
    logger.warning(f"Data limit alert for device {payload.device.iccid}")
    
    if payload.usage:
        logger.info(f"  Used: {payload.usage.percentage_used}%")
        logger.info(f"  CTD Data: {payload.usage.cycle_to_date_data} MB")
        logger.info(f"  Limit: {payload.usage.data_limit} MB")
    
    # Add your async business logic here
    # - Send async email/SMS alerts
    # - Update async database
    # - Trigger async rate plan changes
    # - etc.


# Handler for rate plan changes
async def handle_rate_plan_change(payload: NotificationPayload):
    """Handle rate plan change notifications asynchronously."""
    logger.info(f"Rate plan changed for device {payload.device.iccid}")
    
    if payload.rate_plan:
        logger.info(f"  Old: {payload.rate_plan.previous_rate_plan}")
        logger.info(f"  New: {payload.rate_plan.rate_plan}")
    
    # Add your async business logic here
    # - Update billing records
    # - Send customer notifications
    # - etc.


# Default handler
async def handle_default(payload: NotificationPayload):
    """Handle any unregistered notification types."""
    logger.info(f"Received notification type: {payload.notification_type}")


# Register all handlers
receiver.register_handler("SessionEnd", handle_session_end)
receiver.register_handler("DataLimit", handle_data_limit)
receiver.register_handler("RatePlanChange", handle_rate_plan_change)
receiver.register_default_handler(handle_default)


@app.post("/webhook/jasper")
async def jasper_webhook(request: Request) -> Dict[str, Any]:
    """
    Webhook endpoint for Cisco Jasper notifications.
    
    Configure this URL in Control Center automation rules.
    Example: https://your-domain.com/webhook/jasper
    
    Returns:
        JSON response with status
    """
    return await create_fastapi_endpoint(receiver)(request)


@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "jasper-webhook-receiver"
    }


@app.get("/")
async def root() -> Dict[str, Any]:
    """Root endpoint with API information."""
    return {
        "service": "Cisco Jasper Webhook Receiver",
        "version": "0.1.0",
        "endpoints": {
            "webhook": "/webhook/jasper",
            "health": "/health",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    # Run the FastAPI app
    port = int(os.environ.get('PORT', 8000))
    uvicorn.run(
        "fastapi_app:app",
        host="0.0.0.0",
        port=port,
        reload=False  # Set to True for development
    )
