import subprocess
from .env_helper import wrap_command, get_shell_flag, is_docker

def run_curl_scan(full_curl_command):
    try:
        print(f"Running Curl:\n📡 Executing:\n{full_curl_command}\n")
        
        # Parse command string to list
        # Handle bash -c "command" wrapping for complex commands
        if is_docker():
            # In Docker, run directly with bash -c
            cmd = ['bash', '-c', full_curl_command]
        else:
            # On Windows/WSL, wrap appropriately
            cmd = wrap_command(['bash', '-c', full_curl_command])
        
        use_shell = get_shell_flag()

        result = subprocess.run(
            cmd,
            shell=use_shell,
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.stdout:
            print("✅ Output:\n", result.stdout)
        if result.stderr:
            print("⚠️ Error:\n", result.stderr)

        return result.stdout + ("\n" + result.stderr if result.stderr else "")

    except subprocess.TimeoutExpired:
        print("⏱️ Timeout: Command took too long.")
    except Exception as e:
        print("❌ Error:", e)

