"""
HexStrike AI Manager - Intelligent Vulnerability Scanner
Orchestrates 5-stage AI analysis with adaptive multi-level scanning.
Uses HexStrike AI intelligence for per-target tool selection.
"""

import requests
import logging
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import time

logger = logging.getLogger(__name__)


class HexStrikeManager:
    """HexStrike AI orchestrator — uses real AI intelligence for tool selection & scanning"""

    # ── Comprehensive tool arsenal ──────────────────────────────────────
    # Core tools (ALWAYS run — critical for baseline: HTTP, DNS, ports, vulns,
    # tech fingerprint, SSL/TLS, directory fuzzing, CVE scanning)
    CORE_TOOLS = [
        "httpx",       # HTTP probe + tech detection + geolocation + TLS
        "nuclei",      # CVE / vulnerability scanning (critical,high,medium)
        "dnsx",        # DNS resolution + records
        "nmap",        # Port scanning + service version detection
        "naabu",       # Fast TCP port discovery (2000 ports)
        "masscan",     # Ultra-fast port sweep (1-5000)
        "whatweb",     # Technology fingerprinting
        "tlsx",        # SSL/TLS certificate details
        "ffuf",        # Directory & file fuzzing
        "dirsearch",   # Directory brute-force scanning
    ]

    # Extended tools (only tools with dedicated runners in hexstrike_server)
    # NOTE: subfinder/amass are discovery-only, used in discover_subdomains(), NOT here
    EXTENDED_TOOLS = [
        "nikto",       # Web server vulnerability scanner
        "gobuster",    # Directory brute-force
        "testssl",     # Comprehensive SSL/TLS testing
        "wafw00f",     # WAF detection & fingerprinting
        "curl",        # HTTP header inspection
    ]

    # All tools combined
    ALL_TOOLS = CORE_TOOLS + EXTENDED_TOOLS

    def __init__(self, hexstrike_url: str = "http://hexstrike-server:8888"):
        self.hexstrike_url = hexstrike_url
        self.session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=100, pool_maxsize=100, max_retries=2
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.max_workers = 10  # More parallel subdomain scans

    # ── HexStrike AI Intelligence ──────────────────────────────────────

    def analyze_target(self, target: str) -> Dict[str, Any]:
        """Call HexStrike AI /api/analyze for full target intelligence."""
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/analyze",
                json={"target": target},
                timeout=30,
            )
            if resp.status_code == 200:
                data = resp.json()
                # The endpoint wraps analysis at top-level (not nested)
                return data if "target" in data else data.get("analysis", data)
        except Exception as e:
            logger.warning(f"⚠️ AI analysis failed for {target}: {e}")
        return {}

    def get_optimal_tools(self, target: str, scan_type: str = "comprehensive") -> List[str]:
        """Call HexStrike AI /api/tools/optimal to get AI-selected tools for a target."""
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/tools/optimal",
                json={"target": target, "scan_type": scan_type},
                timeout=20,
            )
            if resp.status_code == 200:
                data = resp.json()
                tools = data.get("recommended_tools", [])
                if tools:
                    logger.info(f"🧠 AI selected {len(tools)} tools for {target}: {tools}")
                    return tools
        except Exception as e:
            logger.warning(f"⚠️ AI tool selection failed for {target}: {e}")
        return list(self.ALL_TOOLS)  # fallback: use all

    # ── Discovery ──────────────────────────────────────────────────────

    def discover_subdomains(self, domain: str) -> List[str]:
        """Discover subdomains via HexStrike server (subfinder + amass + wordlist bruteforce)."""
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/discover/subdomains",
                json={"domain": domain},
                timeout=300,  # Discovery can take a while
            )
            if resp.status_code == 200:
                subs = resp.json().get("subdomains", [domain])
                logger.info(f"📡 Discovery returned {len(subs)} subdomains for {domain}")
                return subs
        except Exception as e:
            logger.error(f"Subdomain discovery failed: {e}")
        return [domain]

    # ── Main scan orchestrator ─────────────────────────────────────────

    def scan_all_subdomains_parallel(self, domain: str) -> List[Dict[str, Any]]:
        """
        🚀 Full HexStrike AI-powered scan:
        1. AI-analyze the domain for intelligence
        2. Discover subdomains
        3. AI-select optimal tools per subdomain
        4. Parallel scan every subdomain with comprehensive tooling
        """
        logger.info(f"{'='*60}")
        logger.info(f"🚀 HexStrike AI: Starting comprehensive scan for {domain}")
        logger.info(f"{'='*60}")

        # ── Stage 1: AI Domain Intelligence ────────────────────────────
        logger.info(f"🧠 Stage 1: AI analyzing domain {domain}...")
        domain_analysis = self.analyze_target(domain)
        risk_level = domain_analysis.get("risk_level", "unknown")
        attack_vectors = domain_analysis.get("attack_vectors", [])
        detected_techs = domain_analysis.get("detected_technologies", [])
        logger.info(
            f"🧠 AI Intelligence → Risk: {risk_level} | "
            f"Techs: {detected_techs} | Vectors: {attack_vectors[:3]}"
        )

        # ── Stage 2: Subdomain Discovery ──────────────────────────────
        logger.info(f"🔍 Stage 2: Discovering subdomains for {domain}...")
        subdomains = self.discover_subdomains(domain)
        total = len(subdomains)
        logger.info(f"📊 Discovered {total} subdomains")

        # ── Stage 3: AI Tool Selection ────────────────────────────────
        logger.info(f"🧠 Stage 3: AI selecting optimal tools for {domain}...")
        ai_tools = self.get_optimal_tools(domain, scan_type="comprehensive")
        # Merge AI tools with CORE_TOOLS to ensure baseline coverage, then add extended
        tools_to_use = list(dict.fromkeys(self.CORE_TOOLS + ai_tools + self.EXTENDED_TOOLS))
        logger.info(f"🔧 Final tool set ({len(tools_to_use)} tools): {tools_to_use}")

        # ── Stage 4: Parallel Subdomain Scanning ──────────────────────
        logger.info(f"⚡ Stage 4: Scanning {total} subdomains with {len(tools_to_use)} tools each...")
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
                    # Log a compact summary per subdomain
                    status = result.get("httpx_status_code", 0)
                    vulns = len(result.get("vulnerabilities", []))
                    ports = len(result.get("open_ports", []) or result.get("ports", []))
                    techs = len(result.get("httpx_tech", []) or result.get("technologies", []))
                    logger.info(
                        f"✅ [{completed}/{total}] {sub} → "
                        f"HTTP {status} | {vulns} vulns | {ports} ports | {techs} techs"
                    )
                except Exception as e:
                    logger.error(f"❌ [{completed}/{total}] {sub} failed: {e}")

        logger.info(f"{'='*60}")
        logger.info(
            f"🏁 Scan complete: {len(results)}/{total} subdomains | "
            f"{len(tools_to_use)} tools per subdomain"
        )
        logger.info(f"{'='*60}")
        return results

    def _scan_single_subdomain(
        self, subdomain: str, tools: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Scan a single subdomain with specified tools via HexStrike server."""
        scan_tools = tools or self.ALL_TOOLS
        try:
            resp = self.session.post(
                f"{self.hexstrike_url}/api/scan/subdomain",
                json={"subdomain": subdomain, "tools": scan_tools},
                timeout=600,
            )
            if resp.status_code == 200:
                return resp.json()
            else:
                logger.error(
                    f"Scan HTTP {resp.status_code} for {subdomain}: {resp.text[:200]}"
                )
        except Exception as e:
            logger.error(f"Single scan failed for {subdomain}: {e}")

        return {
            "subdomain": subdomain,
            "status": "error",
            "vulnerabilities": [],
            "ports": [],
            "open_ports": [],
            "technologies": [],
            "httpx_tech": [],
        }
