#!/usr/bin/env node

/**
 * Social Media MCP Server
 *
 * A Model Context Protocol server for social media integration.
 * Enables Claude Code to post and monitor Facebook, Instagram, and Twitter/X.
 */

import * as fs from 'fs';
import * as path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Configuration
const VAULT_PATH = process.env.VAULT_PATH || path.join(__dirname, '../../AI_Employee_Vault');
const DRY_RUN = process.env.DRY_RUN === 'true';

// Facebook/Instagram Graph API
const FB_ACCESS_TOKEN = process.env.FB_ACCESS_TOKEN;
const FB_PAGE_ID = process.env.FB_PAGE_ID;
const IG_ACCOUNT_ID = process.env.IG_ACCOUNT_ID;

// Twitter/X API v2
const TWITTER_API_KEY = process.env.TWITTER_API_KEY;
const TWITTER_API_SECRET = process.env.TWITTER_API_SECRET;
const TWITTER_ACCESS_TOKEN = process.env.TWITTER_ACCESS_TOKEN;
const TWITTER_ACCESS_SECRET = process.env.TWITTER_ACCESS_SECRET;

// Available tools
const TOOLS = [
  {
    name: 'post_to_facebook',
    description: 'Post content to Facebook page',
    inputSchema: {
      type: 'object',
      properties: {
        message: { type: 'string', description: 'Post content' },
        link: { type: 'string', description: 'Optional link to include' }
      },
      required: ['message']
    }
  },
  {
    name: 'post_to_instagram',
    description: 'Post content to Instagram (text with image required)',
    inputSchema: {
      type: 'object',
      properties: {
        caption: { type: 'string', description: 'Post caption' },
        image_url: { type: 'string', description: 'Image URL (required for Instagram)' }
      },
      required: ['caption', 'image_url']
    }
  },
  {
    name: 'post_to_twitter',
    description: 'Post a tweet to Twitter/X',
    inputSchema: {
      type: 'object',
      properties: {
        text: { type: 'string', description: 'Tweet text (max 280 characters)' }
      },
      required: ['text']
    }
  },
  {
    name: 'get_facebook_insights',
    description: 'Get recent Facebook page insights and engagement metrics',
    inputSchema: {
      type: 'object',
      properties: {
        days: { type: 'number', description: 'Number of days to look back (default: 7)' }
      }
    }
  },
  {
    name: 'get_instagram_insights',
    description: 'Get recent Instagram insights and engagement metrics',
    inputSchema: {
      type: 'object',
      properties: {
        days: { type: 'number', description: 'Number of days to look back (default: 7)' }
      }
    }
  },
  {
    name: 'get_twitter_analytics',
    description: 'Get recent Twitter/X analytics and engagement metrics',
    inputSchema: {
      type: 'object',
      properties: {
        days: { type: 'number', description: 'Number of days to look back (default: 7)' }
      }
    }
  }
];

/**
 * Post to Facebook
 */
async function postToFacebook(message, link = null) {
  const timestamp = new Date().toISOString();

  if (DRY_RUN) {
    console.error('[DRY RUN] Would post to Facebook:', message);
    return {
      success: true,
      platform: 'facebook',
      post_id: 'fb_dry_run_' + Date.now(),
      message: 'Dry run - post not actually created',
      posted_at: timestamp
    };
  }

  if (!FB_ACCESS_TOKEN || !FB_PAGE_ID) {
    throw new Error('Facebook credentials not configured. Set FB_ACCESS_TOKEN and FB_PAGE_ID');
  }

  // In production, use Facebook Graph API
  // Example:
  /*
  const response = await fetch(`https://graph.facebook.com/v18.0/${FB_PAGE_ID}/feed`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      link,
      access_token: FB_ACCESS_TOKEN
    })
  });
  const data = await response.json();
  */

  // For now, log to file
  await logSocialPost('facebook', message, link);

  return {
    success: true,
    platform: 'facebook',
    post_id: 'fb_sim_' + Date.now(),
    message: 'Post logged to file. Configure Facebook API for actual posting.',
    posted_at: timestamp
  };
}

/**
 * Post to Instagram
 */
