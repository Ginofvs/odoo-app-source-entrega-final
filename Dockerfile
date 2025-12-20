# Usamos una imagen de Python oficial
FROM python:3.10-slim

# Instalamos dependencias del sistema necesarias para PostgreSQL y Odoo
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiamos los archivos de dependencias primero para aprovechar la caché de Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos el resto del proyecto
COPY . .

# Exponemos el puerto que usa Odoo por defecto
EXPOSE 8069

# Comando para iniciar tu aplicación (ajusta si usas otro comando)
CMD ["python", "setup.py", "run"]
