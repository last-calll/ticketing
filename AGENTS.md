# Agent Instructions & Project Documentation

## Requirements

### Functional Requirements

Functional requirements define the specific behaviours, features, and actions the system must perform to support its users.

- **Telegram-Based Incident Reporting**: The system allows field drivers to quickly submit incident reports (such as vehicle breakdowns, accidents, or documentation issues) directly through a Telegram Bot interface.
- **Multimedia Data Capture**: The reporting interface is able to capture and transmit high-fidelity inputs from drivers, including text descriptions, voice notes, and photographic evidence of incidents.
- **Centralized Operator Dashboard**: The platform provides a web-based central dashboard for back-office coordinators to track, edit, manage, and monitor real-time incident tickets.
- **Ticket Status Management**: The system allows operators to transition ticket statuses through an established workflow (e.g., from “Open” to “In Progress” to “Resolved”).
- **Managerial Analytics**: The system features a dedicated manager dashboard that aggregates ticket history and displays Key Performance Indicators (KPIs), such as incident categories, total active issues, and monthly resolution trends.
- **AI-Driven Categorization & Summarization**: The system uses Large Language Models (LLMs) to automatically parse incoming driver reports, categorize the incident type, assign a priority level, and generate a clear English summary description.
- **Advanced Speech-to-Text (STT) Transcription**: The system transcribes driver voice messages into text, specifically filtering out background engine noise and supporting “code-switching” (when drivers mix multiple languages in a single sentence).
- **Retrieval-Augmented Generation (RAG) for Solutions**: For advanced enterprise tiers, the system performs deep reasoning to query historical incident data and specific logistics knowledge, automatically generating context-aware solutions and troubleshooting recommendations for active tickets.

### Non-Functional Requirements

Non-functional requirements specify the criteria used to judge the operation of the system, focusing on user experience, compliance, and infrastructure.

- **Usability and Accessibility**: The user interface is simple, intuitive, and accessible, catering specifically to an ageing workforce (drivers over 55) and users with limited digital literacy.
- **Data Privacy**: All driver data, media files, and operational logs are stored securely on servers physically located within the EU.
- **Deployment and Portability**: The backend ecosystem, including the API and database architectures, is fully containerized using Docker to ensure strict environment parity and scalable, consistent deployments across cloud providers.

---

## Technical Stack & Infrastructure

- **Backend Framework**: FastAPI (Python 3.14) running asynchronous endpoints with SQLAlchemy ORM.
- **Telegram Bot Framework**: `aiogram` (v3) running FSM (Finite State Machine) structures for interactive multi-step ticket creation.
- **Speech-to-Text Integration**: `gladiaio-sdk` client executing pre-recorded multi-lingual STT.
- **Embeddings & Vector Store**: `pgvector` extension inside PostgreSQL, LangChain integrations, and Mistral LLM for RAG parsing.
- **Frontend Framework**: React + Vite, Chart.js for data visualization, and HSL-tailored clean CSS styling.
- **File Storage**: Local MinIO container acting as a secure S3-compliant storage vault for multimedia ticket attachments and SOP documents.

---

## Architecture & Codebase Map

