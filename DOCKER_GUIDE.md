# Docker Setup Guide for AI Workplace People Detection System

This guide explains how to run the AI Workplace People Detection System inside Docker containers.

## Prerequisites

- **Docker** installed ([Download Docker Desktop](https://www.docker.com/products/docker-desktop))
- **Docker Compose** installed (usually comes with Docker Desktop)
- Network access to the AI detector API (172.16.10.107:8080)
- Network access to SQL Server (172.16.32.23)

---

## Quick Start

### Option 1: Using Docker Compose (Recommended)

The easiest way to run the application in Docker:

```powershell
# Navigate to the project directory
cd C:\Users\Vaps\PycharmProjects\AIWorkplace

# Build and start the container
docker-compose up --build

# Run in background mode
docker-compose up -d --build

# View logs
docker-compose logs -f

# Stop the container
docker-compose down
```

### Option 2: Using Docker CLI Directly

```powershell
# Build the Docker image
docker build -t ai-workplace-detector .

# Run the container with environment variables
docker run -d `
  -e BASE_URL=https://172.16.10.107:8080 `
  -e API_PASSWORD=Admin@123 `
  -e FETCH_INTERVAL_SECONDS=300 `
  -e CONFIDENCE_MIN=0.88 `
  -e CONFIDENCE_MAX=1.0 `
  -e SQL_ENABLED=true `
  -e DB_DRIVER="ODBC Driver 18 for SQL Server" `
  -e DB_SERVER=172.16.32.23 `
  -e DB_NAME=VMS_TEST_2025 `
  -e DB_USER=Vaps `
  -e DB_PASSWORD=Vts@3214 `
  -e DB_ENCRYPT=no `
  -e DB_TRUST_SERVER_CERTIFICATE=yes `
  --restart always `
  --name ai-workplace-detector `
  ai-workplace-detector

# View logs
docker logs -f ai-workplace-detector

# Stop the container
docker stop ai-workplace-detector
docker rm ai-workplace-detector
```

### Option 3: Using .env File

Create a `.env` file in the project directory:

```powershell
# Copy the template
Copy-Item .env.docker -Destination .env

# Edit the .env file with your values (optional if defaults work)
# Notepad .env

# Run with docker-compose (it will automatically use .env)
docker-compose up -d --build
```

Then uncomment the `env_file` section in `docker-compose.yml`:

```yaml
env_file:
  - .env
```

---

## Configuration

### Environment Variables

Edit the environment variables in `docker-compose.yml` or `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `BASE_URL` | `https://172.16.10.107:8080` | AI Detector API endpoint |
| `API_PASSWORD` | `Admin@123` | API authentication password |
| `FETCH_INTERVAL_SECONDS` | `300` | Polling interval (5 minutes) |
| `CONFIDENCE_MIN` | `0.88` | Minimum confidence threshold |
| `CONFIDENCE_MAX` | `1.0` | Maximum confidence threshold |
| `SQL_ENABLED` | `true` | Enable/disable SQL logging |
| `DB_DRIVER` | `ODBC Driver 18 for SQL Server` | ODBC driver name |
| `DB_SERVER` | `172.16.32.23` | SQL Server hostname/IP |
| `DB_NAME` | `VMS_TEST_2025` | Database name |
| `DB_USER` | `Vaps` | Database username |
| `DB_PASSWORD` | `Vts@3214` | Database password |
| `DB_ENCRYPT` | `no` | Use encrypted connection |
| `DB_TRUST_SERVER_CERTIFICATE` | `yes` | Trust self-signed certificates |

---

## Useful Docker Commands

```powershell
# View running containers
docker ps

# View all containers (including stopped)
docker ps -a

# View container logs
docker logs ai-workplace-detector

# Follow logs in real-time
docker logs -f ai-workplace-detector

# Execute command in running container
docker exec -it ai-workplace-detector bash

# Get container info
docker inspect ai-workplace-detector

# Stop container
docker stop ai-workplace-detector

# Start container
docker start ai-workplace-detector

# Remove container and image
docker rm ai-workplace-detector
docker rmi ai-workplace-detector

# View Docker system resource usage
docker stats ai-workplace-detector

# View Docker Compose status
docker-compose ps

# Rebuild image and restart services
docker-compose up -d --build

# Clean up unused Docker resources
docker system prune
```

---

## Troubleshooting

### Issue: Container exits immediately
- Check logs: `docker logs ai-workplace-detector`
- Verify network connectivity to API and SQL Server
- Ensure all required environment variables are set correctly

### Issue: SQL Connection fails
- Verify `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` are correct
- Ensure SQL Server is running and accessible from the Docker host
- Check firewall rules allowing connection to SQL Server port (default: 1433)
- Verify the ODBC driver is installed in the container (it is, via Dockerfile)

### Issue: API Connection fails
- Verify `BASE_URL` and `API_PASSWORD` are correct
- Check network connectivity to the AI detector API
- Verify SSL/TLS settings (certificate validation is disabled in the app)

### Issue: Docker build fails
- Update Docker to the latest version
- Clear Docker cache: `docker builder prune`
- Check disk space availability
- Review error messages in build output

### View container network
```powershell
docker network inspect ai-workplace-network
```

---

## Docker Image Details

- **Base Image**: `python:3.12-slim` (Debian-based Linux)
- **Size**: ~800MB (includes ODBC driver)
- **Platforms**: Linux/AMD64

### Components Installed:
- Python 3.12
- ODBC runtime and development libraries
- Microsoft SQL Server ODBC Driver 18
- Python dependencies from `requirements.txt`

---

## Production Deployment Tips

1. **Use `.env` file instead of hardcoding secrets** in `docker-compose.yml`
2. **Enable restart policy**: Already set to `restart: always`
3. **Monitor logs**: Use Docker logging drivers or external log aggregation
4. **Resource limits**: Uncomment the `deploy` section in `docker-compose.yml`
5. **Health checks**: Consider adding health check probes
6. **Updates**: Rebuild image periodically to get latest security patches

---

## Example: Running Multiple Instances

If you need to run multiple detector instances (for different zones/APIs):

```yaml
services:
  ai-workplace-detector-1:
    build: .
    environment:
      - BASE_URL=https://172.16.10.107:8080
      - DB_NAME=VMS_TEST_2025
    restart: always

  ai-workplace-detector-2:
    build: .
    environment:
      - BASE_URL=https://172.16.10.108:8080
      - DB_NAME=VMS_TEST_2026
    restart: always
```

---

## Support

For issues or questions:
1. Check container logs: `docker logs -f ai-workplace-detector`
2. Verify network connectivity
3. Ensure all required services are running and accessible
4. Review Docker configuration files

---

**Last Updated**: July 2026

