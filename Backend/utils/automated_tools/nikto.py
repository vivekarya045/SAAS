import subprocess
import time
import threading
import re

ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def run_nikto_scan(target_url):
    print("🚀 Running Nikto...")

    # Use absolute path for Nikto inside WSL
    nikto_path = "/usr/bin/nikto"
    nikto_cmd = f"{nikto_path} -h {target_url}"
    full_cmd = ["wsl", "-d", "Ubuntu-22.04", nikto_path, "-h", target_url]

    process = subprocess.Popen(
        full_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=True
    )

    def kill_process_after_timeout(proc, timeout):
        time.sleep(timeout)
        if proc.poll() is None:
            print("⏱️ Timeout: Killing process...")
            subprocess.run("wsl -d Ubuntu-22.04 pkill -f nikto", shell=True)

    timeout_thread = threading.Thread(target=kill_process_after_timeout, args=(process, 60))
    timeout_thread.start()

    stdout, stderr = process.communicate()

    full_output = stdout + ("\n" + stderr if stderr else "")
    clean_output = ansi_escape.sub('', full_output)

    print("📤 Output:", clean_output)
    return clean_output
