FROM python:3.9-slim-buster as base

# Setup env
ENV LANG C.UTF-8
ENV LC_ALL C.UTF-8
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONFAULTHANDLER 1
ENV PATH=/home/bpauser/.local/bin:$PATH
ENV FT_APP_ENV="docker"

# Fix Debian Buster repositories (moved to archive)
RUN sed -i 's/deb.debian.org/archive.debian.org/g' /etc/apt/sources.list \
  && sed -i 's/security.debian.org/archive.debian.org/g' /etc/apt/sources.list \
  && sed -i '/stretch-updates/d' /etc/apt/sources.list

# Install system dependencies for all packages including TA-Lib, matplotlib, etc.
RUN apt-get update \
  && apt-get install -y \
    sudo \
    build-essential \
    autotools-dev \
    autoconf \
    automake \
    libtool \
    libssl-dev \
    git \
    libffi-dev \
    libgfortran5 \
    pkg-config \
    cmake \
    gcc \
    gfortran \
    libopenblas-dev \
    liblapack-dev \
    libpng-dev \
    libfreetype6-dev \
    libjpeg-dev \
    libtiff-dev \
    liblcms2-dev \
    libwebp-dev \
    zlib1g-dev \
    libbz2-dev \
    libreadline-dev \
    libsqlite3-dev \
    llvm \
    libncurses5-dev \
    libncursesw5-dev \
    xz-utils \
    tk-dev \
    libxml2-dev \
    libxmlsec1-dev \
    libffi-dev \
    liblzma-dev \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

# Prepare environment
RUN mkdir /binance-pump-alerts \
  && useradd -u 1000 -G sudo -U -m bpauser \
  && chown bpauser:bpauser /binance-pump-alerts \
  # Allow sudoers
  && echo "bpauser ALL=(ALL) NOPASSWD: /bin/chown" >> /etc/sudoers

WORKDIR /binance-pump-alerts

# Install dependencies
FROM base as python-deps

# Ensure user permissions in this stage
RUN chown bpauser:bpauser /binance-pump-alerts

# Upgrade pip and install Python dependencies
USER bpauser
RUN pip install --upgrade pip

# Install dependencies
COPY requirements.txt /binance-pump-alerts/
RUN pip install --user --no-cache-dir -r requirements.txt

# Copy dependencies to runtime-image
FROM base as runtime-image

# Copy Python packages
COPY --from=python-deps /home/bpauser/.local /home/bpauser/.local

# Set Python path for user-installed packages
ENV PYTHONPATH=/home/bpauser/.local/lib/python3.9/site-packages:$PYTHONPATH

USER bpauser

COPY --chown=bpauser:bpauser . /binance-pump-alerts/

RUN chmod a+x entrypoint.sh

# Default entrypoint - can be overridden for testing
ENTRYPOINT ["./entrypoint.sh"]
CMD ["python", "pumpAlerts.py"]
