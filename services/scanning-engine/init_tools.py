#!/usr/bin/env python3
"""Tool initialization script - downloads ProjectDiscovery binaries at build time."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from utils.tool_manager import get_tool_manager


def main():
    print("🔧 Initializing Scanning Engine Tools...")
    manager = get_tool_manager('/app/tools')
    print(f"📂 Tools Directory: {manager.tools_dir}")
    print(f"💻 OS: {manager.os_name} | Architecture: {manager.arch}")

    results = manager.ensure_all_tools()

    success = 0
    failed = []
    for tool, status in results.items():
        if status:
            print(f"  ✅ {tool:12s} : Ready")
            success += 1
        else:
            print(f"  ❌ {tool:12s} : Failed")
            failed.append(tool)

    print(f"\n🎯 Summary: {success}/{len(results)} tools ready")
    if failed:
        print(f"⚠️  Failed tools: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n❌ Cancelled")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
