import subprocess
import re
import os
import shutil

def is_docker():
    """Check if running inside a Docker container."""
    if os.path.exists('/.dockerenv'):
        return True
    try:
        with open('/proc/1/cgroup', 'r') as f:
            return 'docker' in f.read()
    except:
        pass
    return False

def get_ffuf_path():
    """Get the correct FFUF path based on environment."""
    # First, check if ffuf is in system PATH
    ffuf_cmd = shutil.which('ffuf')
    if ffuf_cmd:
        return ffuf_cmd
    
    # If not in PATH, check tools directory
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TOOLS_DIR = os.path.join(BASE_DIR, "tools")
    
    if is_docker() or os.name != 'nt':
        # Linux/Docker - look for regular ffuf binary
        ffuf_linux = os.path.join(TOOLS_DIR, "ffuf")
        if os.path.exists(ffuf_linux):
            return ffuf_linux
    else:
        # Windows - look for ffuf.exe
        ffuf_windows = os.path.join(TOOLS_DIR, "ffuf.exe")
        if os.path.exists(ffuf_windows):
            return ffuf_windows
    
    # Last resort - try system command
    return "ffuf"

def get_good_wordlists():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TOOLS_DIR = os.path.join(BASE_DIR, "tools")
    
    good_lists = [
        ("wordlists/common.txt", "common.txt"),
        
    ]

    return [
        (os.path.join(TOOLS_DIR, path), name)
        for path, name in good_lists
        if os.path.exists(os.path.join(TOOLS_DIR, path))
    ]

def run_ffuf_scan(subdomain, wordlist_path):
    # Get correct FFUF path for environment
    ffuf_path = get_ffuf_path()
    
    # Add scheme if missing
    if not subdomain.startswith("http://") and not subdomain.startswith("https://"):
        subdomain = "https://" + subdomain

    target_url = subdomain.rstrip("/") + "/FUZZ"
    
    # Create temporary file for JSON output
    import tempfile
    import json
    
    with tempfile.NamedTemporaryFile(mode='w+', suffix='.json', delete=False) as tmp_file:
        json_output_path = tmp_file.name
    
    cmd = [
        ffuf_path,
        "-w", wordlist_path,
        "-u", target_url,
        "-mc", "200,300-399,403",
        "-t", "50",
        "-ac",
        "-o", json_output_path,
        "-of", "json"
    ]

    try:
        result = subprocess.run(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True, 
            timeout=300
        )
        
        # Read JSON output from file
        if os.path.exists(json_output_path):
            try:
                with open(json_output_path, 'r') as f:
                    data = json.load(f)
                
                results = data.get('results', [])
                formatted_results = []
                
                for item in results:
                    formatted_results.append({
                        'url': item.get('url', ''),
                        'status': item.get('status', 0),
                        'length': item.get('length', 0),
                        'words': item.get('words', 0),
                        'lines': item.get('lines', 0)
                    })
                
                return {
                    "success": True,
                    "url": subdomain,
                    "match_count": len(formatted_results),
                    "results": formatted_results
                }
                
            except json.JSONDecodeError as je:
                print(f"❌ ffuf JSON parse error: {str(je)}")
                return {
                    "success": False,
                    "error": f"JSON parse error: {str(je)}",
                    "url": subdomain,
                    "results": []
                }
            finally:
                # Clean up temp file
                try:
                    os.unlink(json_output_path)
                except:
                    pass
        else:
            return {
                "success": False,
                "error": "ffuf did not create output file",
                "url": subdomain,
                "results": []
            }

    except subprocess.TimeoutExpired:
        try:
            os.unlink(json_output_path)
        except:
            pass
        return {
            "success": False,
            "error": "ffuf timeout after 5 minutes",
            "url": subdomain,
            "results": []
        }
    except subprocess.CalledProcessError as e:
        try:
            os.unlink(json_output_path)
        except:
            pass
        return {
            "success": False,
            "error": "FFUF scan failed.",
            "stderr": e.stderr,
            "stdout": e.stdout,
            "url": subdomain,
            "results": []
        }
    except FileNotFoundError:
        return {
            "success": False,
            "error": "FFUF executable not found."
        }
