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
        process = subprocess.Popen(
            full_cmd,
            shell=use_shell,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        output_lines = []
        open_ports = []

        for line in iter(process.stdout.readline, ""):
            if line == "" and process.poll() is not None:
                break
            if line:
                print(line.rstrip())
                output_lines.append(line)
                if "/tcp" in line and "open" in line:
                    port_str = line.split("/")[0].strip()
                    if port_str.isdigit():
                        open_ports.append(int(port_str))

        process.wait()
        full_output = "".join(output_lines)

        if scan_id and "append_tool_result" in globals() and callable(globals()["append_tool_result"]):
            try:
                append_tool_result(scan_id=scan_id, tool_name="nmap", command=wsl_command, output=full_output)
            except Exception as e:
                print(f"Warning: append_tool_result failed: {e}")

        return {
            "target": target,
            "open_ports": sorted(set(open_ports)),
            "raw_output": full_output
        }

    except Exception as e:
        return {"error": str(e)}
