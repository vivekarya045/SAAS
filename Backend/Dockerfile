FROM python:3.9-slim

# Set the working directory
WORKDIR /app

# Install system dependencies and security scanning tools
RUN apt-get update && apt-get install -y \
    curl \
    unzip \
    nmap \
    nikto \
    sqlmap \
    whatweb \
    dnsutils \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install testssl.sh
RUN git clone --depth 1 https://github.com/drwetter/testssl.sh.git /opt/testssl.sh \
    && chmod +x /opt/testssl.sh/testssl.sh \
    && ln -sf /opt/testssl.sh/testssl.sh /usr/local/bin/testssl.sh \
    && ln -sf /opt/testssl.sh/testssl.sh /usr/local/bin/testssl

# Copy the requirements file
COPY requirements.txt .

# Install the dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY . .

# Set environment variables
ENV FLASK_APP=main.py
ENV FLASK_RUN_HOST=0.0.0.0
ENV PATH="/app/tools:${PATH}"
ENV TOOLS_DIR=/app/tools

# ✅ Automatically download all security tools using tool_manager
RUN mkdir -p /app/tools && python init_tools.py

# Expose the port the app runs on
EXPOSE 5000

# Command to run the application
CMD ["flask", "run"]