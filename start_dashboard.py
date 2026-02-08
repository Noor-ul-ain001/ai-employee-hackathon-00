#!/usr/bin/env python3
"""
Script to run the enhanced AI Employee Web Dashboard
"""

import subprocess
import sys
import os

def run_dashboard():
    """Run the enhanced dashboard on port 3000"""
    try:
        # Install required packages if not already installed
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'flask', 'flask-socketio'])
        
        # Run the enhanced dashboard
        cmd = [
            sys.executable, 
            'web_dashboard_enhanced.py',
            '--port', '3000',
            '--vault', './AI_Employee_Vault'
        ]
        
        print("Starting Enhanced AI Employee Dashboard...")
        print("Access it at: http://localhost:3000/")
        print("Press Ctrl+C to stop")
        
        subprocess.run(cmd)
        
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    except Exception as e:
        print(f"Error running dashboard: {e}")

if __name__ == "__main__":
    run_dashboard()