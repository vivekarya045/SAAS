"""
Tool Manager - Automatically downloads and manages security scanning tools
Handles: subfinder, dnsx, httpx, nuclei, ffuf
"""
import os
import platform
import subprocess
import requests
import zipfile
import tarfile
import shutil
import logging
from pathlib import Path
from typing import Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ToolManager:
    """Manages automatic download and setup of security scanning tools"""
    
    # Tool versions - Update these when new releases are available
    TOOL_VERSIONS = {
        'subfinder': 'v2.6.3',
        'dnsx': 'v1.2.3',
        'httpx': 'v1.3.7',
        'nuclei': 'v3.1.5',
        'ffuf': 'v2.1.0',
        'naabu': 'v2.3.4',
        'tlsx': 'v1.1.2'
    }
    
    # GitHub repository URLs
    TOOL_REPOS = {
        'subfinder': 'projectdiscovery/subfinder',
        'dnsx': 'projectdiscovery/dnsx',
        'httpx': 'projectdiscovery/httpx',
        'nuclei': 'projectdiscovery/nuclei',
        'ffuf': 'ffuf/ffuf',
        'naabu': 'projectdiscovery/naabu',
        'tlsx': 'projectdiscovery/tlsx'
    }
    
    def __init__(self, tools_dir: str = None):
        """
        Initialize tool manager
        
        Args:
            tools_dir: Directory to store tools (default: Backend/tools)
        """
        if tools_dir is None:
            base_dir = Path(__file__).parent.parent
            tools_dir = base_dir / 'tools'
        
        self.tools_dir = Path(tools_dir)
        self.tools_dir.mkdir(parents=True, exist_ok=True)
        
        # Detect OS
        self.os_name = platform.system().lower()
        if self.os_name == 'darwin':
            self.os_name = 'macOS'
        
        # Detect architecture
        machine = platform.machine().lower()
        if machine in ['x86_64', 'amd64']:
            self.arch = 'amd64'
        elif machine in ['arm64', 'aarch64']:
            self.arch = 'arm64'
        else:
            self.arch = '386'
        
        logger.info(f"Tool Manager initialized - OS: {self.os_name}, Arch: {self.arch}, Tools Dir: {self.tools_dir}")
    
    def get_tool_path(self, tool_name: str) -> Path:
        """Get full path to a tool executable"""
        exe_suffix = '.exe' if self.os_name == 'windows' else ''
        return self.tools_dir / f"{tool_name}{exe_suffix}"
    
    def is_tool_installed(self, tool_name: str) -> bool:
        """Check if a tool is already installed"""
        tool_path = self.get_tool_path(tool_name)
        if tool_path.exists():
            # Verify it's executable
            try:
                # ffuf uses -V (capital V) for version, others use -version
                version_flag = '-V' if tool_name == 'ffuf' else '-version'
                result = subprocess.run(
                    [str(tool_path), version_flag],
                    capture_output=True,
                    timeout=5
                )
                return result.returncode == 0
            except:
                return False
        return False
    
    def download_tool(self, tool_name: str) -> bool:
        """
        Download and install a specific tool
        
        Args:
            tool_name: Name of the tool (subfinder, dnsx, httpx, nuclei, ffuf)
        
        Returns:
            True if successful, False otherwise
        """
        if tool_name not in self.TOOL_REPOS:
            logger.error(f"Unknown tool: {tool_name}")
            return False
        
        # Check if already installed
        if self.is_tool_installed(tool_name):
            logger.info(f"✅ {tool_name} already installed")
            return True
        
        version = self.TOOL_VERSIONS[tool_name]
        repo = self.TOOL_REPOS[tool_name]
        
        # Build download URL
        os_name_in_url = self.os_name.lower()
        if os_name_in_url == 'macos':
            os_name_in_url = 'darwin'
        
        archive_ext = 'zip'
        if tool_name == 'ffuf' and self.os_name != 'windows':
            archive_ext = 'tar.gz'
        
        # Construct filename based on tool
        if tool_name == 'ffuf':
            filename = f"ffuf_{version[1:]}_{os_name_in_url}_{self.arch}.{archive_ext}"
        else:
            filename = f"{tool_name}_{version[1:]}_{os_name_in_url}_{self.arch}.{archive_ext}"
        
        url = f"https://github.com/{repo}/releases/download/{version}/{filename}"
        
        logger.info(f"📥 Downloading {tool_name} from {url}")
        
        try:
            # Download file
            response = requests.get(url, stream=True, timeout=300)
            response.raise_for_status()
            
            archive_path = self.tools_dir / filename
            
            with open(archive_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"✅ Downloaded {filename}")
            
            # Extract archive
            if archive_ext == 'zip':
                with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                    zip_ref.extractall(self.tools_dir)
            else:  # tar.gz
                with tarfile.open(archive_path, 'r:gz') as tar_ref:
                    tar_ref.extractall(self.tools_dir)
            
            logger.info(f"✅ Extracted {tool_name}")
            
            # Some archives extract into a nested folder; normalize the binary location
            tool_path = self.get_tool_path(tool_name)
            if not tool_path.exists():
                exe_name = tool_path.name
                for root, _, files in os.walk(self.tools_dir):
                    if exe_name in files:
                        candidate = Path(root) / exe_name
                        try:
                            shutil.move(str(candidate), str(tool_path))
                        except Exception:
                            shutil.copy2(str(candidate), str(tool_path))
                        break

            # Make executable on Unix systems
            if self.os_name != 'windows':
                tool_path = self.get_tool_path(tool_name)
                tool_path.chmod(0o755)
            
            # Clean up archive
            archive_path.unlink()
            
            # Verify installation
            if self.is_tool_installed(tool_name):
                logger.info(f"✅ {tool_name} installed successfully")
                return True
            else:
                logger.error(f"❌ {tool_name} installation verification failed")
                return False
                
        except Exception as e:
            logger.error(f"❌ Failed to download {tool_name}: {str(e)}")
            return False
    
    def ensure_all_tools(self) -> dict:
        """
        Ensure all required tools are installed
        
        Returns:
            Dict with tool names as keys and installation status as values
        """
        results = {}
        for tool_name in self.TOOL_REPOS.keys():
            logger.info(f"Checking {tool_name}...")
            results[tool_name] = self.download_tool(tool_name)
        
        return results
    
    def get_tool_command(self, tool_name: str) -> Optional[str]:
        """
        Get the command path for a tool
        
        Args:
            tool_name: Name of the tool
        
        Returns:
            Full path to tool executable or None if not installed
        """
        if not self.is_tool_installed(tool_name):
            logger.warning(f"Tool {tool_name} not installed, attempting to download...")
            if not self.download_tool(tool_name):
                return None
        
        return str(self.get_tool_path(tool_name))


# Global instance
_tool_manager_instance = None

def get_tool_manager(tools_dir: str = None) -> ToolManager:
    """Get or create global ToolManager instance"""
    global _tool_manager_instance
    if _tool_manager_instance is None:
        _tool_manager_instance = ToolManager(tools_dir)
    return _tool_manager_instance


def ensure_tools_ready() -> dict:
    """
    Convenience function to ensure all tools are ready
    
    Returns:
        Dict with installation status of all tools
    """
    manager = get_tool_manager()
    return manager.ensure_all_tools()


if __name__ == "__main__":
    # Test the tool manager
    print("🔧 Testing Tool Manager...")
    manager = ToolManager()
    results = manager.ensure_all_tools()
    
    print("\n📊 Installation Results:")
    for tool, status in results.items():
        status_icon = "✅" if status else "❌"
        print(f"{status_icon} {tool}: {'Installed' if status else 'Failed'}")
    
    print("\n🔍 Tool Paths:")
    for tool in manager.TOOL_REPOS.keys():
        path = manager.get_tool_command(tool)
        print(f"  {tool}: {path}")
