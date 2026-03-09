FROM python:3.12-slim

LABEL maintainer="Cystar Security"
LABEL description="Scanning Engine - HexStrike AI Security Scanner with 20+ Tools"

# ── System dependencies ────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    nmap \
    masscan \
    git \
    curl \
    wget \
    dnsutils \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    libpcap-dev \
    whois \
    perl libnet-ssleay-perl \
    ruby \
    && rm -rf /var/lib/apt/lists/*

# nikto (install from git, not in Debian Trixie repos)
RUN git clone --depth 1 https://github.com/sullo/nikto.git /opt/nikto \
    && ln -s /opt/nikto/program/nikto.pl /usr/local/bin/nikto

# whatweb (technology fingerprinting)
RUN git clone --depth 1 https://github.com/urbanadventurer/WhatWeb.git /opt/whatweb \
    && ln -s /opt/whatweb/whatweb /usr/local/bin/whatweb

# ── Install Go tools from ProjectDiscovery releases ────────────────────
# naabu
RUN set -eux; \
    curl -fsSL "https://github.com/projectdiscovery/naabu/releases/download/v2.3.4/naabu_2.3.4_linux_amd64.zip" \
      -o /tmp/naabu.zip; \
    python3 -c "import zipfile; z=zipfile.ZipFile('/tmp/naabu.zip'); z.extract('naabu','/usr/local/bin'); z.close()"; \
    chmod +x /usr/local/bin/naabu; \
    rm -f /tmp/naabu.zip

# testssl.sh
RUN git clone --depth 1 https://github.com/drwetter/testssl.sh.git /opt/testssl \
    && ln -s /opt/testssl/testssl.sh /usr/local/bin/testssl.sh

# dirsearch + wafw00f + sqlmap
RUN pip install --no-cache-dir dirsearch wafw00f sqlmap

# ── Go binaries: gobuster, gau, waybackurls ────────────────────
# gobuster v3.6
RUN set -eux; \
    curl -fsSL "https://github.com/OJ/gobuster/releases/download/v3.6.0/gobuster_Linux_x86_64.tar.gz" \
      -o /tmp/gobuster.tar.gz; \
    tar xzf /tmp/gobuster.tar.gz -C /usr/local/bin gobuster; \
    chmod +x /usr/local/bin/gobuster; \
    rm -f /tmp/gobuster.tar.gz

# amass v4.2.0 (OWASP) — REMOVED: redundant with subfinder for subdomain discovery
# RUN set -eux; \
#     curl -fsSL "https://github.com/owasp-amass/amass/releases/download/v4.2.0/amass_Linux_amd64.zip" \
#       -o /tmp/amass.zip; \
#     python3 -c "import zipfile; z=zipfile.ZipFile('/tmp/amass.zip'); [z.extract(m,'/tmp/amass_ext') for m in z.namelist() if m.endswith('amass')]; z.close()"; \
#     find /tmp/amass_ext -name amass -type f -exec mv {} /usr/local/bin/amass \; ; \
#     chmod +x /usr/local/bin/amass; \
#     rm -rf /tmp/amass.zip /tmp/amass_ext

# gau v2.2.4 (GetAllURLs)
RUN set -eux; \
    curl -fsSL "https://github.com/lc/gau/releases/download/v2.2.4/gau_2.2.4_linux_amd64.tar.gz" \
      -o /tmp/gau.tar.gz; \
    tar xzf /tmp/gau.tar.gz -C /usr/local/bin gau; \
    chmod +x /usr/local/bin/gau; \
    rm -f /tmp/gau.tar.gz

# waybackurls
RUN set -eux; \
    curl -fsSL "https://github.com/tomnomnom/waybackurls/releases/download/v0.1.0/waybackurls-linux-amd64-0.1.0.tgz" \
      -o /tmp/waybackurls.tgz; \
    tar xzf /tmp/waybackurls.tgz -C /usr/local/bin waybackurls; \
    chmod +x /usr/local/bin/waybackurls; \
    rm -f /tmp/waybackurls.tgz

# wpscan (Ruby-based WordPress scanner)
RUN apt-get update && apt-get install -y --no-install-recommends ruby-dev \
    && gem install wpscan --no-document \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Python dependencies ────────────────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Download ProjectDiscovery Go binaries at build time ────────────────
COPY init_tools.py .
COPY tool_tracker.py .
COPY utils/ ./utils/
RUN mkdir -p /app/tools/wordlists && python3 init_tools.py || true

# ── Copy wordlists ────────────────────────────────────────────────────
COPY wordlists/ /app/tools/wordlists/

# ── Copy application code ─────────────────────────────────────────────
COPY app/ ./app/

# ── Entrypoint: updates nuclei templates on start, then launches gunicorn ─
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

EXPOSE 8888

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8888/health || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
