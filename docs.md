
# Automated Book Generation System

This workspace contains a small FastAPI application for the trial task. The implementation keeps the system deliberately simple:

- FastAPI for the API layer
- Google Gemini via `google-generativeai` for text generation
- Supabase PostgreSQL for storage
- Plain HTML, CSS, and JavaScript for the frontend
- CSV or Excel upload via `pandas`
- SMTP email notifications for the main workflow events

## What the app does

The workflow is split into three stages:

1. Outline generation
2. Chapter generation with previous-chapter summary chaining
3. Final compilation into `final_book.txt`

The API supports the requested human-in-the-loop decisions with the simple states `yes`, `no`, and `no_notes_needed`.

When a stage needs human input, the response now includes `status: review_required`, `needs_user_action: true`, and a stage-specific `workflow_status` such as `waiting_notes` or `paused`.

The frontend exposes an explicit editor decision selector so the user can choose whether the current step should continue automatically or pause for review.

## Files

- `main.py` - FastAPI routes and request flow
- `db.py` - SQLAlchemy session and database bootstrap
- `models.py` - The three database tables
- `services/gemini_client.py` - Reusable Gemini text helper
- `services/outline_service.py` - Outline prompt and generation
- `services/chapter_service.py` - Chapter prompt, generation, and summary parsing
- `services/compile_service.py` - Final book assembly
- `services/email_service.py` - Plain SMTP notifications
- `services/file_handler.py` - CSV/Excel reading with pandas
- `frontend/index.html` - Minimal UI
- `frontend/script.js` - Fetch calls for the API
- `frontend/style.css` - Basic styling
- `supabase_schema.sql` - Supabase table definitions
- `.env` - Local environment values

## Environment variables

Set these values in `.env`:

- `SUPABASE_DATABASE_URL`
- `GEMINI_API_KEY`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_FROM`
- `SMTP_TO`
- `SMTP_USE_TLS`

## Run

1. Create a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Fill in `.env` using `.env.example`.
4. Apply `supabase_schema.sql` in Supabase.
5. Start the API with `uvicorn main:app --reload`.
6. Open `http://127.0.0.1:8000/` for the frontend.

## Notes

The implementation is intentionally small and interview-friendly. It avoids orchestration tools, background queues, and extra tables so the control flow stays easy to explain.

