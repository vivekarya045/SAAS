import subprocess
import shutil
import re
import os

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

def is_valid_domain(domain):
    return bool(re.match(r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z]{2,})+$", domain))

def is_valid_ip(ip):
    return bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ip))

def run_single_nmap_scan(subdomain):
    """
    Run nmap on the given subdomain and return result dict.
    """
    if not shutil.which("nmap"):
        return {"error": "Nmap not found in PATH"}

    if not (is_valid_domain(subdomain) or is_valid_ip(subdomain)):
        return {"error": f"Invalid target: {subdomain}"}

    # Detect environment and build command accordingly
    if is_docker():
        # Running in Docker - use nmap directly
        command = ["nmap", "-Pn", subdomain]
    elif os.name == 'nt':
        # Running on Windows - use WSL
        command = ["wsl", "-d", "Ubuntu-22.04", "--", "nmap", "--unprivileged", "-Pn", subdomain]
    else:
        # Native Linux
        command = ["nmap", "-Pn", subdomain]
    
    try:
        print(f"🔍 Running nmap scan on {subdomain}")
        print(f"📡 Command: {' '.join(command)}")
        result = subprocess.run(command, capture_output=True, text=True, timeout=300)
        output = result.stdout

        open_ports = []
        for line in output.splitlines():
            if "/tcp" in line and "open" in line:
                port = line.split("/")[0]
                open_ports.append(int(port))

        return {
            "target": subdomain,
            "open_ports": open_ports
        }

    except Exception as e:
        return {"error": str(e)}