### 1. Backend (`backend/src/`)
- [main.py](file:///home/leonid/code/cloned/ticketing/backend/src/main.py): Sets up the FastAPI server, exposes ticket analytics, resolution workflows, staff configurations, an AI RAG generation proxy (`/tickets/ai-suggestion`), and proxies streaming downloads directly from S3. Also runs an asynchronous background polling task (`auto_assign_tickets`) that randomly assigns unclaimed open tickets to an Operator after a configurable timeout to ensure SLAs are met.
- [s3_utils.py](file:///home/leonid/code/cloned/ticketing/backend/src/s3_utils.py): Handles low-level S3 connection pooling, file uploads, and S3 bucket initialization.
- **Bot Engine (`backend/src/bot/`)**:
  - [main_bot.py](file:///home/leonid/code/cloned/ticketing/backend/src/bot/main_bot.py): Initiates the Telegram Bot instance and binds active routers.
  - [handlers.py](file:///home/leonid/code/cloned/ticketing/backend/src/bot/handlers.py): Defines state transitions (`TicketForm`) for ticket logging. Contains filters (like `F.text` and `F.voice`) to route incoming messages, handles S3 uploads for media/voice files, and queries database helpers.
  - [gladia_service.py](file:///home/leonid/code/cloned/ticketing/backend/src/bot/gladia_service.py): Wraps the Gladia Python SDK, executing pre-recorded STT requests. Raises errors on transcription failures and parses the output text.
  - [ai_service.py](file:///home/leonid/code/cloned/ticketing/backend/src/bot/ai_service.py): Handles LLM-driven incident classification, category recommendation, priority mapping, and English summary generation.
  - [rag_service.py](file:///home/leonid/code/cloned/ticketing/backend/src/bot/rag_service.py): Runs embedding similarity searches on uploaded SOP PDFs in `pgvector` to inject immediate troubleshooting steps.
  - [db_utils.py](file:///home/leonid/code/cloned/ticketing/backend/src/bot/db_utils.py): Provides database wrappers for driver records, attachments creation, and ticket status lookup.

### 2. Frontend (`frontend/src/`)
- [App.jsx](file:///home/leonid/code/cloned/ticketing/frontend/src/App.jsx): The single-page dashboard containing:
  - Real-time background polling (fetches `/tickets` every 5s) and displays browser alerts when new tickets are posted, refreshing all states dynamically.
  - Role toggling between `OPERATOR` and `MANAGER`.
  - Analytics visual charts (overall numbers, priority percentages, category bars) via ChartJS.
  - Attachment rendering drawer supporting image cards, video tags, audio player widgets, and secure download proxies.
  - Document manager in the Manager tab allowing SOP document uploads, deletes, and category assignments.

### 3. Database (`db/`)
- [seed.sql](file:///home/leonid/code/cloned/ticketing/db/seed.sql): Populates core reference lists including initial registered vehicles, categories, ticket priorities, languages, and statuses. The schema exclusively uses distinct `title`, `description` (both in English), and `original_message` (in the original language) fields.

---

## Critical System Workflows

### A. AI-Assisted Voice Reporting Flow
```mermaid
sequenceDiagram
    autonumber
    Driver->>Bot: Sends voice note (.ogg) in AI Mode
    Bot->>Telegram API: Downloads .ogg bytes
    Bot->>MinIO (S3): Uploads audio file (audio/ogg)
    Bot->>Gladia STT: Submits audio bytes for transcription
    Gladia STT->>Bot: Returns full transcript text
    Bot->>Mistral LLM: Analyzes transcript text (finds Title, Description, Category, Priority)
    Bot->>pgvector: Query similar SOP guidelines using embeddings
    pgvector->>Bot: Returns SOP context
    Bot->>Mistral LLM: Generates immediate action plan (AI suggestion)
    Bot->>Driver: Prompts preview details (Title, Category, Priority, SOP Instructions)
    Driver->>Bot: Clicks 'Confirm'
    Bot->>PostgreSQL: Creates ticket, assigns history log, links S3 audio attachment
    Dashboard->>Operator: Background poll detects new ticket ID -> triggers Browser alert & refreshes UI
```

### B. Operator Attachment Rendering
- Non-media files/documents render as a document card displaying the file name and providing a download button.
- Image files (`image/*`) render as clickable image cards opening in a new tab.
- Video files (`video/*`) render as inline video players with native controls.
- Audio files (`audio/*` or `.ogg`, `.mp3`, `.wav` extensions) render with browser-native audio players (`<audio>` tags) and download links.
- All files are securely streamed from S3 through the FastAPI backend proxy endpoint `/tickets/attachments/{id}/download`.