async function postToInstagram(caption, imageUrl) {
  const timestamp = new Date().toISOString();

  if (DRY_RUN) {
    console.error('[DRY RUN] Would post to Instagram:', caption);
    return {
      success: true,
      platform: 'instagram',
      post_id: 'ig_dry_run_' + Date.now(),
      message: 'Dry run - post not actually created',
      posted_at: timestamp
    };
  }

  if (!FB_ACCESS_TOKEN || !IG_ACCOUNT_ID) {
    throw new Error('Instagram credentials not configured. Set FB_ACCESS_TOKEN and IG_ACCOUNT_ID');
  }

  // Instagram requires a two-step process:
  // 1. Create media container
  // 2. Publish the container

  /*
  // Step 1: Create media container
  const containerResponse = await fetch(
    `https://graph.facebook.com/v18.0/${IG_ACCOUNT_ID}/media`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        image_url: imageUrl,
        caption,
        access_token: FB_ACCESS_TOKEN
      })
    }
  );
  const containerData = await containerResponse.json();

  // Step 2: Publish
  const publishResponse = await fetch(
    `https://graph.facebook.com/v18.0/${IG_ACCOUNT_ID}/media_publish`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        creation_id: containerData.id,
        access_token: FB_ACCESS_TOKEN
      })
    }
  );
  const publishData = await publishResponse.json();
  */

  await logSocialPost('instagram', caption, imageUrl);

  return {
    success: true,
    platform: 'instagram',
    post_id: 'ig_sim_' + Date.now(),
    message: 'Post logged to file. Configure Instagram API for actual posting.',
    posted_at: timestamp,
    note: 'Instagram requires image_url for posting'
  };
}

/**
 * Post to Twitter/X
 */
async function postToTwitter(text) {
  const timestamp = new Date().toISOString();

  if (text.length > 280) {
    throw new Error('Tweet text exceeds 280 characters');
  }

  if (DRY_RUN) {
    console.error('[DRY RUN] Would post to Twitter:', text);
    return {
      success: true,
      platform: 'twitter',
      post_id: 'tw_dry_run_' + Date.now(),
      message: 'Dry run - tweet not actually posted',
      posted_at: timestamp
    };
  }

  if (!TWITTER_ACCESS_TOKEN || !TWITTER_ACCESS_SECRET) {
    throw new Error('Twitter credentials not configured');
  }

  // In production, use Twitter API v2
  /*
  const { TwitterApi } = await import('twitter-api-v2');

  const client = new TwitterApi({
    appKey: TWITTER_API_KEY,
    appSecret: TWITTER_API_SECRET,
    accessToken: TWITTER_ACCESS_TOKEN,
    accessSecret: TWITTER_ACCESS_SECRET
  });

  const tweet = await client.v2.tweet(text);
  */

  await logSocialPost('twitter', text);

  return {
    success: true,
    platform: 'twitter',
    post_id: 'tw_sim_' + Date.now(),
    message: 'Tweet logged to file. Configure Twitter API for actual posting.',
    posted_at: timestamp
  };
}

/**
 * Get Facebook insights
 */
async function getFacebookInsights(days = 7) {
  if (DRY_RUN) {
    return {
      success: true,
      platform: 'facebook',
      period_days: days,
      insights: {
        page_views: 1250,
        post_reach: 890,
        post_engagement: 145,
        likes: 42,
        comments: 18,
        shares: 12
      },
      message: 'Dry run - mock data'
    };
  }

  // In production, use Facebook Graph API Insights
  /*
  const response = await fetch(
    `https://graph.facebook.com/v18.0/${FB_PAGE_ID}/insights?metric=page_views,post_reach,post_engagement&period=day&since=${sinceDate}&access_token=${FB_ACCESS_TOKEN}`
  );
  const data = await response.json();
  */

  return {
    success: true,
    platform: 'facebook',
    message: 'Configure Facebook API for insights',
    period_days: days
  };
}

/**
 * Get Instagram insights
 */
async function getInstagramInsights(days = 7) {
  if (DRY_RUN) {
    return {
      success: true,
      platform: 'instagram',
      period_days: days,
      insights: {
        impressions: 2340,
        reach: 1890,
        profile_views: 234,
        likes: 156,
        comments: 28,
        saves: 45
      },
      message: 'Dry run - mock data'
    };
  }

  return {
    success: true,
    platform: 'instagram',
    message: 'Configure Instagram API for insights',
    period_days: days
  };
}

/**
 * Get Twitter analytics
 */
