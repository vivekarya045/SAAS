#!/bin/bash
# Download Linux binaries for ProjectDiscovery tools

echo "Downloading Linux binaries for scanning tools..."

cd /app/tools || exit 1

# Download Subfinder
echo "Downloading Subfinder..."
curl -L https://github.com/projectdiscovery/subfinder/releases/download/v2.6.3/subfinder_2.6.3_linux_amd64.zip -o subfinder.zip
unzip -o subfinder.zip
chmod +x subfinder
rm subfinder.zip
echo "✓ Subfinder installed"

# Download dnsx
echo "Downloading dnsx..."
curl -L https://github.com/projectdiscovery/dnsx/releases/download/v1.2.3/dnsx_1.2.3_linux_amd64.zip -o dnsx.zip
unzip -o dnsx.zip
chmod +x dnsx
rm dnsx.zip
echo "✓ dnsx installed"

# Download httpx  
echo "Downloading httpx..."
curl -L https://github.com/projectdiscovery/httpx/releases/download/v1.3.7/httpx_1.3.7_linux_amd64.zip -o httpx.zip
unzip -o httpx.zip
chmod +x httpx
rm httpx.zip
echo "✓ httpx installed"

# Download nuclei
echo "Downloading nuclei..."
curl -L https://github.com/projectdiscovery/nuclei/releases/download/v3.1.5/nuclei_3.1.5_linux_amd64.zip -o nuclei.zip
unzip -o nuclei.zip
chmod +x nuclei
rm nuclei.zip
echo "✓ nuclei installed"

echo ""
echo "All tools installed successfully!"
ls -lh /app/tools/
