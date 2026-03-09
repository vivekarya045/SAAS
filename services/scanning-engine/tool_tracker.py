#!/usr/bin/env python3
"""
Tool Tracker — Standalone tool version & status tracker.
Runs on every container start (via entrypoint.sh).
Writes /app/tool_status.json with all tool versions, nuclei template info, etc.
Completely SEPARATE from scanning code — does NOT import hexstrike_server.
"""
import json
import os
import subprocess
import glob
from datetime import datetime, timezone


import re


STATUS_FILE = "/app/tracking/tool_status.json"

# ANSI escape code stripper
_ANSI_RE = re.compile(r'\x1b\[[0-9;]*m')
# Version number pattern (e.g. v2.6.3, 1.3.7, 7.95)
_VERSION_RE = re.compile(r'v?(\d+\.\d+(?:\.\d+)?(?:#\w+)?)')

# ── All tools to track ──────────────────────────────────────────────
# Format: (name, path_or_command, version_flag, type)
TOOLS = [
    # ProjectDiscovery Go binaries (in /app/tools/)
    ("subfinder",   "/app/tools/subfinder",   "-version",  "projectdiscovery"),
    ("httpx",       "/app/tools/httpx",        "-version",  "projectdiscovery"),
    ("nuclei",      "/app/tools/nuclei",       "-version",  "projectdiscovery"),
    ("dnsx",        "/app/tools/dnsx",         "-version",  "projectdiscovery"),
    ("ffuf",        "/app/tools/ffuf",         "-V",        "projectdiscovery"),
    ("naabu",       "/usr/local/bin/naabu",    "-version",  "projectdiscovery"),
    ("tlsx",        "/app/tools/tlsx",         "-version",  "projectdiscovery"),
    # System-installed binaries
    ("nmap",        "nmap",                    "--version", "system"),
    ("masscan",     "masscan",                 "--version", "system"),
    ("nikto",       "nikto",                   "-Version",  "system"),
    ("testssl.sh",  "testssl.sh",              "-b",        "system"),
    ("gobuster",    "gobuster",                "version",   "system"),
    ("whatweb",     "whatweb",                  "--version", "system"),
    ("whois",       "whois",                   "--version", "system"),
    ("curl",        "curl",                    "--version", "system"),
    ("dig",         "dig",                     "-v",        "system"),
    ("gau",         "gau",                     "--version", "system"),
    ("waybackurls", "waybackurls",             "--help",    "system"),
    # pip-installed tools
    ("dirsearch",   "dirsearch",               "--help",    "pip"),
    ("wafw00f",     "wafw00f",                 "-V",        "pip"),
    ("sqlmap",      "sqlmap",                  "--version", "pip"),
    ("wpscan",      "wpscan",                  "--version", "pip"),
]


def _get_version(path: str, flag: str) -> str:
    """Run tool with version flag and extract clean version string."""
    try:
        result = subprocess.run(
            [path, flag],
            capture_output=True, text=True, timeout=10
        )
        output = (result.stdout or "").strip() or (result.stderr or "").strip()
        if not output:
            # Tool exists (didn't raise FileNotFoundError) but no output
            return "installed"

        # Strip ANSI escape codes
        clean = _ANSI_RE.sub('', output)

        # Try to find a version number in the full output
        match = _VERSION_RE.search(clean)
        if match:
            return match.group(0)

        # If output looks like an error, tool exists but version can't be parsed
        lower = clean.lower()
        if 'fatal error' in lower or 'required module' in lower or 'not found' in lower:
            return "installed"

        # Fallback: return first non-empty, non-art line
        for line in clean.split('\n'):
            line = line.strip()
            if line and len(line) < 120 and not all(c in '_/\\| -~' for c in line):
                return line
        return "installed"
    except FileNotFoundError:
        return "NOT_INSTALLED"
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    except Exception as e:
        return f"ERROR: {str(e)[:80]}"


