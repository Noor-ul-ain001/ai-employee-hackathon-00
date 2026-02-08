# WhatsApp MCP Server

This is a Model Context Protocol (MCP) server that enables Claude Code to send WhatsApp messages using WhatsApp Business API or web automation.

## Features

- Send WhatsApp messages via WhatsApp Business API or WhatsApp Web
- Integration with Claude Code via MCP protocol

## Prerequisites

- Node.js 14+ installed
- WhatsApp Business Account (for API access) OR
- WhatsApp Web access with Playwright
- Properly configured credentials

## Setup

1. **Install dependencies:**
   ```bash
   npm install @modelcontextprotocol/sdk
   npm install puppeteer  # For WhatsApp Web automation
   # OR
   npm install axios       # For WhatsApp Business API
   ```

2. **Configure credentials:**
   - For WhatsApp Business API: Set up API token and phone ID
   - For WhatsApp Web: Prepare for QR code scanning

3. **Configure environment:**
   Copy `.env` file with appropriate credentials.

## Usage

Start the MCP server:
```bash
node whatsapp-mcp.js
```

The server will connect to Claude Code via the MCP protocol and make the WhatsApp tools available.

## Available Tools

### send_whatsapp_message
Sends a WhatsApp message.

Parameters:
- `to` (string): Recipient phone number (with country code)
- `message` (string): Message content
- `media_url` (string, optional): URL to media file to attach

## Claude Code Integration

The server is configured to work with Claude Code through MCP. Make sure your Claude Code settings include the MCP configuration pointing to this server.

## Troubleshooting

- For WhatsApp Web: Ensure QR code is scanned during first run
- For Business API: Verify API credentials and permissions
- Check rate limits for WhatsApp Business API