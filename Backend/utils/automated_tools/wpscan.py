# wpscan_runner.py
import subprocess
from .env_helper import wrap_command, get_shell_flag, is_docker
import os


def run_wpscan_custom(command, scan_id=None):
    api_token = "TCzNXzZ6vs7WroS2LhwKqPLckjILVAwXRZXK962qgEw"

    if "--api-token" not in command:
        command += f" --api-token {api_token}"

    if "--random-user-agent" not in command:
        command += " --random-user-agent"

    print("🔒 Running WPScan...")

    try:
        # Parse command and wrap with env prefix
        cmd_parts = command.strip().split()
        
        # Detect environment and build command
        if is_docker():
            # In Docker, run directly
            full_cmd = cmd_parts
            use_shell = False
        elif os.name == 'nt':
            # On Windows, use WSL
            full_cmd = ['wsl', '-d', 'Ubuntu-22.04'] + cmd_parts
            use_shell = True
        else:
            # Native Linux
            full_cmd = cmd_parts
            use_shell = False
        
        print(f"📡 Command: {' '.join(full_cmd) if not use_shell else command}")
        
        result = subprocess.run(
            full_cmd if not use_shell else f"wsl -d Ubuntu-22.04 {command}",
            shell=use_shell,
            capture_output=True,
            text=True,
            timeout=200
        )
        output = result.stdout.strip()
        error_output = result.stderr.strip()
        full_output = output + ("\n" + error_output if error_output else "")

        print("📝 Output:\n", full_output)

        if scan_id:
            append_tool_result(
                scan_id=scan_id,
                tool_name="wpscan",
                command=command,
                output=full_output,
            )

        return full_output

    except Exception as e:
        print("❌ Error running WPScan:", e)
        if scan_id:
            append_tool_result(
                scan_id=scan_id,
                tool_name="wpscan",
                command=command,
                output=str(e)
            )
        return str(e)
