# AutoRAG – Self-Service Custom AI Chatbot 
AutoRAG is a self-service SaaS platform that enables businesses to create custom AI-powered chatbots using their own documents and websites.

## Tech Stack

- **Backend:** Django, Django REST Framework
- **Database:** PostgreSQL with pgvector
- **AI/ML:** LangChain, OpenAI API
- **Frontend:** JavaScript, HTML, CSS
- **DevOps:** Docker, GitHub Actions

## Prerequisites

Before running this project, make sure you have the following installed:

- Python 3.10 or higher
- PostgreSQL 12 or higher
- Git

## Database Setup

1. Create PostgreSQL database:
```bash
createdb autorag_db
```

2. Create `.env` file in project root and add:
```
SECRET_KEY=your-generated-secret-key
DB_NAME=autorag_db
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
```

3. Run migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

## Environment Variables

Copy `.env.example` to `.env` and configure the following variables:

- `SECRET_KEY` - Django secret key (generate using `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
- `DB_NAME` - PostgreSQL database name (default: autorag_db)
- `DB_USER` - PostgreSQL username (default: postgres)
- `DB_PASSWORD` - PostgreSQL password
- `DB_HOST` - Database host (default: localhost)
- `DB_PORT` - Database port (default: 5432)

**Note:** Never commit `.env` file to Git. Use `.env.example` as a template.

## How to Run

1. Apply database migrations:
```bash
python manage.py migrate
```

2. Create a superuser (admin account):
```bash
python manage.py createsuperuser
```

3. Start the development server:
```bash
python manage.py runserver
```

4. Access the application:
- Main site: http://127.0.0.1:8000
- Admin panel: http://127.0.0.1:8000/admin