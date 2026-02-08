#!/usr/bin/env python3
"""
WhatsApp Webhook Server
-----------------------
Receives incoming WhatsApp messages via Twilio webhook and processes
approval commands. This enables approving/rejecting actions directly
from WhatsApp without needing to manually move files.

Commands:
- "approve <code>" - Approve an action
- "reject <code>" - Reject an action
- "list" - List pending approvals
- "status" - Show system status
- "help" - Show available commands
"""

import os
import json
import hashlib
from datetime import datetime
from pathlib import Path
from flask import Flask, request, Response
from twilio.twiml.messaging_response import MessagingResponse
from twilio.request_validator import RequestValidator

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / '.env')
except ImportError:
    pass

from approval_processor import ApprovalProcessor
from notification_hub import NotificationHub

# Configuration
VAULT_DIR = Path(__file__).parent / "AI_Employee_Vault"
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN', '')
WEBHOOK_PORT = int(os.getenv('WEBHOOK_PORT', 5000))
VALIDATE_WEBHOOK = os.getenv('VALIDATE_WEBHOOK', 'false').lower() == 'true'

app = Flask(__name__)
approval_processor = ApprovalProcessor(str(VAULT_DIR))
notification_hub = NotificationHub(str(VAULT_DIR))


def validate_twilio_request(f):
    """Decorator to validate Twilio webhook requests."""
    def wrapper(*args, **kwargs):
        if not VALIDATE_WEBHOOK:
            return f(*args, **kwargs)

        validator = RequestValidator(TWILIO_AUTH_TOKEN)
        url = request.url
        post_vars = request.form.to_dict()
        signature = request.headers.get('X-Twilio-Signature', '')

        if not validator.validate(url, post_vars, signature):
            return Response('Invalid request', status=403)

        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper


@app.route('/webhook/whatsapp', methods=['POST'])
@validate_twilio_request
def whatsapp_webhook():
    """Handle incoming WhatsApp messages."""
    incoming_msg = request.form.get('Body', '').strip().lower()
    from_number = request.form.get('From', '')

    # Log incoming message
    log_message(from_number, incoming_msg)

    # Create response
    resp = MessagingResponse()
    msg = resp.message()

    # Process commands
    response_text = process_command(incoming_msg, from_number)
    msg.body(response_text)

    return Response(str(resp), mimetype='application/xml')


def process_command(message: str, from_number: str) -> str:
    """Process incoming WhatsApp command and return response."""
    parts = message.strip().split(maxsplit=1)
    command = parts[0].lower() if parts else ''
    args = parts[1] if len(parts) > 1 else ''

    timestamp = datetime.now().strftime('%H:%M')

    if command in ['approve', 'yes', 'ok', 'y', 'a']:
        return handle_approve(args, timestamp)

    elif command in ['reject', 'no', 'deny', 'n', 'r']:
        return handle_reject(args, timestamp)

    elif command in ['list', 'pending', 'l', 'p']:
        return handle_list(timestamp)

    elif command in ['status', 's']:
        return handle_status(timestamp)

    elif command in ['help', 'h', '?']:
        return handle_help()

    elif command in ['quick', 'q']:
        return handle_quick_approve(args, timestamp)

    else:
        # Check if it's just a code (quick approve)
        if message.strip().isalnum() and len(message.strip()) <= 8:
            return handle_approve(message.strip(), timestamp)

        return f"""Unknown command: "{command}"

Reply with "help" to see available commands."""


def handle_approve(code: str, timestamp: str) -> str:
    """Handle approval command."""
    if not code:
        # List pending and ask for code
        pending = approval_processor.get_pending_approvals()
        if not pending:
            return "No pending approvals."

        response = "Which item to approve? Reply with the code:\n\n"
        for item in pending[:5]:
            response += f"{item['code']}: {item['summary']}\n"
        return response

    result = approval_processor.approve(code.upper())

    if result['success']:
        return f"Approved at {timestamp}\n\n{result['message']}\n\nAction will be executed shortly."
    else:
        return f"Approval failed: {result['message']}"


