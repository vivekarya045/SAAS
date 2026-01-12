"""
Environment detection helper for automated tools.
Determines if running in Docker or native environment.
"""
import os
import platform


def is_docker():
    """Check if running inside a Docker container."""
    # Method 1: Check for .dockerenv file
    if os.path.exists('/.dockerenv'):
        return True
    
    # Method 2: Check cgroup for docker
    try:
        with open('/proc/1/cgroup', 'r') as f:
            return 'docker' in f.read()
    except:
        pass
    
    # Method 3: Check hostname pattern (containers often have random hex names)
    try:
        hostname = platform.node()
        # Docker container hostnames are often 12 hex chars
        if len(hostname) == 12 and all(c in '0123456789abcdef' for c in hostname.lower()):
            return True
    except:
        pass
    
    return False


def get_command_prefix():
    """
    Get the command prefix based on environment.
    Returns empty list for Docker/Linux, WSL prefix for Windows.
    """
    if is_docker():
        # Running in Docker - execute commands directly
        return []
    
    if os.name == 'nt':
        # Running on Windows - use WSL
        return ['wsl', '-d', 'Ubuntu-22.04']
    
    # Native Linux
    return []


def wrap_command(command_list):
    """
    Wrap command with appropriate prefix based on environment.
    Args:
        command_list: List of command parts, e.g., ['nmap', '-sV', 'target.com']
    Returns:
        Full command list ready to execute
    """
    prefix = get_command_prefix()
    return prefix + command_list


def get_shell_flag():
    """
    Determine if shell=True should be used.
    Only use shell=True on Windows when using WSL, otherwise False.
    """
    return not is_docker() and os.name == 'nt'


# Debug logging
if __name__ == '__main__':
    print(f"🐳 Running in Docker: {is_docker()}")
    print(f"🖥️  OS: {os.name} ({platform.system()})")
    print(f"🔧 Command prefix: {get_command_prefix()}")
    print(f"🐚 Use shell: {get_shell_flag()}")
