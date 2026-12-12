FROM langflowai/langflow:latest

# CPU-only PyTorch first, so sentence-transformers does not pull the large
# CUDA wheels from PyPI as a dependency.
RUN python -m pip install --no-cache-dir --break-system-packages \
      --index-url https://download.pytorch.org/whl/cpu torch

COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir --break-system-packages \
      -r /tmp/requirements.txt
