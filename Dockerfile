# Usamos la imagen completa de Python para asegurar compatibilidad
FROM python:3.10

# Instalamos dependencias de sistema necesarias para Odoo 17 y PostgreSQL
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

# Copiamos requirements y actualizamos herramientas
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# Copiamos todo el código
COPY . .

# Damos permiso de ejecución al binario de Odoo
RUN chmod +x /app/odoo/odoo-bin

# Exponemos el puerto
EXPOSE 8069

# Iniciamos Odoo con ruta absoluta (La forma más segura)
CMD ["python3", "/app/odoo/odoo-bin", "--config=/app/odoo.conf"]
