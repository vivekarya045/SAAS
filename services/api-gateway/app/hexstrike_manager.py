"""
HexStrike AI Manager — HTTP client for the scanning engine.
Mirrors services/processing/hexstrike_manager.py so api-gateway routes
can orchestrate scans directly when needed (SSE streaming endpoints).
"""

import requests
import logging
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)


class HexStrikeManager:
    """HexStrike AI orchestrator — uses AI intelligence for tool selection & scanning."""

    CORE_TOOLS = [
        "httpx", "nuclei", "dnsx", "nmap", "naabu", "masscan",
        "whatweb", "tlsx", "ffuf", "dirsearch",
    ]

    EXTENDED_TOOLS = ["nikto", "gobuster", "testssl", "wafw00f", "curl", "dig", "gau", "waybackurls"]
    HEAVY_TOOLS = ["sqlmap", "wpscan"]  # amass removed — redundant with subfinder

    ALL_TOOLS = CORE_TOOLS + EXTENDED_TOOLS + HEAVY_TOOLS

    def __init__(self, hexstrike_url: str = "http://scanning-engine:8888"):
        self.hexstrike_url = hexstrike_url
        self.session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=100, pool_maxsize=100, max_retries=2
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.max_workers = 10

    def analyze_target(self, target: str) -> Dict[str, Any]:
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/analyze",
                json={"target": target}, timeout=30,
            )
            if resp.status_code == 200:
                data = resp.json()
                return data if "target" in data else data.get("analysis", data)
        except Exception as e:
            logger.warning(f"AI analysis failed for {target}: {e}")
        return {}

    def get_optimal_tools(self, target: str, scan_type: str = "comprehensive") -> List[str]:
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/tools/optimal",
                json={"target": target, "scan_type": scan_type}, timeout=20,
            )
            if resp.status_code == 200:
                tools = resp.json().get("recommended_tools", [])
                if tools:
                    logger.info(f"AI selected {len(tools)} tools for {target}: {tools}")
                    return tools
        except Exception as e:
            logger.warning(f"AI tool selection failed for {target}: {e}")
        return list(self.ALL_TOOLS)

    def discover_subdomains(self, domain: str) -> List[str]:
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/discover/subdomains",
                json={"domain": domain}, timeout=300,
            )
            if resp.status_code == 200:
                subs = resp.json().get("subdomains", [domain])
                logger.info(f"Discovery returned {len(subs)} subdomains for {domain}")
                return subs
        except Exception as e:
            logger.error(f"Subdomain discovery failed: {e}")
        return [domain]

    def scan_all_subdomains_parallel(self, domain: str) -> List[Dict[str, Any]]:
        """Full HexStrike AI scan: analyze -> discover -> select tools -> parallel scan."""
        logger.info(f"HexStrike AI: Starting scan for {domain}")

        domain_analysis = self.analyze_target(domain)
        logger.info(f"AI Intelligence -> Risk: {domain_analysis.get('risk_level', 'unknown')}")

        subdomains = self.discover_subdomains(domain)
        total = len(subdomains)
        logger.info(f"Discovered {total} subdomains")

        ai_tools = self.get_optimal_tools(domain)
        tools_to_use = list(dict.fromkeys(self.CORE_TOOLS + ai_tools + self.EXTENDED_TOOLS + self.HEAVY_TOOLS))
        logger.info(f"Final tool set ({len(tools_to_use)} tools)")

        results = []
        completed = 0

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self._scan_single_subdomain, sub, tools_to_use): sub
                for sub in subdomains
            }
            for future in as_completed(futures):
                sub = futures[future]
                completed += 1
                try:
                    result = future.result(timeout=600)
                    results.append(result)
                    logger.info(
                        f"[{completed}/{total}] {sub} -> "
                        f"HTTP {result.get('httpx_status_code', 0)} | "
                        f"{len(result.get('vulnerabilities', []))} vulns"
                    )
                except Exception as e:
                    logger.error(f"[{completed}/{total}] {sub} failed: {e}")

        logger.info(f"Scan complete: {len(results)}/{total} subdomains")
        return results

    def _scan_single_subdomain(
        self, subdomain: str, tools: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        scan_tools = tools or self.ALL_TOOLS
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/scan/subdomain",
                json={"subdomain": subdomain, "tools": scan_tools},
                timeout=600,
            )
            if resp.status_code == 200:
                return resp.json()
            logger.error(f"Scan HTTP {resp.status_code} for {subdomain}")
        except Exception as e:
            logger.error(f"Scan failed for {subdomain}: {e}")

        return {
            "subdomain": subdomain, "status": "error",
            "vulnerabilities": [], "ports": [], "open_ports": [],
            "technologies": [], "httpx_tech": [],
        }