def _get_nuclei_template_info() -> dict:
    """Get nuclei template version, count, and category breakdown."""
    templates_dir = "/root/nuclei-templates"
    info = {
        "templates_dir": templates_dir,
        "exists": os.path.isdir(templates_dir),
        "version": "unknown",
        "total_templates": 0,
        "categories": {}
    }

    if not info["exists"]:
        return info

    # Count all .yaml template files
    yaml_files = glob.glob(os.path.join(templates_dir, "**", "*.yaml"), recursive=True)
    info["total_templates"] = len(yaml_files)

    # Category breakdown (top-level dirs that contain templates)
    for entry in sorted(os.listdir(templates_dir)):
        entry_path = os.path.join(templates_dir, entry)
        if os.path.isdir(entry_path):
            cat_count = len(glob.glob(os.path.join(entry_path, "**", "*.yaml"), recursive=True))
            if cat_count > 0:
                info["categories"][entry] = cat_count

    # Get version from nuclei's own config (most reliable source)
    config_file = "/root/.config/nuclei/.templates-config.json"
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                info["version"] = (
                    config.get("nuclei-templates-version")
                    or config.get("nuclei-templates-latest-version")
                    or "unknown"
                )
                info["nuclei_latest_version"] = config.get("nuclei-latest-version", "unknown")
        except Exception:
            pass

    return info


def run_tracker():
    """Main tracker — checks all tools and writes status JSON."""
    print("📊 Running tool tracker...")

    timestamp = datetime.now(timezone.utc).isoformat()
    tools_status = []
    installed_count = 0
    missing_count = 0

    for name, path, flag, tool_type in TOOLS:
        version = _get_version(path, flag)
        is_installed = version not in ("NOT_INSTALLED", "")
        if is_installed:
            installed_count += 1
        else:
            missing_count += 1

        tools_status.append({
            "name": name,
            "path": path,
            "type": tool_type,
            "installed": is_installed,
            "version_raw": version if is_installed else None,
        })

    # Nuclei templates
    nuclei_info = _get_nuclei_template_info()

    # Build final status
    status = {
        "tracked_at": timestamp,
        "summary": {
            "total_tools": len(TOOLS),
            "installed": installed_count,
            "missing": missing_count,
            "nuclei_templates": nuclei_info["total_templates"],
            "nuclei_template_version": nuclei_info.get("version", "unknown"),
        },
        "nuclei_templates": nuclei_info,
        "tools": tools_status,
    }

    # Load previous status to keep history
    history = []
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, 'r', encoding='utf-8') as f:
                prev = json.load(f)
                history = prev.get("update_history", [])
        except Exception:
            pass

    # Add current run to history (keep last 20 entries)
    history.append({
        "timestamp": timestamp,
        "installed": installed_count,
        "nuclei_templates": nuclei_info["total_templates"],
        "nuclei_template_version": nuclei_info.get("version", "unknown"),
    })
    history = history[-20:]

    status["update_history"] = history

    # Write to file
    os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
    with open(STATUS_FILE, 'w', encoding='utf-8') as f:
        json.dump(status, f, indent=2)

    # Print summary to container logs
    print(f"  🔧 Tools: {installed_count}/{len(TOOLS)} installed")
    if missing_count:
        missing_names = [t["name"] for t in tools_status if not t["installed"]]
        print(f"  ⚠️  Missing: {', '.join(missing_names)}")
    print(f"  📦 Nuclei templates: {nuclei_info['total_templates']} (version: {nuclei_info.get('version', 'unknown')})")
    if nuclei_info.get("categories"):
        top_cats = sorted(nuclei_info["categories"].items(), key=lambda x: -x[1])[:5]
        for cat, count in top_cats:
            print(f"     └─ {cat}: {count}")
    print(f"  📄 Status written to {STATUS_FILE}")
    print("✅ Tool tracker complete")


if __name__ == "__main__":
    run_tracker()
