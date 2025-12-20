FROM python:3.10-slim

# Instalamos dependencias de sistema necesarias para compilar las librerías del requirements.txt
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    libxml2-dev \
    libxslt1-dev \
    libevent-dev \
    libsasl2-dev \
    libldap2-dev \
    libpq-dev \
    libjpeg-dev \
    libffi-dev \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiamos el archivo de requerimientos
COPY requirements.txt .

# Actualizamos pip e instalamos las dependencias
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiamos el resto del proyecto
COPY . .

EXPOSE 8069

# Comando de inicio
CMD ["python", "setup.py", "run"]
