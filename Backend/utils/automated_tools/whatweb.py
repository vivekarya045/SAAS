import subprocess
import shutil
from .env_helper import wrap_command, get_shell_flag

def run_whatweb_scan(target_url):
    """
    Run WhatWeb to identify web technologies.
    """
    print(f"🔍 Running WhatWeb on: {target_url}")
    
    # Check if whatweb is available
    whatweb_cmd = shutil.which('whatweb')
    if not whatweb_cmd:
        print("⚠️ WhatWeb not found in PATH")
        return "WhatWeb not installed. Install with: apt-get install whatweb"
    
    # Build command dynamically
    cmd = wrap_command(['whatweb', '--color=never', '-a', '3', target_url])
    use_shell = get_shell_flag()

    try:
        result = subprocess.run(
            cmd,
            shell=use_shell,
            capture_output=True,
            text=True,
            timeout=60
        )

        output = result.stdout.strip()
        error = result.stderr.strip()
        
        if output:
            print("✅ WhatWeb Output:")
            print(output)
        if error:
            print("⚠️ Errors:")
            print(error)
        
        return output + ("\n" + error if error else "")

    except subprocess.TimeoutExpired:
        print("⏱️ Timeout: WhatWeb took too long.")
        return "Timeout"
    except Exception as e:
        print(f"❌ Error running WhatWeb: {e}")
        return str(e)
