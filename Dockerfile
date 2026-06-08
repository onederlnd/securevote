# Dockerfile
# Python 3.13 slim — smaller image, faster builds
FROM python:3.13-slim

# Set working directory inside container
WORKDIR /app

# Copy requirements first — Docker caches this layer
# Changes to app code won't invalidate this cache
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy app code after dependencies
COPY . .

# Expose Flask port
EXPOSE 5000

# Environment variables for Flask
ENV FLASK_APP=app
ENV FLASK_ENV=development

# Run Flask dev server
# 0.0.0.0 makes it accessible outside the container
CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]