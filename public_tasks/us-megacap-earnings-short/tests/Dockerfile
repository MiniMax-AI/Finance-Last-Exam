FROM python:3.12-slim-bookworm
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates poppler-utils unzip \
       libreoffice-calc libreoffice-writer libreoffice-impress \
    && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir \
    numpy==2.1.3 pandas==2.2.3 \
    openpyxl==3.1.5 pypdf==5.4.0 pdfplumber==0.11.4 python-docx==1.1.2 python-pptx==1.0.2
WORKDIR /tests
COPY test.sh verify.py recalc_xlsx.py grader_config.json rubric_v4.json rubric_full.json artifact_spec.json /tests/
RUN chmod 0755 /tests/test.sh /tests/recalc_xlsx.py
