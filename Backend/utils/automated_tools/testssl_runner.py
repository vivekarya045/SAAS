
import subprocess
import threading
import time
import re
import shutil
from .env_helper import is_docker, wrap_command, get_shell_flag

ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def run_testssl_scan(target_url, timeout=60):
    print("🔐 Running testssl.sh...")
    
    # Check if testssl.sh is available
    testssl_cmd = shutil.which('testssl.sh') or shutil.which('testssl')
    if not testssl_cmd:
        print("⚠️ testssl.sh not found in PATH")
        return "testssl.sh not installed"
    
    # Build command dynamically
    cmd = wrap_command(['bash', '-c', f'yes yes | {testssl_cmd} --fast {target_url}'])
    use_shell = get_shell_flag()

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=use_shell
    )

    def timeout_killer(proc, t):
        time.sleep(t)
        if proc.poll() is None:
            print("⏱️ Timeout: Killing testssl.sh process...")
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except:
                proc.kill()

    killer_thread = threading.Thread(target=timeout_killer, args=(process, timeout))
    killer_thread.start()

    try:
        stdout, stderr = process.communicate()
        killer_thread.join()
    except Exception as e:
        print("❌ Error during execution:", e)
        try:
            process.terminate()
        except:
            pass
        return

    output = stdout + ("\n" + stderr if stderr else "")
    clean_output = ansi_escape.sub('', output)
    print("📤 Output:\n", clean_output)


