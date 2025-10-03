
import subprocess
import threading
import time
import re

ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def run_testssl_scan(target_url, timeout=60):
    print("🔐 Running testssl.sh on:", target_url)

    testssl_path = "/home/rahul/tools/testssl.sh/testssl.sh"
    cmd = f"yes yes | {testssl_path} --fast {target_url}"
    full_cmd = f"wsl -d Ubuntu-22.04 bash -c \"{cmd}\""

    process = subprocess.Popen(
        full_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=True
    )

    def timeout_killer(proc, t):
        time.sleep(t)
        if proc.poll() is None:
            print("⏱️ Timeout: Killing testssl.sh process in WSL...")
            subprocess.run("wsl pkill -f testssl", shell=True)

    killer_thread = threading.Thread(target=timeout_killer, args=(process, timeout))
    killer_thread.start()

    try:
        stdout, stderr = process.communicate()
        killer_thread.join()
    except Exception as e:
        print("❌ Error during execution:", e)
        subprocess.run("wsl pkill -f testssl", shell=True)
        return

    output = stdout + ("\n" + stderr if stderr else "")
    clean_output = ansi_escape.sub('', output)
    print("📤 Output:\n", clean_output)


