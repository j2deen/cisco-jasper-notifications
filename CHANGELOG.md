# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2024-01-15

### Added
- Initial release of cisco-jasper-notifications library
- WebhookReceiver class for processing push notifications
- WebhookValidator class for HMAC SHA256 signature verification
- Structured data models (NotificationPayload, DeviceInfo, SessionInfo, etc.)
- Support for all Cisco Jasper notification types
- Handler registration system for routing notifications
- Flask integration helpers
- FastAPI integration helpers
- Comprehensive test suite
- Example applications (Flask, FastAPI, standalone)
- Complete documentation and README
- MIT license

### Security
- HMAC SHA256 signature validation
- Timestamp verification to prevent replay attacks
- Constant-time signature comparison

## [Unreleased]

### Planned
- XML payload support (in addition to JSON)
- Async handler support
- Webhook delivery retry tracking
- Metrics and monitoring helpers
- CLI tool for testing webhooks
- Docker deployment examples
- Kubernetes deployment examples
- Additional integrations (Django, Starlette, etc.)
