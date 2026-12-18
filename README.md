# College Event and Registration Management Platform with CI/CD Automation

## Problem statement
Many colleges manage events through Google Forms, spreadsheets, WhatsApp groups and manual registration. This causes duplicate registrations, difficulty tracking participants and delayed communication. This platform centralises event creation, registration, participant management and tracking, and uses DevOps practices to automate testing and deployment.

## Objectives
| Problem | Solution |
|---|---|
| Duplicate registrations | Unique USN and email per event |
| Tracking participants | Participant list, attendance, CSV export |
| Delayed updates | Announcements on the dashboard |
| Manual releases | GitHub Actions pipeline |

## Stack
Flask, SQLite, HTML/JavaScript, pytest, Docker, Docker Compose, GitHub Actions, GitHub Container Registry

## Pipeline
```mermaid
flowchart LR
A[Git push] --> B[Run tests] --> C[Build image] --> D[Health check] --> E[Push to GHCR] --> F[Deploy hook]
```

## Run with Docker
    docker compose up --build
Open http://localhost:5000. Demo admin key: `admin123` (change it with the ADMIN_KEY variable).

## Run without Docker
    pip install -r requirements.txt
    python app.py
    pytest -v

## Set up CI/CD
    git init -b main
    git add .
    git commit -m "Initial commit"
    git remote add origin <your-repo-url>
    git push -u origin main
The Actions tab shows the pipeline. To deploy, create a web service on a host that offers a deploy hook (such as Render), connect it to your repo or image, turn off its auto-deploy, and save the hook as the repository secret `DEPLOY_HOOK_URL`. Without it, the deploy step is skipped.

## Limitations and future scope
Single shared admin key, no student login, no email notifications. SQLite data is lost on hosts without persistent storage. Future: role-based login, email alerts, PostgreSQL, monitoring.
