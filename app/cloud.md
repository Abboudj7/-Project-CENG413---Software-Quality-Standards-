## Deployment Overview
ceng413-python-app runs as a containerized Python web service built from Dockerfile and deployed on VibeHub from the main branch.

## Runtime & Services
- *Web Application:* Flask application served in a container on port 8080 as a non-root user.
- *Database:* PostgreSQL connected via environment configuration (DATABASE_URL).
- *CI/CD & Security:* Source checkout, security checks, container image build, and release deployment run through the platform pipeline.

## Verification
1. Confirm the release and web service are healthy and running.
2. Check /healthz to verify the application is running, and /readyz to verify the database connection.
3. Test key pages in the browser and confirm data persists across reloads.
