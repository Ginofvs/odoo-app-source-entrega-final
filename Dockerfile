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

# Copiamos el nuevo requirements.txt que acabas de limpiar
COPY requirements.txt .

# Actualizamos herramientas de empaquetado e instalamos dependencias
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# Copiamos todo el código de tu proyecto (incluyendo setup.py y odoo/)
COPY . .

# Exponemos el puerto estándar de Odoo
EXPOSE 8069

# El comando correcto para iniciar Odoo 17 y conectar a la DB
# Ejecutamos el binario desde la subcarpeta correcta
CMD ["python3", "odoo/odoo-bin", "--config=/app/odoo.conf"]
