#!/usr/bin/env python3
"""
Quick tool initialization script
Run this before starting the server to ensure all tools are ready
"""
import sys
import os

# Add Backend to path
sys.path.insert(0, os.path.dirname(__file__))

from utils.tool_manager import get_tool_manager

def main():
    print("🔧 Initializing Vulnerability Scanner Tools...")
    print("=" * 60)
    
    manager = get_tool_manager()
    
    print(f"\n📂 Tools Directory: {manager.tools_dir}")
    print(f"💻 OS: {manager.os_name} | Architecture: {manager.arch}\n")
    
    print("📥 Checking and downloading tools...")
    print("-" * 60)
    
    results = manager.ensure_all_tools()
    
    print("\n" + "=" * 60)
    print("📊 Results:")
    print("=" * 60)
    
    success = 0
    failed = []
    
    for tool, status in results.items():
        if status:
            print(f"  ✅ {tool:12s} : Ready")
            success += 1
        else:
            print(f"  ❌ {tool:12s} : Failed")
            failed.append(tool)
    
    print("=" * 60)
    print(f"\n🎯 Summary: {success}/{len(results)} tools ready")
    
    if failed:
        print(f"⚠️  Failed tools: {', '.join(failed)}")
        print("\nTroubleshooting:")
        print("  1. Check internet connection")
        print("  2. Verify GitHub access")
        print("  3. Check firewall settings")
        print("  4. See TOOLS_README.md for more help")
        return 1
    else:
        print("\n✅ All tools ready! You can now:")
        print("  • Start the server: python main.py")
        print("  • Run scans via /scan/comprehensive endpoint")
        print("  • Use automated Celery tasks")
        return 0

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n❌ Cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
