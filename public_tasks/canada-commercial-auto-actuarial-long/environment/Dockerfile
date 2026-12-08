# Answering environment. A fresh copy of this image is also used as the separate verifier environment
# (task.toml: [verifier] environment_mode = "separate"); /tests is uploaded only into the verifier copy.
FROM python:3.12-slim

# Node.js is only needed by the verifier's default judge (Codex CLI); it is not used for answering.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libreoffice-calc-nogui nodejs npm \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
        pandas==2.3.3 numpy==1.26.4 scipy==1.17.1 statsmodels==0.15.0 matplotlib==3.11.2 pypdf==7.3.0 reportlab==5.1.3 openpyxl==3.1.5 python-pptx==1.0.2 python-docx==1.2.0

RUN npm install -g @openai/codex@0.160.1 && npm cache clean --force

# The 21 supplied workspace files (root + 5 subfolders), read-only at /input. Deliverables go to /output.
COPY input/ /input/
RUN chmod -R a-w /input && mkdir -p /output && chmod 777 /output

WORKDIR /workspace
