import subprocess
import re
from .env_helper import wrap_command, get_shell_flag

def is_valid_domain(domain):
    return bool(re.match(r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z]{2,})+$", domain))

def is_valid_ip(ip):
    return bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ip))

def extract_target_from_nmap(command):
    parts = command.strip().split()
    for part in reversed(parts):
        if is_valid_ip(part) or is_valid_domain(part):
            return part
    return None

def run_nmap_custom(command_str, scan_id=None):
    """
    Run nmap with environment detection
    """
    target = extract_target_from_nmap(command_str)
    if not target:
        return {"error": "Target domain or IP not found in command"}

    # Parse command and wrap with env prefix
    cmd_parts = command_str.strip().split()
    full_cmd = wrap_command(cmd_parts)
    use_shell = get_shell_flag()

    try:
        print(f"🔍 Running Nmap scan...")
        print(f"📡 Running: {' '.join(full_cmd)}")
        
        # Add timeout to prevent long-running scans
        timeout_seconds = 300  # 5 minutes max for normal scans
        if '--script=vuln' in command_str or '--script vuln' in command_str:
            timeout_seconds = 60  # ONLY 1 minute for vuln scripts (they're very slow)
            print(f"⚠️ Vuln scan detected - aggressive timeout: {timeout_seconds}s")
        elif '-sV' in command_str and '--script' in command_str:
            timeout_seconds = 120  # 2 minutes for service detection + scripts
            print(f"⏱️ Service + script scan - timeout: {timeout_seconds}s")
        
        process = subprocess.Popen(
            full_cmd,
            shell=use_shell,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        output_lines = []
        open_ports = []
        
        import time
        import threading
        start_time = time.time()
        
        # Timeout killer thread
        def timeout_killer():
            time.sleep(timeout_seconds)
            if process.poll() is None:
                print(f"⏱️ FORCE TIMEOUT ({timeout_seconds}s) - killing scan...")
                try:
                    process.terminate()
                    time.sleep(2)
                    if process.poll() is None:
                        process.kill()
                except:
                    pass
        
        killer_thread = threading.Thread(target=timeout_killer, daemon=True)
        killer_thread.start()

        for line in iter(process.stdout.readline, ""):
            if line == "" and process.poll() is not None:
                break
            
            # Check timeout (defensive check, thread handles force kill)
            if time.time() - start_time > timeout_seconds:
                print(f"⏱️ Timeout reached ({timeout_seconds}s) - scan should be terminating...")
                output_lines.append(f"\n[TIMEOUT] Scan terminated after {timeout_seconds} seconds\n")
                break
            
            if line:
                print(line.rstrip())
                output_lines.append(line)
                if "/tcp" in line and "open" in line:
                    port_str = line.split("/")[0].strip()
                    if port_str.isdigit():
                        open_ports.append(int(port_str))

        # Wait briefly for process to finish, but don't hang
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            print(f"⚠️ Process didn't exit cleanly - force killing...")
            process.kill()
            process.wait()
        full_output = "".join(output_lines)

        return {
            "target": target,
            "open_ports": sorted(set(open_ports)),
            "raw_output": full_output
        }

    except Exception as e:
        return {"error": str(e)}
