# Ticketing System

[![License: MIT](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.14-3776AB.svg?logo=python&logoColor=white)](https://www.python.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-3776AB.svg?logo=docker&logoColor=white)](https://www.docker.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.2-61DAFB.svg?logo=react&logoColor=white)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-7.3-9135FF.svg?logo=vite&logoColor=white)](https://vite.dev)
[![Telegram](https://img.shields.io/badge/Telegram_Bot-aiogram_3.27-26A5E4.svg?logo=telegram&logoColor=white)](https://aiogram.dev)
[![Gladia STT](https://img.shields.io/badge/Gladia_STT-v2-6C5CE7.svg)](https://gladia.io)
[![pgvector](https://img.shields.io/badge/pgvector-0.8-4169E1.svg?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![rustfs](https://img.shields.io/badge/rustfs-1.0-0196D0.svg?logo=rustfs&logoColor=white)](https://rustfs.com)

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

## 3. S3 Object Storage Setup

### S3 Settings

1. **Configure Admin Credentials**: Ensure `RUSTFS_ACCESS_KEY` and `RUSTFS_SECRET_KEY` are defined in your `.env` file. These serve as your dashboard login username and password.
2. **Start the Service**: Launch the `s3` container via `docker compose up -d s3` (or start the entire stack).
3. **Access the Console**: Navigate to <http://localhost:9001> and log in using the `RUSTFS_ACCESS_KEY` as the username and `RUSTFS_SECRET_KEY` as the password.
4. **Generate Application Access Keys**:
   1. In the left-hand sidebar, navigate to **Access Keys** and click **Add access key**.
   2. Provide a descriptive name (both *Access key* and *Name*) (e.g., `last_call_dev`).
   3. **Important**: Copy the generated Access Key and Secret Key immediately, as they are only displayed once.
   4. Map these values to `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in your `.env` file.
5. **Initialize the Storage Bucket**:
   1. In the left-hand sidebar, select **Browser** and click **Create bucket**.
   2. Enter a bucket name (e.g., `last-call-dev-media`).
   3. Check the **Version** and **Bucket quota** (e.g., 20 GB) checkboxes.
   4. Update the `AWS_S3_BUCKET` variable in your `.env` file with this name.
6. **Verify Configuration**: Ensure all environment variables in `.env` match the keys and bucket name you just created.
7. **Apply Changes**: Run `docker compose restart` to ensure the backend and bot services pick up the new credentials.

**Note**: If you tear down the environment using `docker compose down -v`, the S3 volumes will be deleted, and you will need to repeat this setup process.

### Verifying S3 Connection

After configuring the `.env` file and creating the bucket/keys in the UI, you can verify the connection by running:

```bash
docker compose run --rm s3-checker
```

After this, a file `connection_test.txt` should be created inside the bucket.

## 4. Accessing the Database (pgAdmin)

1. Open pgAdmin, right-click Servers > Register > Server...
2. General Tab: put any name.
3. Connection Tab:
    - **Host:** db
    - **Port:** 5432
    - **Database:** ticketing_db
    - **Username:** user
    - **Password:** password
4. Click Save.

## 5. Development Workflow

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