def handle_reject(code: str, timestamp: str) -> str:
    """Handle rejection command."""
    if not code:
        pending = approval_processor.get_pending_approvals()
        if not pending:
            return "No pending approvals to reject."

        response = "Which item to reject? Reply with the code:\n\n"
        for item in pending[:5]:
            response += f"{item['code']}: {item['summary']}\n"
        return response

    result = approval_processor.reject(code.upper())

    if result['success']:
        return f"Rejected at {timestamp}\n\n{result['message']}"
    else:
        return f"Rejection failed: {result['message']}"


def handle_list(timestamp: str) -> str:
    """List all pending approvals."""
    pending = approval_processor.get_pending_approvals()

    if not pending:
        return f"No pending approvals as of {timestamp}"

    response = f"Pending Approvals ({len(pending)}):\n\n"

    for item in pending:
        response += f"*{item['code']}*: {item['type']}\n"
        response += f"  {item['summary']}\n"
        response += f"  Created: {item['created']}\n\n"

    response += "\nReply 'approve <code>' or 'reject <code>'"
    return response


def handle_status(timestamp: str) -> str:
    """Show system status."""
    status = approval_processor.get_system_status()

    response = f"AI Employee Status ({timestamp})\n\n"
    response += f"Pending: {status['pending_count']}\n"
    response += f"Approved Today: {status['approved_today']}\n"
    response += f"Rejected Today: {status['rejected_today']}\n"
    response += f"Active Watchers: {status['active_watchers']}\n"

    if status['recent_actions']:
        response += "\nRecent Actions:\n"
        for action in status['recent_actions'][:3]:
            response += f"- {action}\n"

    return response


def handle_help() -> str:
    """Show help message."""
    return """AI Employee Commands:

*approve <code>* - Approve action
*reject <code>* - Reject action
*list* - Show pending approvals
*status* - System status
*help* - This message

Quick commands:
- Just reply with code to approve
- *y/yes/ok* + code = approve
- *n/no* + code = reject

Example:
"approve AB12" or just "AB12" """


def handle_quick_approve(args: str, timestamp: str) -> str:
    """Handle quick approval of multiple items."""
    if not args:
        return "Usage: quick <code1> <code2> ..."

    codes = args.upper().split()
    results = []

    for code in codes:
        result = approval_processor.approve(code)
        status = "OK" if result['success'] else "FAIL"
        results.append(f"{code}: {status}")

    return f"Quick approve results:\n" + "\n".join(results)


def log_message(from_number: str, message: str):
    """Log incoming message for audit."""
    log_dir = VAULT_DIR / 'Logs'
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / f'whatsapp_{datetime.now().strftime("%Y-%m-%d")}.json'

    entry = {
        'timestamp': datetime.now().isoformat(),
        'from': from_number[-4:] if from_number else 'unknown',  # Last 4 digits only
        'message': message,
        'type': 'incoming'
    }

    try:
        if log_file.exists():
            logs = json.loads(log_file.read_text())
        else:
            logs = []

        logs.append(entry)
        log_file.write_text(json.dumps(logs, indent=2))
    except Exception as e:
        print(f"Failed to log message: {e}")


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}


@app.route('/webhook/test', methods=['GET', 'POST'])
def test_webhook():
    """Test endpoint for debugging."""
    return {
        'status': 'ok',
        'pending_approvals': len(approval_processor.get_pending_approvals()),
        'timestamp': datetime.now().isoformat()
    }


def run_server(port: int = None, debug: bool = False):
    """Run the webhook server."""
    port = port or WEBHOOK_PORT
    print("=" * 60)
    print("WhatsApp Webhook Server")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Vault: {VAULT_DIR}")
    print(f"Validation: {'Enabled' if VALIDATE_WEBHOOK else 'Disabled'}")
    print("=" * 60)
    print("\nEndpoints:")
    print(f"  POST /webhook/whatsapp - Twilio webhook")
    print(f"  GET  /health - Health check")
    print(f"  GET  /webhook/test - Test endpoint")
    print("\nConfigure Twilio webhook URL:")
    print(f"  https://your-domain.com/webhook/whatsapp")
    print("=" * 60)

    app.run(host='0.0.0.0', port=port, debug=debug)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='WhatsApp Webhook Server')
    parser.add_argument('--port', type=int, default=WEBHOOK_PORT, help='Server port')
    parser.add_argument('--debug', action='store_true', help='Debug mode')

    args = parser.parse_args()
    run_server(port=args.port, debug=args.debug)
