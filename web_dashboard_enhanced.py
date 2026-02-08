"""
Enhanced AI Employee Web Dashboard
----------------------------------
Interactive web-based dashboard for monitoring and controlling the AI Employee system.
Provides real-time status, task management, and approval workflows with enhanced
folder browsing and message viewing capabilities.

Gold Tier Feature: Enhanced Interactive UI
"""

import os
import json
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template_string, jsonify, request, redirect, url_for
from flask_socketio import SocketIO, emit
import threading
import time
import markdown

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

# Dashboard HTML template with enhanced folder browsing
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
        .btn-folder { background: #475569; color: #cbd5e1; }
        .btn-folder:hover { background: #64748b; }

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
        
        /* Modal styles */
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        .modal-content {
            background-color: #1e293b;
            margin: 5% auto;
            padding: 20px;
            border: 1px solid #334155;
            border-radius: 12px;
            width: 80%;
            max-width: 900px;
            max-height: 80vh;
            overflow-y: auto;
        }
        .close {
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
        }
        .close:hover {
            color: #fff;
        }
        .file-content {
            background: #0f172a;
            padding: 20px;
            border-radius: 8px;
            white-space: pre-wrap;
            font-family: monospace;
            overflow-x: auto;
        }
        .folder-browser {
            display: flex;
            gap: 20px;
            margin-top: 20px;
        }
        .folder-nav {
            width: 200px;
            background: #0f172a;
            border-radius: 8px;
            padding: 15px;
        }
        .folder-nav ul {
            list-style: none;
            padding: 0;
        }
        .folder-nav li {
            margin-bottom: 8px;
        }
        .folder-nav a {
            display: block;
            padding: 8px 12px;
            background: #1e293b;
            border-radius: 6px;
            text-decoration: none;
            color: #93c5fd;
            transition: background 0.2s;
        }
        .folder-nav a:hover {
            background: #334155;
        }
        .folder-content {
            flex: 1;
            background: #0f172a;
            border-radius: 8px;
            padding: 15px;
        }
        .file-list {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 10px;
        }
        .file-item {
            background: #1e293b;
            padding: 10px;
            border-radius: 6px;
            cursor: pointer;
            transition: background 0.2s;
        }
        .file-item:hover {
            background: #334155;
        }
        .reply-editor {
            margin-top: 15px;
        }
        .reply-textarea {
            width: 100%;
            height: 150px;
            background: #0f172a;
            color: #e2e8f0;
            border: 1px solid #334155;
            border-radius: 6px;
            padding: 10px;
            font-family: monospace;
        }
        .reply-actions {
            margin-top: 10px;
            display: flex;
            gap: 10px;
        }

        /* Social Media Section Styles */
        .social-buttons {
            display: flex;
            gap: 15px;
            margin-bottom: 20px;
        }
        .social-btn {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 15px 25px;
            border-radius: 10px;
            border: none;
            cursor: pointer;
            font-size: 1rem;
            font-weight: 600;
            transition: all 0.3s;
            flex: 1;
            justify-content: center;
        }
        .social-btn svg {
            width: 24px;
            height: 24px;
        }
        .social-btn-linkedin {
            background: linear-gradient(135deg, #0077B5 0%, #005885 100%);
            color: white;
        }
        .social-btn-linkedin:hover {
            background: linear-gradient(135deg, #005885 0%, #004165 100%);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 119, 181, 0.4);
        }
        .social-btn-x {
            background: linear-gradient(135deg, #1DA1F2 0%, #0d8bd9 100%);
            color: white;
        }
        .social-btn-x:hover {
            background: linear-gradient(135deg, #0d8bd9 0%, #0a6aa8 100%);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(29, 161, 242, 0.4);
        }
        .social-btn-both {
            background: linear-gradient(135deg, #7c3aed 0%, #5b21b6 100%);
            color: white;
        }
        .social-btn-both:hover {
            background: linear-gradient(135deg, #5b21b6 0%, #4c1d95 100%);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(124, 58, 237, 0.4);
        }
        .post-composer {
            background: #0f172a;
            border-radius: 10px;
            padding: 20px;
        }
        .post-textarea {
            width: 100%;
            min-height: 120px;
            background: #1e293b;
            color: #e2e8f0;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 15px;
            font-size: 1rem;
            resize: vertical;
            font-family: inherit;
        }
        .post-textarea:focus {
            outline: none;
            border-color: #60a5fa;
        }
        .char-count {
            text-align: right;
            font-size: 0.85rem;
            color: #64748b;
            margin-top: 8px;
        }
        .char-count.warning { color: #fcd34d; }
        .char-count.error { color: #ef4444; }
        .hashtag-input {
            margin-top: 15px;
        }
        .hashtag-input input {
            width: 100%;
            background: #1e293b;
            color: #e2e8f0;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 12px 15px;
            font-size: 0.95rem;
        }
        .hashtag-input input:focus {
            outline: none;
            border-color: #60a5fa;
        }
        .hashtag-input label {
            display: block;
            margin-bottom: 8px;
            color: #94a3b8;
            font-size: 0.9rem;
        }
        .post-result {
            margin-top: 15px;
            padding: 15px;
            border-radius: 8px;
            display: none;
        }
        .post-result.success {
            background: #065f46;
            color: #6ee7b7;
            display: block;
        }
        .post-result.error {
            background: #7f1d1d;
            color: #fca5a5;
            display: block;
        }
        .post-result a {
            color: inherit;
            text-decoration: underline;
        }
        .recent-posts {
            margin-top: 20px;
        }
        .recent-posts h3 {
            color: #94a3b8;
            font-size: 0.95rem;
            margin-bottom: 12px;
        }
        .recent-post-item {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 10px;
            background: #1e293b;
            border-radius: 6px;
            margin-bottom: 8px;
        }
        .recent-post-icon {
            width: 32px;
            height: 32px;
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .recent-post-icon.linkedin { background: #0077B5; }
        .recent-post-icon.x { background: #1DA1F2; }
        .recent-post-icon svg {
            width: 18px;
            height: 18px;
            fill: white;
        }
        .recent-post-info {
            flex: 1;
        }
        .recent-post-text {
            font-size: 0.9rem;
            color: #e2e8f0;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            max-width: 300px;
        }
        .recent-post-meta {
            font-size: 0.8rem;
            color: #64748b;
        }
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
            <div class="card" style="grid-column: span 2;">
                <h2>Social Media Quick Post</h2>
                <div class="social-buttons">
                    <button class="social-btn social-btn-linkedin" onclick="showPostModal('linkedin')">
                        <svg viewBox="0 0 24 24" fill="currentColor">
                            <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/>
                        </svg>
                        Post to LinkedIn
                    </button>
                    <button class="social-btn social-btn-x" onclick="showPostModal('x')">
                        <svg viewBox="0 0 24 24" fill="currentColor">
                            <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
                        </svg>
                        Post to X
                    </button>
                    <button class="social-btn social-btn-both" onclick="showPostModal('both')">
                        <svg viewBox="0 0 24 24" fill="currentColor">
                            <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/>
                        </svg>
                        Post to Both
                    </button>
                </div>
                <div class="post-composer">
                    <textarea id="postContent" class="post-textarea" placeholder="What would you like to share?" oninput="updateCharCount()"></textarea>
                    <div id="charCount" class="char-count">0 / 280 characters</div>
                    <div class="hashtag-input">
                        <label for="hashtags">Hashtags (for LinkedIn, comma-separated)</label>
                        <input type="text" id="hashtags" placeholder="AI, Technology, Innovation">
                    </div>
                    <div id="postResult" class="post-result"></div>
                    <div class="recent-posts" id="recentPosts">
                        <h3>Recent Posts</h3>
                        <div id="recentPostsList">Loading...</div>
                    </div>
                </div>
            </div>

            <!-- Folder Browser -->
            <div class="card" style="grid-column: span 2;">
                <h2>Vault Browser</h2>
                <div class="folder-browser">
                    <div class="folder-nav">
                        <ul>
                            <li><a href="#" onclick="browseFolder('Needs_Action')">Needs Action ({{ folder_counts.Needs_Action }})</a></li>
                            <li><a href="#" onclick="browseFolder('Pending_Approval')">Pending Approval ({{ folder_counts.Pending_Approval }})</a></li>
                            <li><a href="#" onclick="browseFolder('Approved')">Approved ({{ folder_counts.Approved }})</a></li>
                            <li><a href="#" onclick="browseFolder('Done')">Done ({{ folder_counts.Done }})</a></li>
                            <li><a href="#" onclick="browseFolder('Inbox')">Inbox ({{ folder_counts.Inbox }})</a></li>
                            <li><a href="#" onclick="browseFolder('Logs')">Logs ({{ folder_counts.Logs }})</a></li>
                            <li><a href="#" onclick="browseFolder('Accounting')">Accounting ({{ folder_counts.Accounting }})</a></li>
                            <li><a href="#" onclick="browseFolder('Briefings')">Briefings ({{ folder_counts.Briefings }})</a></li>
                        </ul>
                    </div>
                    <div class="folder-content">
                        <div id="folder-content-area">
                            <p>Select a folder to browse its contents</p>
                        </div>
                    </div>
                </div>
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
        
        <!-- Modal for viewing files -->
        <div id="fileModal" class="modal">
            <div class="modal-content">
                <span class="close">&times;</span>
                <h2 id="modalTitle">File Content</h2>
                <div id="fileContent" class="file-content"></div>
                <div id="replyEditor" class="reply-editor" style="display:none;">
                    <textarea id="replyTextarea" class="reply-textarea" placeholder="Edit your reply here..."></textarea>
                    <div class="reply-actions">
                        <button class="btn btn-approve" onclick="updateAndApprove()">Update & Approve</button>
                        <button class="btn btn-reject" onclick="updateAndReject()">Update & Reject</button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const socket = io();
        let currentFileId = null;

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
            fetch('/api/file/' + id)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        document.getElementById('modalTitle').textContent = id;
                        document.getElementById('fileContent').textContent = data.content;
                        
                        // Check if this is a reply file that can be edited
                        if (id.includes('EMAIL') || id.includes('REPLY')) {
                            document.getElementById('replyEditor').style.display = 'block';
                            document.getElementById('replyTextarea').value = data.content;
                            currentFileId = id;
                        } else {
                            document.getElementById('replyEditor').style.display = 'none';
                        }
                        
                        document.getElementById('fileModal').style.display = 'block';
                    } else {
                        alert('Error: ' + data.error);
                    }
                });
        }

        function browseFolder(folderName) {
            fetch('/api/folder/' + folderName)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        let contentHtml = '<h3>' + folderName + '</h3>';
                        if (data.files.length === 0) {
                            contentHtml += '<p>No files in this folder</p>';
                        } else {
                            contentHtml += '<div class="file-list">';
                            data.files.forEach(file => {
                                contentHtml += `
                                    <div class="file-item" onclick="viewItem('${file.id}')">
                                        <strong>${file.name}</strong><br>
                                        <small>${file.modified}</small>
                                    </div>
                                `;
                            });
                            contentHtml += '</div>';
                        }
                        document.getElementById('folder-content-area').innerHTML = contentHtml;
                    } else {
                        document.getElementById('folder-content-area').innerHTML = '<p>Error loading folder: ' + data.error + '</p>';
                    }
                });
        }

        function updateAndApprove() {
            const newContent = document.getElementById('replyTextarea').value;
            fetch('/api/update-and-approve/' + currentFileId, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ content: newContent })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    document.getElementById('fileModal').style.display = 'none';
                    location.reload();
                } else {
                    alert('Error: ' + data.error);
                }
            });
        }

        function updateAndReject() {
            const newContent = document.getElementById('replyTextarea').value;
            fetch('/api/update-and-reject/' + currentFileId, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ content: newContent })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    document.getElementById('fileModal').style.display = 'none';
                    location.reload();
                } else {
                    alert('Error: ' + data.error);
                }
            });
        }

        // Close modal when clicking X or outside
        document.querySelector('.close').onclick = function() {
            document.getElementById('fileModal').style.display = 'none';
        };

        window.onclick = function(event) {
            const modal = document.getElementById('fileModal');
            if (event.target === modal) {
                modal.style.display = 'none';
            }
        };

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

        // Social Media Posting Functions
        let currentPlatform = 'linkedin';

        function updateCharCount() {
            const content = document.getElementById('postContent').value;
            const count = content.length;
            const charCountEl = document.getElementById('charCount');

            if (currentPlatform === 'x' || currentPlatform === 'both') {
                charCountEl.textContent = count + ' / 280 characters';
                charCountEl.className = 'char-count';
                if (count > 250) charCountEl.className = 'char-count warning';
                if (count > 280) charCountEl.className = 'char-count error';
            } else {
                charCountEl.textContent = count + ' / 3000 characters';
                charCountEl.className = 'char-count';
                if (count > 2800) charCountEl.className = 'char-count warning';
                if (count > 3000) charCountEl.className = 'char-count error';
            }
        }

        function showPostModal(platform) {
            currentPlatform = platform;
            updateCharCount();

            const content = document.getElementById('postContent').value;
            const hashtags = document.getElementById('hashtags').value;

            if (!content.trim()) {
                alert('Please enter some content to post');
                return;
            }

            // Confirm before posting
            let platformName = platform === 'linkedin' ? 'LinkedIn' :
                              platform === 'x' ? 'X (Twitter)' : 'LinkedIn and X';

            if (confirm('Post to ' + platformName + '?')) {
                postToSocial(platform, content, hashtags);
            }
        }

        function postToSocial(platform, content, hashtags) {
            const resultEl = document.getElementById('postResult');
            resultEl.className = 'post-result';
            resultEl.style.display = 'block';
            resultEl.innerHTML = '<span>Posting...</span>';

            fetch('/api/social/post', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    platform: platform,
                    content: content,
                    hashtags: hashtags.split(',').map(h => h.trim()).filter(h => h)
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    resultEl.className = 'post-result success';
                    let message = 'Posted successfully!';
                    if (data.results) {
                        message = '';
                        for (const [plat, result] of Object.entries(data.results)) {
                            if (result.success) {
                                message += plat.toUpperCase() + ': Success';
                                if (result.url) {
                                    message += ' - <a href="' + result.url + '" target="_blank">View Post</a>';
                                }
                                message += '<br>';
                            } else {
                                message += plat.toUpperCase() + ': Failed - ' + (result.error || result.message) + '<br>';
                            }
                        }
                    } else if (data.url) {
                        message += ' <a href="' + data.url + '" target="_blank">View Post</a>';
                    }
                    resultEl.innerHTML = message;

                    // Clear the form
                    document.getElementById('postContent').value = '';
                    document.getElementById('hashtags').value = '';
                    updateCharCount();

                    // Refresh recent posts
                    loadRecentPosts();

                    // Update stats
                    fetch('/api/stats')
                        .then(response => response.json())
                        .then(stats => {
                            document.getElementById('social-posts').textContent = stats.social_posts;
                        });
                } else {
                    resultEl.className = 'post-result error';
                    resultEl.innerHTML = 'Error: ' + (data.error || 'Failed to post');
                }
            })
            .catch(error => {
                resultEl.className = 'post-result error';
                resultEl.innerHTML = 'Error: ' + error.message;
            });
        }

        function loadRecentPosts() {
            fetch('/api/social/recent')
                .then(response => response.json())
                .then(data => {
                    const container = document.getElementById('recentPostsList');
                    if (data.posts && data.posts.length > 0) {
                        container.innerHTML = data.posts.map(post => `
                            <div class="recent-post-item">
                                <div class="recent-post-icon ${post.platform}">
                                    ${post.platform === 'linkedin' ?
                                        '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>' :
                                        '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>'
                                    }
                                </div>
                                <div class="recent-post-info">
                                    <div class="recent-post-text">${post.content}</div>
                                    <div class="recent-post-meta">${post.timestamp} ${post.simulated ? '(Simulated)' : ''}</div>
                                </div>
                            </div>
                        `).join('');
                    } else {
                        container.innerHTML = '<p style="color: #64748b; font-size: 0.9rem;">No recent posts</p>';
                    }
                })
                .catch(error => {
                    document.getElementById('recentPostsList').innerHTML = '<p style="color: #64748b;">Could not load recent posts</p>';
                });
        }

        // Load recent posts on page load
        document.addEventListener('DOMContentLoaded', loadRecentPosts);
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


