"""
AI Employee Web Dashboard
-------------------------
Interactive web-based dashboard for monitoring and controlling the AI Employee system.
Provides real-time status, task management, and approval workflows.

Gold Tier Feature: Interactive UI
"""

import os
import json
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template_string, jsonify, request, redirect, url_for
from flask_socketio import SocketIO, emit
import threading
import time

# Import social poster
try:
    from social_poster import SocialPoster
    SOCIAL_POSTER_AVAILABLE = True
except ImportError:
    SOCIAL_POSTER_AVAILABLE = False

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'ai-employee-dashboard-secret')
socketio = SocketIO(app, cors_allowed_origins="*")

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', './AI_Employee_Vault'))

# Dashboard HTML template
DASHBOARD_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Employee Dashboard</title>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0f172a;
            color: #e2e8f0;
            min-height: 100vh;
        }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 20px 0;
            border-bottom: 1px solid #334155;
            margin-bottom: 30px;
        }
        h1 { font-size: 1.8rem; color: #60a5fa; }
        .status-badge {
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.9rem;
            font-weight: 600;
        }
        .status-healthy { background: #065f46; color: #6ee7b7; }
        .status-degraded { background: #78350f; color: #fcd34d; }
        .status-error { background: #7f1d1d; color: #fca5a5; }

        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .card {
            background: #1e293b;
            border-radius: 12px;
            padding: 20px;
            border: 1px solid #334155;
        }
        .card h2 {
            font-size: 1.1rem;
            color: #94a3b8;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .card h2::before {
            content: '';
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #60a5fa;
        }

        .stat-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; }
        .stat-item {
            background: #0f172a;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }
        .stat-value { font-size: 2rem; font-weight: 700; color: #60a5fa; }
        .stat-label { font-size: 0.8rem; color: #64748b; margin-top: 5px; }

        .task-list { max-height: 400px; overflow-y: auto; }
        .task-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px;
            background: #0f172a;
            border-radius: 8px;
            margin-bottom: 8px;
            border-left: 3px solid #334155;
        }
        .task-item.high { border-left-color: #ef4444; }
        .task-item.normal { border-left-color: #60a5fa; }
        .task-item.low { border-left-color: #22c55e; }
        .task-info { flex: 1; }
        .task-title { font-weight: 500; margin-bottom: 4px; }
        .task-meta { font-size: 0.8rem; color: #64748b; }

        .btn {
            padding: 8px 16px;
            border-radius: 6px;
            border: none;
            cursor: pointer;
            font-size: 0.85rem;
            font-weight: 500;
            transition: all 0.2s;
        }
        .btn-approve { background: #065f46; color: #6ee7b7; }
        .btn-approve:hover { background: #047857; }
        .btn-reject { background: #7f1d1d; color: #fca5a5; }
        .btn-reject:hover { background: #991b1b; }
        .btn-view { background: #1e40af; color: #93c5fd; }
        .btn-view:hover { background: #1d4ed8; }

        .activity-log {
            max-height: 300px;
            overflow-y: auto;
            font-family: monospace;
            font-size: 0.85rem;
        }
        .log-entry {
            padding: 8px 12px;
            border-bottom: 1px solid #334155;
        }
        .log-time { color: #64748b; margin-right: 10px; }
        .log-type { padding: 2px 6px; border-radius: 4px; font-size: 0.75rem; }
        .log-type.email { background: #1e40af; }
        .log-type.social { background: #7c3aed; }
        .log-type.system { background: #475569; }

        .watcher-status {
            display: flex;
            align-items: center;
            padding: 10px;
            background: #0f172a;
            border-radius: 8px;
            margin-bottom: 8px;
        }
        .watcher-indicator {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 12px;
        }
        .watcher-running { background: #22c55e; box-shadow: 0 0 8px #22c55e; }
        .watcher-stopped { background: #ef4444; }
        .watcher-name { flex: 1; font-weight: 500; }

        footer {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #334155;
            text-align: center;
            color: #64748b;
            font-size: 0.85rem;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .live-indicator {
            display: inline-block;
            width: 8px;
            height: 8px;
            background: #22c55e;
            border-radius: 50%;
            margin-right: 8px;
            animation: pulse 2s infinite;
        }

        /* Social Media Styles */
        .social-buttons {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }
        .social-btn {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 12px 20px;
            border-radius: 8px;
            border: none;
            cursor: pointer;
            font-size: 0.9rem;
            font-weight: 600;
            transition: all 0.2s;
        }
        .social-btn svg { width: 20px; height: 20px; }
        .social-btn-linkedin { background: #0077B5; color: white; }
        .social-btn-linkedin:hover { background: #005885; }
        .social-btn-x { background: #1DA1F2; color: white; }
        .social-btn-x:hover { background: #0d8bd9; }
        .post-input {
            width: 100%;
            min-height: 80px;
            background: #0f172a;
            color: #e2e8f0;
            border: 1px solid #334155;
            border-radius: 6px;
            padding: 10px;
            margin-top: 10px;
            resize: vertical;
        }
        .post-result {
            margin-top: 10px;
            padding: 10px;
            border-radius: 6px;
        }
        .post-result.success { background: #065f46; color: #6ee7b7; }
        .post-result.error { background: #7f1d1d; color: #fca5a5; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>AI Employee Dashboard</h1>
            <div>
                <span class="live-indicator"></span>
                <span id="system-status" class="status-badge status-healthy">System Healthy</span>
            </div>
        </header>

        <div class="grid">
            <!-- Stats Overview -->
            <div class="card">
                <h2>Today's Overview</h2>
                <div class="stat-grid">
                    <div class="stat-item">
                        <div class="stat-value" id="tasks-completed">{{ stats.tasks_completed }}</div>
                        <div class="stat-label">Tasks Completed</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="pending-approval">{{ stats.pending_approval }}</div>
                        <div class="stat-label">Pending Approval</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="emails-processed">{{ stats.emails_processed }}</div>
                        <div class="stat-label">Emails Processed</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="social-posts">{{ stats.social_posts }}</div>
                        <div class="stat-label">Social Posts</div>
                    </div>
                </div>
            </div>

            <!-- Watcher Status -->
            <div class="card">
                <h2>Watcher Status</h2>
                <div id="watcher-list">
                    {% for watcher in watchers %}
                    <div class="watcher-status">
                        <div class="watcher-indicator {{ 'watcher-running' if watcher.running else 'watcher-stopped' }}"></div>
                        <span class="watcher-name">{{ watcher.name }}</span>
                        <span class="task-meta">{{ watcher.last_check or 'Never' }}</span>
                    </div>
                    {% endfor %}
                </div>
            </div>

            <!-- Social Media Quick Post -->
            <div class="card">
                <h2>Quick Post</h2>
                <textarea id="postContent" class="post-input" placeholder="What's on your mind?"></textarea>
                <div class="social-buttons" style="margin-top: 10px;">
                    <button class="social-btn social-btn-linkedin" onclick="quickPost('linkedin')">
                        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>
                        LinkedIn
                    </button>
                    <button class="social-btn social-btn-x" onclick="quickPost('x')">
                        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                        X
                    </button>
                </div>
                <div id="postResult" class="post-result" style="display:none;"></div>
            </div>

            <!-- Pending Approvals -->
            <div class="card" style="grid-column: span 2;">
                <h2>Pending Approvals</h2>
                <div class="task-list" id="pending-list">
                    {% for item in pending_items %}
                    <div class="task-item {{ item.priority }}">
                        <div class="task-info">
                            <div class="task-title">{{ item.title }}</div>
                            <div class="task-meta">{{ item.type }} | {{ item.created }}</div>
                        </div>
                        <div>
                            <button class="btn btn-view" onclick="viewItem('{{ item.id }}')">View</button>
                            <button class="btn btn-approve" onclick="approveItem('{{ item.id }}')">Approve</button>
                            <button class="btn btn-reject" onclick="rejectItem('{{ item.id }}')">Reject</button>
                        </div>
                    </div>
                    {% endfor %}
                    {% if not pending_items %}
                    <div class="task-item">
                        <div class="task-info">
                            <div class="task-title" style="color: #64748b;">No pending approvals</div>
                        </div>
                    </div>
                    {% endif %}
                </div>
            </div>

            <!-- Recent Activity -->
            <div class="card" style="grid-column: span 2;">
                <h2>Recent Activity</h2>
                <div class="activity-log" id="activity-log">
                    {% for log in recent_activity %}
                    <div class="log-entry">
                        <span class="log-time">{{ log.time }}</span>
                        <span class="log-type {{ log.type }}">{{ log.type }}</span>
                        {{ log.message }}
                    </div>
                    {% endfor %}
                </div>
            </div>
        </div>

        <footer>
            AI Employee v1.0 - Gold Tier | Last updated: <span id="last-update">{{ last_update }}</span>
        </footer>
    </div>

    <script>
        const socket = io();

        socket.on('connect', () => {
            console.log('Connected to dashboard');
        });

        socket.on('stats_update', (data) => {
            document.getElementById('tasks-completed').textContent = data.tasks_completed;
            document.getElementById('pending-approval').textContent = data.pending_approval;
            document.getElementById('emails-processed').textContent = data.emails_processed;
            document.getElementById('social-posts').textContent = data.social_posts;
            document.getElementById('last-update').textContent = data.timestamp;
        });

        socket.on('new_activity', (data) => {
            const log = document.getElementById('activity-log');
            const entry = document.createElement('div');
            entry.className = 'log-entry';
            entry.innerHTML = `
                <span class="log-time">${data.time}</span>
                <span class="log-type ${data.type}">${data.type}</span>
                ${data.message}
            `;
            log.insertBefore(entry, log.firstChild);
        });

        socket.on('status_update', (data) => {
            const badge = document.getElementById('system-status');
            badge.textContent = data.status;
            badge.className = 'status-badge status-' + data.level;
        });

        function approveItem(id) {
            fetch('/api/approve/' + id, { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        location.reload();
                    } else {
                        alert('Error: ' + data.error);
                    }
                });
        }

        function rejectItem(id) {
            fetch('/api/reject/' + id, { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        location.reload();
                    } else {
                        alert('Error: ' + data.error);
                    }
                });
        }

        function viewItem(id) {
            window.open('/view/' + id, '_blank');
        }

        // Refresh stats every 30 seconds
        setInterval(() => {
            fetch('/api/stats')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('tasks-completed').textContent = data.tasks_completed;
                    document.getElementById('pending-approval').textContent = data.pending_approval;
                    document.getElementById('emails-processed').textContent = data.emails_processed;
                    document.getElementById('social-posts').textContent = data.social_posts;
                });
        }, 30000);

        // Social Media Quick Post
        function quickPost(platform) {
            const content = document.getElementById('postContent').value;
            const resultEl = document.getElementById('postResult');

            if (!content.trim()) {
                alert('Please enter content to post');
                return;
            }

            resultEl.style.display = 'block';
            resultEl.className = 'post-result';
            resultEl.innerHTML = 'Posting...';

            fetch('/api/social/post', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ platform: platform, content: content })
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    resultEl.className = 'post-result success';
                    resultEl.innerHTML = 'Posted successfully!' + (data.url ? ' <a href="' + data.url + '" target="_blank" style="color:inherit;">View</a>' : '');
                    document.getElementById('postContent').value = '';
                } else {
                    resultEl.className = 'post-result error';
                    resultEl.innerHTML = 'Error: ' + (data.error || 'Failed');
                }
            })
            .catch(e => {
                resultEl.className = 'post-result error';
                resultEl.innerHTML = 'Error: ' + e.message;
            });
        }
    </script>
</body>
</html>
'''


def get_stats():
    """Get current system statistics."""
    stats = {
        'tasks_completed': 0,
        'pending_approval': 0,
        'emails_processed': 0,
        'social_posts': 0
    }

    # Count completed tasks
    done_folder = VAULT_PATH / 'Done'
    if done_folder.exists():
        today = datetime.now().date()
        for f in done_folder.glob('*.md'):
            if datetime.fromtimestamp(f.stat().st_mtime).date() == today:
                stats['tasks_completed'] += 1
                if 'EMAIL' in f.name:
                    stats['emails_processed'] += 1
                if 'SOCIAL' in f.name or 'LINKEDIN' in f.name or 'TWITTER' in f.name or 'TWEET' in f.name:
                    stats['social_posts'] += 1

    # Count pending approvals
    pending_folder = VAULT_PATH / 'Pending_Approval'
    if pending_folder.exists():
        stats['pending_approval'] = len(list(pending_folder.glob('*.md')))

    return stats


def get_pending_items():
    """Get list of pending approval items."""
    items = []
    pending_folder = VAULT_PATH / 'Pending_Approval'

    if pending_folder.exists():
        for f in pending_folder.glob('*.md'):
            try:
                content = f.read_text(encoding='utf-8')
                priority = 'normal'
                item_type = 'general'

                if 'priority: high' in content.lower():
                    priority = 'high'
                elif 'priority: low' in content.lower():
                    priority = 'low'

                if 'EMAIL' in f.name:
                    item_type = 'email'
                elif 'SOCIAL' in f.name or 'POST' in f.name:
                    item_type = 'social'
                elif 'PAYMENT' in f.name:
                    item_type = 'payment'

                items.append({
                    'id': f.stem,
                    'title': f.stem.replace('_', ' '),
                    'type': item_type,
                    'priority': priority,
                    'created': datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
                })
            except Exception:
                pass

    return sorted(items, key=lambda x: (x['priority'] != 'high', x['created']), reverse=True)


def get_watchers():
    """Get watcher status."""
    status_file = VAULT_PATH / '.watchdog_status.json'
    watchers = []

    default_watchers = [
        'Gmail Watcher',
        'LinkedIn Watcher',
        'File System Watcher',
        'Xero Watcher',
        'Social Media Watcher'
    ]

    if status_file.exists():
        try:
            status = json.loads(status_file.read_text())
            for name, data in status.get('processes', {}).items():
                watchers.append({
                    'name': name.replace('_', ' ').title(),
                    'running': data.get('is_running', False),
                    'last_check': data.get('last_health_check', '')[:19] if data.get('last_health_check') else None
                })
        except:
            pass

    if not watchers:
        watchers = [{'name': w, 'running': False, 'last_check': None} for w in default_watchers]

    return watchers


def get_recent_activity():
    """Get recent activity from dashboard."""
    activities = []
    dashboard_path = VAULT_PATH / 'Dashboard.md'

    if dashboard_path.exists():
        try:
            content = dashboard_path.read_text(encoding='utf-8')
            if '## Recent Activity' in content:
                section = content.split('## Recent Activity')[1]
                if '##' in section:
                    section = section.split('##')[0]

                for line in section.split('\n')[:20]:
                    if line.strip().startswith('- ['):
                        try:
                            time_part = line.split(']')[0].replace('- [', '')
                            message = line.split(']')[1].strip()

                            log_type = 'system'
                            if 'email' in message.lower():
                                log_type = 'email'
                            elif 'linkedin' in message.lower() or 'social' in message.lower():
                                log_type = 'social'

                            activities.append({
                                'time': time_part,
                                'type': log_type,
                                'message': message
                            })
                        except:
                            pass
        except:
            pass

    return activities


@app.route('/')
def dashboard():
    """Main dashboard page."""
    return render_template_string(
        DASHBOARD_HTML,
        stats=get_stats(),
        pending_items=get_pending_items(),
        watchers=get_watchers(),
        recent_activity=get_recent_activity(),
        last_update=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )


@app.route('/api/stats')
def api_stats():
    """API endpoint for stats."""
    stats = get_stats()
    stats['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return jsonify(stats)


@app.route('/api/approve/<item_id>', methods=['POST'])
def api_approve(item_id):
    """Approve a pending item."""
    try:
        pending_folder = VAULT_PATH / 'Pending_Approval'
        approved_folder = VAULT_PATH / 'Approved'
        approved_folder.mkdir(exist_ok=True)

        source = pending_folder / f'{item_id}.md'
        if source.exists():
            dest = approved_folder / source.name
            source.rename(dest)
            return jsonify({'success': True})
        return jsonify({'success': False, 'error': 'Item not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/reject/<item_id>', methods=['POST'])
def api_reject(item_id):
    """Reject a pending item."""
    try:
        pending_folder = VAULT_PATH / 'Pending_Approval'
        rejected_folder = VAULT_PATH / 'Rejected'
        rejected_folder.mkdir(exist_ok=True)

        source = pending_folder / f'{item_id}.md'
        if source.exists():
            dest = rejected_folder / source.name
            source.rename(dest)
            return jsonify({'success': True})
        return jsonify({'success': False, 'error': 'Item not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/post', methods=['POST'])
def api_social_post():
    """Post to social media platforms."""
    try:
        data = request.get_json()
        platform = data.get('platform', 'linkedin')
        content = data.get('content', '')
        hashtags = data.get('hashtags', [])

        if not content:
            return jsonify({'success': False, 'error': 'Content is required'})

        if not SOCIAL_POSTER_AVAILABLE:
            return jsonify({'success': False, 'error': 'Social poster not available'})

        poster = SocialPoster(vault_path=str(VAULT_PATH))

        if platform == 'linkedin':
            result = poster.post_to_linkedin(content, hashtags=hashtags)
        elif platform == 'x':
            result = poster.post_to_x(content)
        else:
            return jsonify({'success': False, 'error': f'Unknown platform: {platform}'})

        return jsonify({
            'success': result.success,
            'post_id': result.post_id,
            'url': result.url,
            'message': result.message,
            'error': result.error,
            'simulated': result.simulated
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/view/<item_id>')
def view_item(item_id):
    """View a pending item."""
    pending_folder = VAULT_PATH / 'Pending_Approval'
    filepath = pending_folder / f'{item_id}.md'

    if filepath.exists():
        content = filepath.read_text(encoding='utf-8')
        return f'''
        <html>
        <head>
            <title>View: {item_id}</title>
            <style>
                body {{ font-family: monospace; background: #1e293b; color: #e2e8f0; padding: 20px; }}
                pre {{ background: #0f172a; padding: 20px; border-radius: 8px; overflow-x: auto; }}
            </style>
        </head>
        <body>
            <h1>{item_id}</h1>
            <pre>{content}</pre>
            <p><a href="/" style="color: #60a5fa;">Back to Dashboard</a></p>
        </body>
        </html>
        '''
    return 'Item not found', 404


def broadcast_update():
    """Background task to broadcast updates."""
    while True:
        time.sleep(10)
        stats = get_stats()
        stats['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        socketio.emit('stats_update', stats)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='AI Employee Web Dashboard')
    parser.add_argument('--host', default='127.0.0.1', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--vault', default='./AI_Employee_Vault', help='Path to vault')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')

    args = parser.parse_args()
    VAULT_PATH = Path(args.vault)

    # Start background update thread
    update_thread = threading.Thread(target=broadcast_update, daemon=True)
    update_thread.start()

    print(f'Starting AI Employee Dashboard at http://{args.host}:{args.port}')
    socketio.run(app, host=args.host, port=args.port, debug=args.debug)
