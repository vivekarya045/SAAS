import subprocess
import json

def run_whatweb_scan(subdomain):
    """
    Runs WhatWeb with --log-json=- for the given subdomain.
    Parses valid JSON lines and returns them as a list.
    Returns graceful error if WhatWeb fails (doesn't raise).
    """
    try:
        # Use system whatweb binary (works in Linux Docker and Windows with WSL)
        cmd = ["whatweb", "--log-json=-", subdomain]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)

        if result.returncode != 0:
            # Return graceful error instead of raising
            stderr_msg = result.stderr.strip()[:100] if result.stderr else "Unknown error"
            return {"error": f"WhatWeb unavailable: {stderr_msg}", "status": "skipped"}

        if not result.stdout.strip():
            return {"error": "No output from WhatWeb", "status": "skipped"}

        parsed = []
        for line in result.stdout.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            try:
                parsed.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        if not parsed:
            return {"status": "no_data", "raw_output": result.stdout[:500]}

        return parsed[0] if len(parsed) == 1 else parsed

    except subprocess.TimeoutExpired:
        return {"error": "WhatWeb timeout (>30s)", "status": "timeout"}
    except FileNotFoundError:
        return {"error": "WhatWeb binary not found", "status": "not_installed"}
    except Exception as e:
        return {"error": f"WhatWeb exception: {str(e)[:100]}", "status": "error"}

