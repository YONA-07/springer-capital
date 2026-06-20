# Use official Python image
FROM python:3.10-slim

# Set working directory inside container
WORKDIR /app

# Copy requirements file first
COPY requirements.txt .

# Install all dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy all project files into container
COPY . .

# Create output and profiling folders inside container
RUN mkdir -p output profiling

# Run both scripts when container starts
CMD ["sh", "-c", "python profiling.py && python pipeline.py"]