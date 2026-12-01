# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- View active announcements and manage announcements after signing in

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Run the application:

   ```
   uvicorn src.app:app --reload
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| GET    | `/activities/days`                                                | List days with scheduled activities                                  |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| POST   | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Remove a student from an activity                               |
| POST   | `/auth/login`                                                     | Sign in with a JSON body containing `username` and `password`       |
| GET    | `/auth/check-session`                                             | Check the current authenticated session                             |
| POST   | `/auth/logout`                                                    | Revoke the current session                                          |
| GET    | `/announcements`                                                  | List currently active announcements                                 |
| GET    | `/announcements/manage`                                           | List all announcements; requires a signed-in session                |
| POST   | `/announcements`                                                  | Create an announcement; requires a signed-in session                |
| PUT    | `/announcements/{id}`                                             | Replace an announcement; requires a signed-in session               |
| DELETE | `/announcements/{id}`                                             | Delete an announcement; requires a signed-in session                |

Announcement writes accept JSON with `message` (1–500 non-whitespace characters),
`expiration_date` (required, `YYYY-MM-DD`), and `start_date` (optional,
`YYYY-MM-DD` or `null`). Dates are inclusive UTC calendar dates; the start
date cannot be later than the expiration date. Scheduled and expired
announcements remain visible in the management dialog. A sample announcement
is seeded once during database initialization.

Login returns an HTTP-only session cookie, which the browser sends with
management requests. Sessions expire after 12 hours or on logout. The login API
now accepts credentials in JSON rather than query parameters, and session
checks require the cookie rather than a username. Existing API clients must
update accordingly. Activity registration endpoints still accept the existing
`teacher_username` parameter.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

Data is stored in MongoDB at `localhost:27017` and persists across restarts.
