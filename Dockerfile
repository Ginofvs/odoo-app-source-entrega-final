FROM python:3.10-slim

# Instalamos dependencias de compilación para Odoo y PostgreSQL
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libldap2-dev \
    libsasl2-dev \
    libxml2-dev \
    libxslt1-dev \
    libjpeg-dev \
    libffi-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiamos requerimientos e instalamos
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiamos el resto del proyecto
COPY . .

# Odoo usa el puerto 8069 por defecto
EXPOSE 8069

# Comando de inicio según tu estructura
CMD ["python", "setup.py", "run"]
