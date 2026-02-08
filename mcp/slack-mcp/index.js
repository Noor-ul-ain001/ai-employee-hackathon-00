const { Server, StdioServerTransport, createHandler, tools, resources } = require('@modelcontextprotocol/sdk/server');
const { WebClient } = require('@slack/web-api');
const express = require('express');
const fs = require('fs').promises;
require('dotenv').config();

// Slack service setup (placeholder - would connect to actual Slack service)
let slackWebClient = null;

// Tool to send Slack message
const sendSlackMessageTool = tools.define({
  name: 'send_slack_message',
  description: 'Send a message to a Slack channel or user',
  inputSchema: {
    type: 'object',
    properties: {
      channel: {
        type: 'string',
        description: 'Slack channel ID or name to send message to'
      },
      message: {
        type: 'string',
        description: 'Message content to send'
      },
      threadTs: {
        type: 'string',
        description: 'Timestamp of parent message to reply in thread (optional)',
        optional: true
      }
    },
    required: ['channel', 'message']
  }
}, async ({ channel, message, threadTs }) => {
  try {
    // In a real implementation, this would connect to Slack API
    // For now, we'll simulate the action
    console.log(`Sending Slack message to ${channel}: ${message}`);
    if (threadTs) {
      console.log(`Replying in thread: ${threadTs}`);
    }

    // In a real implementation, you would:
    // 1. Use the Slack Web API to send the message
    // const result = await slackWebClient.chat.postMessage({
    //   channel: channel,
    //   text: message,
    //   thread_ts: threadTs
    // });

    return {
      success: true,
      ts: `${Date.now()}`, // timestamp
      message: `Slack message sent successfully to ${channel}`
    };
  } catch (error) {
    console.error('Error sending Slack message:', error.message);
    return {
      success: false,
      error: error.message
    };
  }
});

// Tool to read Slack messages
const readSlackMessagesTool = tools.define({
  name: 'read_slack_messages',
  description: 'Read recent messages from a Slack channel',
  inputSchema: {
    type: 'object',
    properties: {
      channel: {
        type: 'string',
        description: 'Slack channel ID or name to read messages from'
      },
      maxResults: {
        type: 'number',
        description: 'Maximum number of messages to return (default: 10)',
        optional: true
      },
      oldest: {
        type: 'string',
        description: 'Timestamp of oldest message to include (optional)',
        optional: true
      }
    },
    required: ['channel']
  }
}, async ({ channel, maxResults = 10, oldest }) => {
  try {
    // In a real implementation, this would fetch from Slack API
    // For now, return a simulated response
    console.log(`Reading Slack messages from ${channel}`);
    
    return {
      success: true,
      messages: [],
      count: 0,
      message: 'Slack messages retrieved successfully'
    };
  } catch (error) {
    console.error('Error reading Slack messages:', error.message);
    return {
      success: false,
      error: error.message
    };
  }
});

// Tool to get Slack channels
const getSlackChannelsTool = tools.define({
  name: 'get_slack_channels',
  description: 'Get list of available Slack channels',
  inputSchema: {
    type: 'object',
    properties: {
      types: {
        type: 'array',
        items: {
          type: 'string',
          enum: ['public', 'private']
        },
        description: 'Types of channels to return (default: ["public"])',
        optional: true
      },
      excludeArchived: {
        type: 'boolean',
        description: 'Exclude archived channels (default: true)',
        optional: true
      }
    }
  }
}, async ({ types = ['public'], excludeArchived = true }) => {
  try {
    // In a real implementation, this would fetch from Slack API
    // For now, return a simulated response
    console.log('Getting Slack channels');
    
    return {
      success: true,
      channels: [],
      count: 0,
      message: 'Slack channels retrieved successfully'
    };
  } catch (error) {
    console.error('Error getting Slack channels:', error.message);
    return {
      success: false,
      error: error.message
    };
  }
});

// Create the MCP server handler
const handler = createHandler({
  tools: {
    send_slack_message: sendSlackMessageTool,
    read_slack_messages: readSlackMessagesTool,
    get_slack_channels: getSlackChannelsTool
  },
  resources: {}
});

// Initialize and start the server
async function startServer() {
  try {
    const server = new Server({
      name: 'slack-mcp',
      version: '1.0.0',
      capabilities: {
        tools: true,
        resources: true
      }
    });

    server.setRequestHandler(handler);

    // Use stdio transport for MCP communication
    const transport = new StdioServerTransport();
    await server.connect(transport);

    console.log('Slack MCP server started and ready to handle requests');
  } catch (error) {
    console.error('Failed to start Slack MCP server:', error.message);
    process.exit(1);
  }
}

// Start the server
startServer();

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('Shutting down Slack MCP server...');
  process.exit(0);
});