def get_folder_counts():
    """Get counts for all important folders."""
    folders = [
        'Needs_Action', 'Pending_Approval', 'Approved', 
        'Done', 'Inbox', 'Logs', 'Accounting', 'Briefings'
    ]
    
    counts = {}
    for folder in folders:
        folder_path = VAULT_PATH / folder
        if folder_path.exists():
            counts[folder] = len(list(folder_path.glob('*')))
        else:
            counts[folder] = 0
    
    return counts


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
    folder_counts = get_folder_counts()
    return render_template_string(
        DASHBOARD_HTML,
        stats=get_stats(),
        folder_counts=folder_counts,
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


@app.route('/api/file/<item_id>')
def api_view_file(item_id):
    """Get content of a specific file."""
    try:
        # Look in all relevant folders
        folders = ['Pending_Approval', 'Needs_Action', 'Done', 'Approved', 'Rejected', 'Inbox']
        
        for folder in folders:
            file_path = VAULT_PATH / folder / f'{item_id}.md'
            if file_path.exists():
                content = file_path.read_text(encoding='utf-8')
                return jsonify({'success': True, 'content': content})
        
        return jsonify({'success': False, 'error': 'File not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/folder/<folder_name>')
def api_folder_contents(folder_name):
    """Get contents of a specific folder."""
    try:
        folder_path = VAULT_PATH / folder_name
        
        if not folder_path.exists():
            return jsonify({'success': False, 'error': 'Folder not found'})
        
        files = []
        for file_path in folder_path.glob('*.md'):
            files.append({
                'id': file_path.stem,
                'name': file_path.name,
                'modified': datetime.fromtimestamp(file_path.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
            })
        
        # Sort by modification time (newest first)
        files.sort(key=lambda x: x['modified'], reverse=True)
        
        return jsonify({'success': True, 'files': files})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/update-and-approve/<item_id>', methods=['POST'])
def api_update_and_approve(item_id):
    """Update file content and move to approved."""
    try:
        data = request.get_json()
        new_content = data.get('content', '')
        
        # Update the file in pending approval
        pending_folder = VAULT_PATH / 'Pending_Approval'
        file_path = pending_folder / f'{item_id}.md'
        
        if file_path.exists():
            file_path.write_text(new_content, encoding='utf-8')
            
            # Move to approved
            approved_folder = VAULT_PATH / 'Approved'
            approved_folder.mkdir(exist_ok=True)
            dest = approved_folder / file_path.name
            file_path.rename(dest)
            
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': 'File not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/update-and-reject/<item_id>', methods=['POST'])
def api_update_and_reject(item_id):
    """Update file content and move to rejected."""
    try:
        data = request.get_json()
        new_content = data.get('content', '')
        
        # Update the file in pending approval
        pending_folder = VAULT_PATH / 'Pending_Approval'
        file_path = pending_folder / f'{item_id}.md'
        
        if file_path.exists():
            file_path.write_text(new_content, encoding='utf-8')
            
            # Move to rejected
            rejected_folder = VAULT_PATH / 'Rejected'
            rejected_folder.mkdir(exist_ok=True)
            dest = rejected_folder / file_path.name
            file_path.rename(dest)
            
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': 'File not found'})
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
            return jsonify({
                'success': False,
                'error': 'Social poster module not available'
            })

        poster = SocialPoster(vault_path=str(VAULT_PATH))

        if platform == 'linkedin':
            result = poster.post_to_linkedin(content, hashtags=hashtags)
            return jsonify({
                'success': result.success,
                'post_id': result.post_id,
                'url': result.url,
                'message': result.message,
                'error': result.error,
                'simulated': result.simulated
            })
        elif platform == 'x':
            result = poster.post_to_x(content)
            return jsonify({
                'success': result.success,
                'post_id': result.post_id,
                'url': result.url,
                'message': result.message,
                'error': result.error,
                'simulated': result.simulated
            })
        elif platform == 'both':
            results = poster.post_to_all(content, hashtags=hashtags)
            return jsonify({
                'success': all(r.success for r in results.values()),
                'results': {k: v.to_dict() for k, v in results.items()}
            })
        else:
            return jsonify({'success': False, 'error': f'Unknown platform: {platform}'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/recent')
def api_social_recent():
    """Get recent social media posts from logs."""
    try:
        posts = []
        logs_dir = VAULT_PATH / 'Logs'

        if logs_dir.exists():
            # Check for social post logs
            for log_file in sorted(logs_dir.glob('social_posts_*.json'), reverse=True)[:3]:
                try:
                    log_data = json.loads(log_file.read_text())
                    for entry in log_data[-5:]:  # Last 5 entries per file
                        posts.append({
                            'platform': entry.get('platform', 'unknown'),
                            'content': entry.get('content', '')[:100] + ('...' if len(entry.get('content', '')) > 100 else ''),
                            'timestamp': entry.get('timestamp', '')[:16],
                            'simulated': entry.get('simulated', False),
                            'url': entry.get('url')
                        })
                except:
                    pass

            # Also check twitter and linkedin specific logs
            for prefix in ['twitter_', 'linkedin_']:
                for log_file in sorted(logs_dir.glob(f'{prefix}*.json'), reverse=True)[:2]:
                    try:
                        log_data = json.loads(log_file.read_text())
                        for entry in log_data[-3:]:
                            if entry.get('action') in ['TWEET_POSTED', 'LINKEDIN_POST_SUCCESS', 'LINKEDIN_POST_DRY_RUN', 'TWITTER_POST']:
                                post_data = entry.get('data', {})
                                posts.append({
                                    'platform': 'linkedin' if 'linkedin' in prefix else 'x',
                                    'content': (post_data.get('text') or post_data.get('content', ''))[:100],
                                    'timestamp': entry.get('timestamp', '')[:16],
                                    'simulated': post_data.get('simulated', False) or post_data.get('dry_run', False),
                                    'url': post_data.get('url')
                                })
                    except:
                        pass

        # Sort by timestamp and return most recent
        posts.sort(key=lambda x: x['timestamp'], reverse=True)
        return jsonify({'success': True, 'posts': posts[:10]})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e), 'posts': []})


def broadcast_update():
    """Background task to broadcast updates."""
    while True:
        time.sleep(10)
        stats = get_stats()
        stats['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        socketio.emit('stats_update', stats)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Enhanced AI Employee Web Dashboard')
    parser.add_argument('--host', default='127.0.0.1', help='Host to bind to')
    parser.add_argument('--port', type=int, default=3000, help='Port to bind to (default: 3000)')
    parser.add_argument('--vault', default='./AI_Employee_Vault', help='Path to vault')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')

    args = parser.parse_args()
    VAULT_PATH = Path(args.vault)

    # Start background update thread
    update_thread = threading.Thread(target=broadcast_update, daemon=True)
    update_thread.start()

    print(f'Starting Enhanced AI Employee Dashboard at http://{args.host}:{args.port}/vault')
    print(f'Vault path: {VAULT_PATH}')
    socketio.run(app, host=args.host, port=args.port, debug=args.debug)
