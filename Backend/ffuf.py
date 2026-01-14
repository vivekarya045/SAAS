import subprocess
import re
import os
import shutil

def is_docker():
    """Check if running inside a Docker container."""
    if os.path.exists('/.dockerenv'):
        return True
    try:
        with open('/proc/1/cgroup', 'r') as f:
            return 'docker' in f.read()
    except:
        pass
    return False

def get_ffuf_path():
    """Get the correct FFUF path based on environment."""
    # First, check if ffuf is in system PATH
    ffuf_cmd = shutil.which('ffuf')
    if ffuf_cmd:
        return ffuf_cmd
    
    # If not in PATH, check tools directory
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TOOLS_DIR = os.path.join(BASE_DIR, "tools")
    
    if is_docker() or os.name != 'nt':
        # Linux/Docker - look for regular ffuf binary
        ffuf_linux = os.path.join(TOOLS_DIR, "ffuf")
        if os.path.exists(ffuf_linux):
            return ffuf_linux
    else:
        # Windows - look for ffuf.exe
        ffuf_windows = os.path.join(TOOLS_DIR, "ffuf.exe")
        if os.path.exists(ffuf_windows):
            return ffuf_windows
    
    # Last resort - try system command
    return "ffuf"

def get_good_wordlists():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TOOLS_DIR = os.path.join(BASE_DIR, "tools")
    
    good_lists = [
        ("wordlists/common.txt", "common.txt"),
        
    ]

    return [
        (os.path.join(TOOLS_DIR, path), name)
        for path, name in good_lists
        if os.path.exists(os.path.join(TOOLS_DIR, path))
    ]

def run_ffuf_scan(subdomain, wordlist_path):
    # Get correct FFUF path for environment
    ffuf_path = get_ffuf_path()
    
    # Add scheme if missing
    if not subdomain.startswith("http://") and not subdomain.startswith("https://"):
        subdomain = "http://" + subdomain

    target_url = subdomain.rstrip("/") + "/FUZZ"
    cmd = [
        ffuf_path,
        "-w", wordlist_path,
        "-u", target_url,
        "-mc", "200,300-399,403",
        "-t", "200",
        "-ac",
        "-of", "simple"
    ]

    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        raw_output = result.stdout

        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        cleaned_output = ansi_escape.sub('', raw_output)

        lines = [
            line for line in cleaned_output.splitlines()
            if line.strip() and not line.strip().startswith(":: Progress")
        ]

        return {
            "success": True,
            "url": subdomain,
            "results": lines
        }

    except subprocess.CalledProcessError as e:
        return {
            "success": False,
            "error": "FFUF scan failed.",
            "stderr": e.stderr,
            "stdout": e.stdout
        }
    except FileNotFoundError:
        return {
            "success": False,
            "error": "FFUF executable not found."
        }
