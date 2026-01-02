FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 -s /bin/bash gridmind

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml ./

# Install Python dependencies
RUN pip install --no-cache-dir -e .

# Copy application code
COPY core/ ./core/
COPY plugins/ ./plugins/

# Create config directory and set ownership
RUN mkdir -p /config && chown -R gridmind:gridmind /config /app

# Switch to non-root user
USER gridmind

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["uvicorn", "core.app:app", "--host", "0.0.0.0", "--port", "8000"]
