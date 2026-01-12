import subprocess
from .env_helper import wrap_command, get_shell_flag

def run_dig_custom(command, scan_id=None):
    print(f"📡 Running DIG: {command}")

    try:
        # Parse command string to list
        cmd_parts = command.strip().split()
        full_cmd = wrap_command(cmd_parts)
        use_shell = get_shell_flag()

        # Execute the dig command
        result = subprocess.run(full_cmd, shell=use_shell, capture_output=True, text=True)

        # Clean output
        output = result.stdout.strip()
        error_output = result.stderr.strip()
        full_output = output + ("\n" + error_output if error_output else "")

        # Print output to terminal
        print("📝 dig Output:\n", full_output or "No output received.")

        # Optionally store in DB
        

        return full_output

    except Exception as e:
        print("❌ Error running dig:", e)
        
        return str(e)
