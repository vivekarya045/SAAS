import subprocess

def run_dig_custom(command, scan_id=None):
     # if you want DB integration

    print(f"📡 Running DIG: {command}")

    try:
        # Prefix the command with WSL
        full_cmd = f"wsl -d Ubuntu-22.04 {command}"

        # Execute the dig command
        result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)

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