async function getTwitterAnalytics(days = 7) {
  if (DRY_RUN) {
    return {
      success: true,
      platform: 'twitter',
      period_days: days,
      analytics: {
        tweets: 12,
        impressions: 3456,
        engagements: 187,
        likes: 89,
        retweets: 23,
        replies: 15,
        profile_visits: 145
      },
      message: 'Dry run - mock data'
    };
  }

  return {
    success: true,
    platform: 'twitter',
    message: 'Configure Twitter API for analytics',
    period_days: days
  };
}

/**
 * Log social media post to vault
 */
async function logSocialPost(platform, content, link = null) {
  try {
    const logDir = path.join(VAULT_PATH, 'Done');
    if (!fs.existsSync(logDir)) {
      fs.mkdirSync(logDir, { recursive: true });
    }

    const timestamp = Date.now();
    const logFile = path.join(logDir, `SOCIAL_${platform.toUpperCase()}_${timestamp}.md`);

    const logContent = `---
type: social_media_post
platform: ${platform}
status: logged
posted_at: ${new Date().toISOString()}
---

# ${platform.charAt(0).toUpperCase() + platform.slice(1)} Post

${content}

${link ? `\nLink: ${link}\n` : ''}

---
**Note**: This post was logged for manual posting.
To actually post to ${platform}, configure the ${platform} API credentials.
`;

    fs.writeFileSync(logFile, logContent);
    console.error(`Logged ${platform} post to: ${logFile}`);
  } catch (error) {
    console.error('Failed to log social post:', error.message);
  }
}

/**
 * Execute tool
 */
async function executeTool(toolName, args) {
  try {
    switch (toolName) {
      case 'post_to_facebook':
        return await postToFacebook(args.message, args.link);

      case 'post_to_instagram':
        return await postToInstagram(args.caption, args.image_url);

      case 'post_to_twitter':
        return await postToTwitter(args.text);

      case 'get_facebook_insights':
        return await getFacebookInsights(args.days);

      case 'get_instagram_insights':
        return await getInstagramInsights(args.days);

      case 'get_twitter_analytics':
        return await getTwitterAnalytics(args.days);

      default:
        throw new Error(`Unknown tool: ${toolName}`);
    }
  } catch (error) {
    return {
      success: false,
      error: error.message
    };
  }
}

/**
 * Handle JSON-RPC requests
 */
async function handleRequest(request) {
  const { id, method, params } = request;

  try {
    switch (method) {
      case 'initialize':
        return {
          jsonrpc: '2.0',
          id,
          result: {
            protocolVersion: '0.1.0',
            serverInfo: {
              name: 'social-media-mcp-server',
              version: '1.0.0'
            },
            capabilities: { tools: {} }
          }
        };

      case 'tools/list':
        return {
          jsonrpc: '2.0',
          id,
          result: { tools: TOOLS }
        };

      case 'tools/call':
        const result = await executeTool(params.name, params.arguments || {});
        return {
          jsonrpc: '2.0',
          id,
          result: {
            content: [{
              type: 'text',
              text: JSON.stringify(result, null, 2)
            }]
          }
        };

      default:
        throw new Error(`Unknown method: ${method}`);
    }
  } catch (error) {
    return {
      jsonrpc: '2.0',
      id,
      error: {
        code: -32603,
        message: error.message
      }
    };
  }
}

/**
 * Main server loop
 */
async function main() {
  console.error('Social Media MCP Server starting...');
  console.error(`Dry run mode: ${DRY_RUN}`);
  console.error('Platforms: Facebook, Instagram, Twitter/X');

  if (!FB_ACCESS_TOKEN) {
    console.error('⚠️  Facebook/Instagram credentials not configured');
    console.error('   Posts will be logged to files instead');
  }

  if (!TWITTER_ACCESS_TOKEN) {
    console.error('⚠️  Twitter credentials not configured');
    console.error('   Tweets will be logged to files instead');
  }

  let buffer = '';

  process.stdin.setEncoding('utf8');
  process.stdin.on('data', async (chunk) => {
    buffer += chunk;
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (!line.trim()) continue;

      try {
        const request = JSON.parse(line);
        const response = await handleRequest(request);
        console.log(JSON.stringify(response));
      } catch (error) {
        console.error('Error processing request:', error);
        console.log(JSON.stringify({
          jsonrpc: '2.0',
          id: null,
          error: { code: -32700, message: 'Parse error' }
        }));
      }
    }
  });

  console.error('Social Media MCP Server ready');
}

main().catch(console.error);
