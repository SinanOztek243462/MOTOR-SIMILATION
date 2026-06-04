FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the source code
COPY src/ ./src/

# Expose the API port
EXPOSE 8000

# Run the API via Uvicorn
CMD ["uvicorn", "src.api.motor_api:app", "--host", "0.0.0.0", "--port", "8000"]
