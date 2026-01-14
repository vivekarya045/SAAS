import subprocess
import threading
import time
import re
from .env_helper import wrap_command, get_shell_flag

ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def run_sqlmap_scan(command, timeout=120):
    """
    Run sqlmap with the provided command arguments.
    Example command: "sqlmap -u 'https://example.com' --batch --risk=1"
    """
    print("💉 Running SQLMap...")
    
    # Parse the command to extract arguments
    cmd_parts = command.strip().split()
    
    # Build command dynamically with environment detection
    full_cmd = wrap_command(cmd_parts)
    use_shell = get_shell_flag()

    print(f"📡 Command: {' '.join(full_cmd)}")
    
    process = subprocess.Popen(
        full_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=use_shell
    )

    def kill_after_timeout(proc, t):
        time.sleep(t)
        if proc.poll() is None:
            print(f"⏱️ Timeout ({t}s): Killing SQLMap process...")
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except:
                proc.kill()

    timeout_thread = threading.Thread(target=kill_after_timeout, args=(process, timeout))
    timeout_thread.start()

    try:
        stdout, stderr = process.communicate()
        timeout_thread.join()
    except Exception as e:
        print(f"❌ SQLMap execution error: {e}")
        try:
            process.terminate()
        except:
            pass
        return f"SQLMap error: {str(e)}"

    full_output = stdout + ("\n" + stderr if stderr else "")
    clean_output = ansi_escape.sub('', full_output)

    # Extract key findings from output
    if "no injection point" in clean_output.lower() or "not injectable" in clean_output.lower():
        summary = "✅ No SQL injection vulnerabilities found."
    elif "vulnerable" in clean_output.lower() or "injectable" in clean_output.lower():
        summary = "⚠️ Potential SQL injection vulnerability detected!"
    else:
        summary = "📋 SQLMap scan completed."

    print(f"📤 {summary}")
    print(f"📝 Output preview: {clean_output[:500]}...")
    
    return clean_output
