# Timed Task Manager
A full-stack web application built with **Python**, **Flask**, and **MySQL** for managing personal tasks with live countdown timers, automatic status tracking, sound notifications, multi-user authentication, and bilingual (English/Arabic) support.
---
## Features
- **User Authentication & Isolation:** Register, login, and logout with hashed passwords (`pbkdf2:sha256`). Each user can only view, edit, complete, and delete their own tasks.
- **Flexible Deadlines:** Add tasks using either a relative duration (**minutes, hours, or days**) or a specific **date & time** (`datetime-local`).
- **Automatic 3-Section Task Tracking:**
  1. **In Progress:** Displays active tasks with a live `HH:MM:SS` (or days + time) countdown timer.
  2. **Succeeded:** Tasks marked as **Done** before the deadline are recorded as succeeded along with their completion timestamp.
  3. **Time Expired:** Tasks whose countdown reaches zero automatically move here, with an option to **Extend Time** and bring them back into progress.
- **Built-In Sound Effects (Web Audio API):** Three distinct browser-generated sounds (no external `.mp3` files required) for adding a task, completing a task before time runs out, and when a task expires—plus a mute/unmute toggle.
- **Black & White Theme (Dark / Light Mode):** High-contrast monochrome UI with a persistent Dark/Light toggle across all pages.
- **Bilingual Interface (English & Arabic):** Instant switching between **English (LTR)** and **Arabic (RTL)** saved in browser cookies.
- **Auto-Initializing Database:** Automatically creates the database and tables (`users` and `tasks`) on first run.
---
## Tech Stack
- **Backend:** Python, Flask, PyMySQL, Werkzeug Security
- **Frontend:** HTML5, CSS3, Bootstrap 5 (LTR & RTL), JavaScript (Web Audio API & Live Countdown)
- **Database:** MySQL / MariaDB (`InnoDB`, `utf8mb4`)
- **Production Server:** Gunicorn (for cloud deployment)
---
## Project Structure
```text
task_project/
├── app.py                  # Flask server, routes, auth, i18n, and auto DB init
├── database.sql            # Standalone MySQL schema (users & tasks tables)
├── requirements.txt        # Python dependencies (flask, pymysql, gunicorn)
├── Procfile                # Process file for cloud deployment (Railway)
├── static/
│   └── style.css           # Monochrome Black & White theme (Dark/Light mode)
└── templates/
    ├── index.html          # Main dashboard (stats, add form, 3 task tables, JS)
    ├── edit.html           # Edit task & extend deadline page
    ├── login.html          # User login page
    └── register.html       # User registration page
```
---
## Database Schema
The application uses two related tables in MySQL (`task_manager_db`) with a **One-to-Many** relationship (`users.id` -> `tasks.user_id`) and `ON DELETE CASCADE`:
- **`users`**: `id`, `username` (unique), `password_hash`, `created_at`
- **`tasks`**: `id`, `user_id` (FK), `title`, `details`, `priority`, `status`, `deadline`, `completed_at`, `created_at`
---
## Local Setup (XAMPP)
1. **Clone the repository:**
   ```bash
   git clone https://github.com/<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Start MySQL:**
   Open **XAMPP Control Panel** and start **Apache** and **MySQL** (default port `3306`, user `root`, empty password).
4. **Run the application:**
   ```bash
   python app.py
   ```
5. **Open in your browser:**
   Visit `http://127.0.0.1:5000`. The database and tables will be created automatically, and you will be redirected to `/login` to register your first account.
---
## Cloud Deployment (Railway)
This project is pre-configured for **Railway**:
1. Push the repository to GitHub (ensure `app.py`, `requirements.txt`, and `Procfile` are in the root directory).
2. Create a new project on [Railway](https://railway.com) and deploy from your GitHub repo.
3. Add a **MySQL** database service in the same Railway project.
4. In your Flask service's **Variables** tab, link `MYSQL_URL` (`${{MySQL.MYSQL_URL}}`) and add a random `SECRET_KEY`.
5. Generate a public domain under **Settings -> Networking**.
---
## Team & Supervision
**Supervised by:** Dr. Mariam Samy
| Team Member(s) | Role |
| :--- | :--- |
| **Adham Tarek Abdelmoaty** | Website Backend & Frontend Development |
| **Samir Ashraf Samir** | Database Design & SQL Development |
| **Mohamed Araby Nagah** | Project Concept & Planning |
| **Hamdy Ahmed Abdullah & Mohamed Aedy** | UI/UX Design |
| **Ziad Yasser Mohamed Abdullah & Abdelrahman Mohamed Hussein** | Testing & Quality Assurance | 

# Test The Website Your Self
https://web-production-86fc9b45.up.railway.app/login
