# Digital Memory Timeline

A Django web app for recording, organizing, and visualizing personal life events on a private chronological timeline, with a mobile-friendly interface and installable PWA support.

## Features

- Email-based authentication with a custom user model
- Private timeline per user
- Event create, edit, view, and delete flows
- Partial date precision support: year, month, or exact day
- Event categories, moods, notes, and optional image uploads
- Search, filtering, sorting, and pagination for the timeline
- Dashboard with summary cards and local chart visualizations
- User account area with:
  - profile image upload
  - initials fallback avatar
  - account details editing
  - password change
  - permanent account deletion
- Mobile-first responsive layout
- Installable PWA behavior with:
  - web manifest
  - service worker
  - app icons
  - offline fallback page
  - cached app shell / read-only offline revisits

## Tech Stack

- Django
- MySQL
- Cloudinary + `django-cloudinary-storage` for uploaded media
- Pillow for image handling
- PyMySQL for MySQL connectivity
- `python-dotenv` for local environment loading

## Project Structure

- `digital_memory_timeline/`: project settings, URLs, config
- `timeline/`: app models, forms, views, tests, migrations
- `templates/`: shared, auth, timeline, and PWA templates
- `static/`: CSS, JavaScript, icons

## Requirements

- Python 3.13+
- MySQL database
- Cloudinary account for uploaded media

## Environment Variables

Create a `.env` file in the project root and set:

```env
MYSQL_DATABASE=digital_memory_timeline
MYSQL_USER=root
MYSQL_PASSWORD=your-password
MYSQL_HOST=localhost
MYSQL_PORT=3306
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
```

## Local Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Apply migrations:

```bash
python manage.py migrate
```

4. Create an admin account if needed:

```bash
python manage.py createsuperuser
```

5. Start the development server:

```bash
python manage.py runserver
```

6. Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

## PWA Notes

- The app includes a manifest and service worker.
- Static CSS/JS assets are refreshed via the network first to reduce stale UI cache issues during development.
- If the UI looks outdated after frontend changes, do a hard refresh once so the browser picks up the latest service worker and styles.

## Runtime Notes

- Environment variables are loaded automatically from `.env`.
- The app currently expects MySQL for database storage.
- Uploaded images use the configured Cloudinary-backed Django storage.
- Startup is fail-fast for missing required database/media configuration.

## Testing

The main test coverage lives in `timeline/tests.py`.

Run tests with:

```bash
python manage.py test
```

## Useful Commands

```bash
python manage.py migrate
python manage.py runserver
python manage.py test
python manage.py createsuperuser
```
