# AWS Lightsail Docker Compose Deployment Guide

This project deploys cleanly to an AWS Lightsail Linux instance with Docker Compose.

## 1. Create the instance

1. In AWS Lightsail, create an Ubuntu instance.
2. Choose a size with enough memory for Chromium/Playwright and PostgreSQL.
3. Add a static IP.
4. Open inbound TCP port `80` or `8000` in the Lightsail firewall. For production, put Nginx/Caddy in front of the app and terminate TLS.

## 2. Install Docker

SSH into the instance:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
newgrp docker
docker compose version
```

## 3. Copy the project

```bash
git clone <your-repository-url> job-agent
cd job-agent
cp .env.example .env
```

Edit `.env`:

- Set a strong `POSTGRES_PASSWORD`.
- Set `OPENAI_API_KEY`.
- Confirm `TARGET_TITLES` and `ENABLED_SOURCES`.
- Add real `COMPANY_CAREER_URLS` if you want first-party career pages searched.

Replace `master_resume.md` with your real master resume.

## 4. Build and start

```bash
docker compose up --build -d
docker compose logs -f app
```

The dashboard is available at:

```text
http://<lightsail-static-ip>:8000/dashboard
```

## 5. Operations

Run an ingestion manually:

```bash
curl -X POST http://localhost:8000/api/ingest
```

Check health:

```bash
curl http://localhost:8000/api/health
```

Back up PostgreSQL:

```bash
docker compose exec db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > backup.sql
```

Upgrade after pulling code:

```bash
git pull
docker compose up --build -d
```

## 6. Production hardening checklist

- Put the FastAPI app behind HTTPS using Nginx, Caddy, or an AWS load balancer.
- Restrict dashboard access with a VPN, reverse-proxy basic auth, or an identity-aware proxy.
- Rotate the OpenAI API key regularly.
- Monitor `docker compose logs app` for scraper failures caused by job board markup changes.
- Keep `master_resume.md` private and do not commit a real resume to a public repository.
- Review each tailored resume before applying; the system never submits applications automatically.
