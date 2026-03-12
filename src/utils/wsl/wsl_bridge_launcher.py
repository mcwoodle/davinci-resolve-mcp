#!/usr/bin/env python3
"""
WSL Launcher for DaVinci Resolve MCP Server.

This script runs on the WSL side and:
1. Detects the Windows Python interpreter (python.exe).
2. Converts WSL paths to Windows UNC paths.
3. Sets up necessary environment variables.
4. Spawns the main server (src/server.py) using Windows Python.
5. Proxies stdin/stdout transparently.
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# Configure logging to stderr to avoid interfering with MCP stdio
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [WSL-Launcher] %(levelname)s: %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger("wsl-launcher")

def to_windows_path(wsl_path):
    """Convert a WSL path to a Windows path using wslpath."""
    try:
        result = subprocess.run(
            ["wslpath", "-w", str(wsl_path)],
            capture_output=True, text=True, check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to convert path {wsl_path}: {e}")
        return None

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 wsl_launcher.py <server_script_path> [args...]")
        sys.exit(1)

    server_script_wsl = Path(sys.argv[1]).resolve()
    server_args = sys.argv[2:]

    if not server_script_wsl.exists():
        logger.error(f"Server script not found: {server_script_wsl}")
        sys.exit(1)

    # 1. Convert paths to Windows format
    server_script_win = to_windows_path(server_script_wsl)
    project_root_win = to_windows_path(server_script_wsl.parent.parent)

    if not server_script_win or not project_root_win:
        logger.error("Could not determine Windows paths. Are you running in WSL?")
        sys.exit(1)

    # 2. Find Windows Python
    # We prioritize python.exe which should be in the Windows PATH
    python_exe = "python.exe"
    
    # 3. Prepare Environment Variables
    # We pass through RESOLVE_SCRIPT_API if set in WSL (likely to /mnt/c/...)
    env = os.environ.copy()
    
    # We need to make sure PYTHONPATH on the Windows side includes the SRC directory
    # so we can import modules. We use the Windows path we calculated.
    src_dir_win = to_windows_path(server_script_wsl.parent)
    if src_dir_win:
        env["PYTHONPATH"] = f"{src_dir_win};{env.get('PYTHONPATH', '')}"

    # 4. Launch the process
    # We use subprocess.run with bufsize=0 to ensure real-time stdio proxying
    cmd = [python_exe, server_script_win] + server_args
    
    logger.info(f"Launching Windows Python: {' '.join(cmd)}")
    
    try:
        # Transparently proxy everything. Use execpe if possible, but subprocess is safer for proxying.
        # However, for a simple launcher, just replacing the process is best if we were on the same OS.
        # Since we are crossing OS boundaries, we use Popen and wait.
        process = subprocess.Popen(
            cmd,
            stdout=sys.stdout,
            stdin=sys.stdin,
            stderr=sys.stderr,
            env=env
        )
        
        # Wait for the process to exit and return its exit code
        sys.exit(process.wait())
        
    except FileNotFoundError:
        logger.error("python.exe not found in Windows PATH. Please ensure Python is installed on Windows.")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Interrupted by user, shutting down...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
