"""
Tool Manager - Downloads and manages ProjectDiscovery security scanning tools.
Handles: subfinder, dnsx, httpx, nuclei, ffuf, naabu, tlsx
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

    TOOL_VERSIONS = {
        'subfinder': 'v2.6.3',
        'dnsx': 'v1.2.3',
        'httpx': 'v1.3.7',
        'nuclei': 'v3.1.5',
        'ffuf': 'v2.1.0',
        'naabu': 'v2.3.4',
        'tlsx': 'v1.1.2'
    }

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
        if tools_dir is None:
            tools_dir = '/app/tools'
        self.tools_dir = Path(tools_dir)
        self.tools_dir.mkdir(parents=True, exist_ok=True)

        self.os_name = platform.system().lower()
        if self.os_name == 'darwin':
            self.os_name = 'macOS'

        machine = platform.machine().lower()
        if machine in ['x86_64', 'amd64']:
            self.arch = 'amd64'
        elif machine in ['arm64', 'aarch64']:
            self.arch = 'arm64'
        else:
            self.arch = '386'

        logger.info(f"Tool Manager initialized - OS: {self.os_name}, Arch: {self.arch}, Tools Dir: {self.tools_dir}")

    def get_tool_path(self, tool_name: str) -> Path:
        exe_suffix = '.exe' if self.os_name == 'windows' else ''
        return self.tools_dir / f"{tool_name}{exe_suffix}"

    def is_tool_installed(self, tool_name: str) -> bool:
        tool_path = self.get_tool_path(tool_name)
        if tool_path.exists():
            try:
                version_flag = '-V' if tool_name == 'ffuf' else '-version'
                result = subprocess.run(
                    [str(tool_path), version_flag],
                    capture_output=True,
                    timeout=5
                )
                return result.returncode == 0
            except Exception:
                return False
        return False

    def download_tool(self, tool_name: str) -> bool:
        if tool_name not in self.TOOL_REPOS:
            logger.error(f"Unknown tool: {tool_name}")
            return False

        if self.is_tool_installed(tool_name):
            logger.info(f"✅ {tool_name} already installed")
            return True

        version = self.TOOL_VERSIONS[tool_name]
        repo = self.TOOL_REPOS[tool_name]

        os_name_in_url = self.os_name.lower()
        if os_name_in_url == 'macos':
            os_name_in_url = 'darwin'

        archive_ext = 'zip'
        if tool_name == 'ffuf' and self.os_name != 'windows':
            archive_ext = 'tar.gz'

        if tool_name == 'ffuf':
            filename = f"ffuf_{version[1:]}_{os_name_in_url}_{self.arch}.{archive_ext}"
        else:
            filename = f"{tool_name}_{version[1:]}_{os_name_in_url}_{self.arch}.{archive_ext}"

        url = f"https://github.com/{repo}/releases/download/{version}/{filename}"
        logger.info(f"📥 Downloading {tool_name} from {url}")

        try:
            response = requests.get(url, stream=True, timeout=300)
            response.raise_for_status()

            archive_path = self.tools_dir / filename
            with open(archive_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"✅ Downloaded {filename}")

            if archive_ext == 'zip':
                with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                    zip_ref.extractall(self.tools_dir)
            else:
                with tarfile.open(archive_path, 'r:gz') as tar_ref:
                    tar_ref.extractall(self.tools_dir)

            logger.info(f"✅ Extracted {tool_name}")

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

            if self.os_name != 'windows':
                tool_path = self.get_tool_path(tool_name)
                tool_path.chmod(0o755)

            archive_path.unlink()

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
        results = {}
        for tool_name in self.TOOL_REPOS.keys():
            logger.info(f"Checking {tool_name}...")
            results[tool_name] = self.download_tool(tool_name)
        return results

    def get_tool_command(self, tool_name: str) -> Optional[str]:
        if not self.is_tool_installed(tool_name):
            logger.warning(f"Tool {tool_name} not installed, attempting to download...")
            if not self.download_tool(tool_name):
                return None
        return str(self.get_tool_path(tool_name))


_tool_manager_instance = None

def get_tool_manager(tools_dir: str = None) -> ToolManager:
    global _tool_manager_instance
    if _tool_manager_instance is None:
        _tool_manager_instance = ToolManager(tools_dir)
    return _tool_manager_instance
