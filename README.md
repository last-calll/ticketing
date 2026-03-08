# Ticketing System

This monorepo contains a **FastAPI** backend and a **React + Vite** frontend. Use Docker Compose to run both services in a unified development environment.

## 1. Prerequisites

You must have **Docker** and **Docker Compose** installed on your machine.

- **Install Docker:** [https://docs.docker.com/get-docker/](https://docs.docker.com/get-docker/)
- **Install Docker Compose:** [https://docs.docker.com/compose/install/](https://docs.docker.com/compose/install/)

## 2. Running the Project

From the project root directory, run the following command to build the images and start the containers:

```bash
docker compose up -d --build
```

Once the build is complete and the containers are running:

- **Frontend:** [http://localhost:5173](http://localhost:5173)
- **Backend API:** [http://localhost:8000](http://localhost:8000)
- **Interactive API Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
 
## 3. Database Management
### Initial Setup (Seeding)
Run this to create categories and the initial admin user:

```bash
docker compose exec backend python -m src.seed
```
### Accessing the Database (pgAdmin)
1. Open pgAdmin, right-click Servers > Register > Server...
2. General Tab: put any name.
3. Connection Tab:
    - **Host:** db
    - **Port:** 5432
    - **Database:** ticketing_db
    - **Username:** user
    - **Password:** password
5. Click Save.

## 4. Development Workflow

### Hot Reloading

Both services use **Bind Mounts**. Changes made to your local source code in the `./backend` or `./frontend` folders will automatically sync and trigger a reload inside the running containers.

### Common Commands

| Action                    | Command                                              |
|---------------------------|------------------------------------------------------|
| **Stop** all services     | `docker compose down`                                |
| **View Logs**             | `docker compose logs -f`                             |
| **Restart** services      | `docker compose restart`                             |
| **Install npm package**   | `docker compose exec frontend npm install <package>` |
| **Add Python dependency** | `docker compose exec backend uv add <package>`       |

### Troubleshooting

If you encounter dependency issues or want to clear the environment completely, remove the volumes and rebuild:

```bash
docker compose down -v
docker compose up -d --build
```
