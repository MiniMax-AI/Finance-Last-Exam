FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        fonts-noto-cjk \
        git \
        libreoffice-calc \
        libreoffice-writer \
        nodejs \
        poppler-data \
        poppler-utils \
        unzip \
    && rm -rf /var/lib/apt/lists/*

RUN python -m pip install --no-cache-dir \
        openpyxl==3.1.5 \
        python-docx==1.1.2 \
        pypdf==5.4.0 \
        pandas==2.2.3 \
        numpy==2.1.3 \
        scipy==1.14.1 \
        lxml==5.3.0 \
        matplotlib==3.9.2 \
        pillow==11.0.0

RUN mkdir -p /workspace/input /workspace/work/workspace /workspace/deliverables

COPY ["workspace/01_FY2024_Public_Filing_and_Brand_Register.docx", "/workspace/input/01_FY2024_Public_Filing_and_Brand_Register.docx"]
COPY ["workspace/01_FY2024_Public_Filing_and_Brand_Register.docx", "/workspace/work/workspace/01_FY2024_Public_Filing_and_Brand_Register.docx"]
COPY ["workspace/02_Global_Team_2024_US_EU_Survey_Excerpt.docx", "/workspace/input/02_Global_Team_2024_US_EU_Survey_Excerpt.docx"]
COPY ["workspace/02_Global_Team_2024_US_EU_Survey_Excerpt.docx", "/workspace/work/workspace/02_Global_Team_2024_US_EU_Survey_Excerpt.docx"]
COPY ["workspace/03_Vendor_RateCard_and_Feasibility_Data.xlsx", "/workspace/input/03_Vendor_RateCard_and_Feasibility_Data.xlsx"]
COPY ["workspace/03_Vendor_RateCard_and_Feasibility_Data.xlsx", "/workspace/work/workspace/03_Vendor_RateCard_and_Feasibility_Data.xlsx"]
COPY ["workspace/04_IC_Memo_Questions_and_Data_Team_Specs.docx", "/workspace/input/04_IC_Memo_Questions_and_Data_Team_Specs.docx"]
COPY ["workspace/04_IC_Memo_Questions_and_Data_Team_Specs.docx", "/workspace/work/workspace/04_IC_Memo_Questions_and_Data_Team_Specs.docx"]

RUN chmod -R a-w /workspace/input /workspace/work/workspace

WORKDIR /workspace/work
