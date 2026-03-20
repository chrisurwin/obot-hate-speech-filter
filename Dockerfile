FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency resolution
RUN pip install uv

# Copy dependencies
COPY pyproject.toml ./

# Install dependencies directly using uv
RUN uv pip install --system fastapi uvicorn pydantic alt-profanity-check scikit-learn

# Pre-download the profanity check model during build
RUN python -c "from profanity_check import predict; predict(['test'])"

# Copy source code
COPY . .

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8000
ENV HOST=0.0.0.0

EXPOSE 8000

CMD ["python", "main.py"]
