FROM python:3.12-slim-bookworm
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl fonts-noto-cjk git \
       libreoffice-calc libreoffice-writer libreoffice-impress \
       poppler-data poppler-utils unzip \
    && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir numpy==2.1.3 pandas==2.2.3 openpyxl==3.1.5 pypdf==5.4.0 python-docx==1.1.2 python-pptx==1.0.2 reportlab==4.2.5
WORKDIR /workspace
COPY workspace/ /workspace/materials/
RUN mkdir -p /workspace/output
