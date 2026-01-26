import subprocess
import time
import threading
import re
from .env_helper import wrap_command, get_shell_flag

ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def run_nikto_scan(target_url):
    print("🧪 Running Nikto...")
    
    # Fix HTTPS URLs to HTTP (nikto has SSL issues)
    if target_url.startswith('https://'):
        target_url = target_url.replace('https://', 'http://')
        print("⚠️ Note: Converted HTTPS to HTTP for nikto (SSL support unavailable)")

    # Dynamic command based on environment
    nikto_cmd = wrap_command(["nikto", "-h", target_url])
    use_shell = get_shell_flag()

    process = subprocess.Popen(
        nikto_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=use_shell
    )

    def kill_process_after_timeout(proc, timeout):
        time.sleep(timeout)
        if proc.poll() is None:
            print("⏱️ Timeout: Killing process...")
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except:
                proc.kill()

    timeout_thread = threading.Thread(target=kill_process_after_timeout, args=(process, 60))
    timeout_thread.start()

    stdout, stderr = process.communicate()

    full_output = stdout + ("\n" + stderr if stderr else "")
    clean_output = ansi_escape.sub('', full_output)

    print("📤 Output:", clean_output)
    return clean_output
