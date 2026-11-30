Django REST Framework backend for **LearnOnline**, an online course and quiz platform.
Instructors publish courses made of lessons and quizzes. Students enroll, work through
lessons, take quizzes, and track their progress.

The React frontend lives in a separate repository: `learnonline-frontend`.

## Tech stack

- Python, Django, Django REST Framework
- djangorestframework-simplejwt (JWT login)
- django-cors-headers
- SQLite for local development

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv env
env\Scripts\activate          # Windows
source env/bin/activate       # Mac / Linux

# 2. Install packages
pip install -r requirements.txt

# 3. Create your settings file, then open .env and set DJANGO_SECRET_KEY
copy .env.example .env        # Windows
cp .env.example .env          # Mac / Linux

# 4. Create the database tables
python manage.py migrate

# 5. Create the Student and Teacher roles, and load sample data
python manage.py setup_roles
python manage.py seed_demo

# 6. Create your own admin account
python manage.py createsuperuser

# 7. Start the server
python manage.py runserver
```

The API runs at `http://127.0.0.1:8000/api/` and the admin panel at
`http://127.0.0.1:8000/admin/`.

To generate a secret key for `.env`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## Roles

| Role | How they get it | What they can do |
|---|---|---|
| **Admin** | `createsuperuser` | Manage everything in the admin panel |
| **Teacher** | Created by an Admin: tick "Staff status" and add to the Teacher group | In the admin panel: create and edit their own courses, lessons, quizzes and questions; view enrolled students and quiz scores for their own courses |
| **Student** | Registers through the API | Enroll in courses, open lessons, mark lessons complete, take quizzes, view their dashboard |

## Demo accounts

Created by `python manage.py seed_demo`. Password for both: `demo12345`.
These are for demonstration only. Change or delete them before the site goes public.

| Username | Role |
|---|---|
| `demo_teacher` | Teacher (log in at `/admin/`) |
| `demo_student` | Student |

## API reference

All addresses start with `/api/`. Endpoints marked **Student** need a header
`Authorization: Bearer <access token>` from a user in the Student group.

### Authentication

| Method | Address | Body | Returns |
|---|---|---|---|
| POST | `/auth/register/` | `username`, `email`, `password`, optional `first_name`, `last_name` | The new user's details |
| POST | `/auth/login/` | `username`, `password` | `access` and `refresh` tokens |
| POST | `/auth/refresh/` | `refresh` | A new `access` token |

### Courses (public)

| Method | Address | Returns |
|---|---|---|
| GET | `/courses/` | All published courses |
| GET | `/courses/<id>/` | One course with its lesson titles |

### Learning (Student)

| Method | Address | Description |
|---|---|---|
| POST | `/courses/<id>/enroll/` | Enroll in a course |
| GET | `/my-courses/` | Enrolled courses with lessons completed |
| GET | `/courses/<id>/learn/` | Full lessons for an enrolled course, with completion status |
| POST | `/courses/<id>/lessons/<lesson_id>/complete/` | Mark a lesson complete |
| DELETE | `/courses/<id>/lessons/<lesson_id>/complete/` | Undo completion |

### Quizzes (Student)

| Method | Address | Description |
|---|---|---|
| GET | `/courses/<id>/lessons/<lesson_id>/quiz/` | The lesson's quiz. Correct answers are never included. |
| POST | `/courses/<id>/lessons/<lesson_id>/quiz/submit/` | Submit answers, get the score |
| GET | `/my-attempts/` | The student's quiz results |

Submit body, where keys are question ids and values are chosen choice ids:

```json
{ "answers": { "1": 3, "2": 7 } }
```

Response:

```json
{ "score": 2, "total": 2 }
```

The API also has endpoints for a course-wide final quiz
(`/courses/<id>/quiz/` and `/courses/<id>/quiz/submit/`, unlocked after every
lesson is complete). The current frontend does not use them yet.