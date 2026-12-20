import os
import ssl
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, make_response, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)
app.secret_key = os.environ.get("SECRET_KEY") or "change-this-to-a-random-secret-key"

IS_RAILWAY = bool(os.environ.get("MYSQLHOST"))
IS_WASMER = bool(os.environ.get("DB_HOST"))
IS_CLOUD_DB = IS_RAILWAY or IS_WASMER

DB_NAME = os.environ.get("MYSQLDATABASE") or os.environ.get("DB_NAME") or "task_manager_db"

DB_CONFIG = {
    "host": os.environ.get("MYSQLHOST") or os.environ.get("DB_HOST") or "localhost",
    "port": int(os.environ.get("MYSQLPORT") or os.environ.get("DB_PORT") or 3306),
    "user": os.environ.get("MYSQLUSER") or os.environ.get("DB_USERNAME") or "root",
    "password": os.environ.get("MYSQLPASSWORD") or os.environ.get("DB_PASSWORD") or "",
    "charset": "utf8mb4",
    "connect_timeout": 10,
}

_db_initialized = False


class DBConn:
    """Allows conn.cursor(dictionary=True) calls to work with PyMySQL."""
    def __init__(self, conn):
        self._conn = conn

    def cursor(self, dictionary=False):
        cursor_cls = pymysql.cursors.DictCursor if dictionary else pymysql.cursors.Cursor
        return self._conn.cursor(cursor_cls)

    def commit(self):
        return self._conn.commit()

    def close(self):
        return self._conn.close()


def _connect_raw(database=None):
    kwargs = dict(DB_CONFIG)
    if database:
        kwargs["database"] = database
    if IS_WASMER:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        kwargs["ssl"] = ctx
    return DBConn(pymysql.connect(**kwargs))


def init_db():
    global _db_initialized
    if IS_CLOUD_DB:
        conn = _connect_raw(database=DB_NAME)
        cursor = conn.cursor()
    else:
        conn = _connect_raw()
        cursor = conn.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cursor.execute(f"USE `{DB_NAME}`")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(80) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NULL,
            title VARCHAR(150) NOT NULL,
            details TEXT,
            priority VARCHAR(20) DEFAULT 'متوسطة',
            status VARCHAR(30) DEFAULT 'قيد التنفيذ',
            deadline DATETIME NULL,
            completed_at DATETIME NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_tasks_user_id (user_id),
            CONSTRAINT fk_tasks_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """
    )

    cursor.execute("SHOW COLUMNS FROM tasks LIKE 'user_id'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE tasks ADD COLUMN user_id INT NULL AFTER id")
        cursor.execute("ALTER TABLE tasks ADD INDEX idx_tasks_user_id (user_id)")

    conn.commit()
    cursor.close()
    conn.close()
    _db_initialized = True


def get_db_connection():
    if not _db_initialized:
        init_db()
    return _connect_raw(database=DB_NAME)


TRANSLATIONS = {
    "ar": {
        "dir": "rtl",
        "page_title": "نظام إدارة المهام بالوقت",
        "edit_page_title": "تعديل المهمة",
        "login_title": "تسجيل الدخول",
        "register_title": "إنشاء حساب جديد",
        "brand": "نظام إدارة المهام",
        "lang_switch_label": "English",
        "lang_switch_code": "en",
        "theme_light": "☀️ وضع فاتح",
        "theme_dark": "🌙 وضع داكن",
        "sound_on": "🔊 الصوت: شغال",
        "sound_off": "🔇 الصوت: مكتوم",
        "logout_btn": "تسجيل الخروج",
        "login_heading": "تسجيل الدخول",
        "register_heading": "إنشاء حساب جديد",
        "username_label": "اسم المستخدم",
        "username_placeholder": "اكتب اسم المستخدم",
        "password_label": "كلمة المرور",
        "password_placeholder": "اكتب كلمة المرور",
        "confirm_password_label": "تأكيد كلمة المرور",
        "confirm_password_placeholder": "أعد كتابة كلمة المرور",
        "login_btn": "دخول",
        "register_btn": "إنشاء الحساب",
        "no_account": "معندكش حساب؟",
        "create_account_link": "اعمل حساب جديد",
        "have_account": "عندك حساب بالفعل؟",
        "login_link": "سجّل دخول",
        "err_fill_fields": "من فضلك املأ كل الخانات المطلوبة.",
        "err_username_short": "اسم المستخدم لازم يكون 3 حروف على الأقل.",
        "err_password_short": "كلمة المرور لازم تكون 4 حروف على الأقل.",
        "err_password_mismatch": "كلمة المرور وتأكيدها مش متطابقين.",
        "err_username_taken": "اسم المستخدم ده موجود بالفعل، اختار اسم تاني.",
        "err_invalid_login": "اسم المستخدم أو كلمة المرور غير صحيحة.",
        "total_tasks": "إجمالي المهام",
        "in_progress": "قيد التنفيذ",
        "succeeded": "نجح",
        "expired": "انتهى الوقت",
        "add_new_task": "إضافة مهمة جديدة",
        "by_duration": "بالمدة",
        "by_date": "بتاريخ ووقت محدد",
        "title_placeholder": "عنوان المهمة (مطلوب)",
        "details_placeholder": "تفاصيل إضافية (اختياري)",
        "duration_placeholder": "المدة",
        "minutes": "دقيقة",
        "hours": "ساعة",
        "days": "يوم",
        "add_btn": "إضافة",
        "pending_section": "مهام قيد التنفيذ",
        "success_section": "المهام الناجحة - خلصت قبل الوقت",
        "expired_section": "المهام التي انتهى وقتها",
        "col_task": "المهمة",
        "col_priority": "الأولوية",
        "col_remaining": "الوقت المتبقي",
        "col_actions": "إجراءات",
        "col_result": "النتيجة",
        "col_completed_at": "وقت الإنجاز",
        "col_delete": "حذف",
        "col_status": "الحالة",
        "col_deadline_was": "كان آخر موعد",
        "calculating": "جاري الحساب...",
        "ends_at": "ينتهي:",
        "no_deadline": "بدون وقت",
        "times_up": "انتهى الوقت!",
        "day_word": "يوم و",
        "done_btn": "تمت",
        "edit_btn": "تعديل",
        "extend_btn": "تمديد الوقت",
        "delete_btn": "حذف",
        "confirm_delete": "متأكد إنك عايز تحذف المهمة دي؟",
        "empty_pending": "مفيش مهام قيد التنفيذ حالياً.",
        "empty_success": "لسه مفيش مهام خلصت قبل الوقت.",
        "empty_expired": "ممتاز! مفيش مهام انتهى وقتها.",
        "edit_heading": "تعديل المهمة",
        "label_title": "عنوان المهمة",
        "label_details": "التفاصيل",
        "change_time_heading": "تغيير وقت المهمة",
        "new_duration_label": "ضبط مدة جديدة من دلوقتي (اختياري)",
        "new_duration_placeholder": "مثلاً: 15",
        "specific_date_label": "أو اختيار تاريخ ووقت محدد (Deadline)",
        "time_note": "ملاحظة: لو كتبت مدة جديدة فوق، هيبدأ العداد من دلوقتي بالمدة الجديدة.",
        "label_priority": "الأولوية",
        "label_status": "الحالة",
        "save_btn": "حفظ التعديل",
        "back_btn": "رجوع",
        "priorities": {
            "عالية": "عالية",
            "متوسطة": "متوسطة",
            "منخفضة": "منخفضة"
        },
        "statuses": {
            "قيد التنفيذ": "قيد التنفيذ",
            "نجح": "نجح",
            "انتهى الوقت": "انتهى الوقت"
        }
    },
    "en": {
        "dir": "ltr",
        "page_title": "Timed Task Manager",
        "edit_page_title": "Edit Task",
        "login_title": "Login",
        "register_title": "Register",
        "brand": "Task Manager",
        "lang_switch_label": "عربي",
        "lang_switch_code": "ar",
        "theme_light": "☀️ Light",
        "theme_dark": "🌙 Dark",
        "sound_on": "🔊 Sound: ON",
        "sound_off": "🔇 Sound: OFF",
        "logout_btn": "Logout",
        "login_heading": "Sign In",
        "register_heading": "Create Account",
        "username_label": "Username",
        "username_placeholder": "Enter username",
        "password_label": "Password",
        "password_placeholder": "Enter password",
        "confirm_password_label": "Confirm Password",
        "confirm_password_placeholder": "Re-enter password",
        "login_btn": "Login",
        "register_btn": "Register",
        "no_account": "Don't have an account?",
        "create_account_link": "Create one",
        "have_account": "Already have an account?",
        "login_link": "Sign in",
        "err_fill_fields": "Please fill in all required fields.",
        "err_username_short": "Username must be at least 3 characters.",
        "err_password_short": "Password must be at least 4 characters.",
        "err_password_mismatch": "Passwords do not match.",
        "err_username_taken": "This username is already taken.",
        "err_invalid_login": "Invalid username or password.",
        "total_tasks": "Total Tasks",
        "in_progress": "In Progress",
        "succeeded": "Succeeded",
        "expired": "Time Expired",
        "add_new_task": "Add New Task",
        "by_duration": "By Duration",
        "by_date": "Specific Date & Time",
        "title_placeholder": "Task title (required)",
        "details_placeholder": "Extra details (optional)",
        "duration_placeholder": "Duration",
        "minutes": "Minutes",
        "hours": "Hours",
        "days": "Days",
        "add_btn": "Add",
        "pending_section": "Tasks In Progress",
        "success_section": "Completed Before Deadline",
        "expired_section": "Expired Tasks",
        "col_task": "Task",
        "col_priority": "Priority",
        "col_remaining": "Time Left",
        "col_actions": "Actions",
        "col_result": "Result",
        "col_completed_at": "Completed At",
        "col_delete": "Delete",
        "col_status": "Status",
        "col_deadline_was": "Deadline Was",
        "calculating": "Calculating...",
        "ends_at": "Ends:",
        "no_deadline": "No time limit",
        "times_up": "Time expired!",
        "day_word": "d ",
        "done_btn": "Done",
        "edit_btn": "Edit",
        "extend_btn": "Extend Time",
        "delete_btn": "Delete",
        "confirm_delete": "Are you sure you want to delete this task?",
        "empty_pending": "No tasks in progress right now.",
        "empty_success": "No tasks completed before the deadline yet.",
        "empty_expired": "Great! No expired tasks.",
        "edit_heading": "Edit Task",
        "label_title": "Task Title",
        "label_details": "Details",
        "change_time_heading": "Change Task Time",
        "new_duration_label": "Set a new duration from now (optional)",
        "new_duration_placeholder": "e.g. 15",
        "specific_date_label": "Or choose a specific date & time (Deadline)",
        "time_note": "Note: If you enter a new duration above, the timer will restart from now.",
        "label_priority": "Priority",
        "label_status": "Status",
        "save_btn": "Save Changes",
        "back_btn": "Back",
        "priorities": {
            "عالية": "High",
            "متوسطة": "Medium",
            "منخفضة": "Low"
        },
        "statuses": {
            "قيد التنفيذ": "In Progress",
            "نجح": "Succeeded",
            "انتهى الوقت": "Time Expired"
        }
    }
}


def get_current_lang():
    lang = request.cookies.get("lang", "ar")
    return lang if lang in TRANSLATIONS else "ar"


@app.context_processor
def inject_globals():
    lang = get_current_lang()
    return {
        "lang": lang,
        "t": TRANSLATIONS[lang],
        "current_user": session.get("username"),
    }


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/health")
def health():
    info = {
        "cloud_db": IS_CLOUD_DB,
        "db_host": DB_CONFIG["host"],
        "db_port": DB_CONFIG["port"],
        "db_name": DB_NAME,
        "has_db_password": bool(DB_CONFIG["password"]),
        "templates_found": sorted(os.listdir(app.template_folder)) if os.path.isdir(app.template_folder) else [],
    }
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        conn.close()
        info["db_ok"] = True
    except Exception as e:
        info["db_ok"] = False
        info["error"] = f"{type(e).__name__}: {e}"
    return jsonify(info)


@app.route("/set-lang/<lang>")
def set_lang(lang):
    if lang not in TRANSLATIONS:
        lang = "ar"
    response = make_response(redirect(request.referrer or url_for("index")))
    response.set_cookie("lang", lang, max_age=60 * 60 * 24 * 365)
    return response


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("index"))

    error = None
    t = TRANSLATIONS[get_current_lang()]

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not password or not confirm_password:
            error = t["err_fill_fields"]
        elif len(username) < 3:
            error = t["err_username_short"]
        elif len(password) < 4:
            error = t["err_password_short"]
        elif password != confirm_password:
            error = t["err_password_mismatch"]
        else:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                error = t["err_username_taken"]
            else:
                password_hash = generate_password_hash(password, method="pbkdf2:sha256")
                cursor.execute(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, password_hash),
                )
                conn.commit()
                session["user_id"] = cursor.lastrowid
                session["username"] = username
                cursor.close()
                conn.close()
                return redirect(url_for("index"))

            cursor.close()
            conn.close()

    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    error = None
    t = TRANSLATIONS[get_current_lang()]

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            error = t["err_fill_fields"]
        else:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
            cursor.close()
            conn.close()

            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                return redirect(url_for("index"))
            else:
                error = t["err_invalid_login"]

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


def check_expired_tasks(cursor, conn, user_id):
    now = datetime.now()
    cursor.execute(
        """
        UPDATE tasks
        SET status = 'انتهى الوقت'
        WHERE user_id = %s
          AND status = 'قيد التنفيذ'
          AND deadline IS NOT NULL
          AND deadline <= %s
        """,
        (user_id, now),
    )
    conn.commit()


@app.route("/")
@login_required
def index():
    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    check_expired_tasks(cursor, conn, user_id)

    cursor.execute(
        "SELECT * FROM tasks WHERE user_id = %s ORDER BY id DESC",
        (user_id,),
    )
    tasks = cursor.fetchall()
    cursor.close()
    conn.close()

    pending_tasks = [t for t in tasks if t["status"] == "قيد التنفيذ"]
    success_tasks = [t for t in tasks if t["status"] == "نجح"]
    expired_tasks = [t for t in tasks if t["status"] == "انتهى الوقت"]

    return render_template(
        "index.html",
        pending_tasks=pending_tasks,
        success_tasks=success_tasks,
        expired_tasks=expired_tasks,
        total=len(tasks),
        pending_count=len(pending_tasks),
        success_count=len(success_tasks),
        expired_count=len(expired_tasks),
    )


@app.route("/add", methods=["POST"])
@login_required
def add_task():
    user_id = session["user_id"]
    title = request.form.get("title", "").strip()
    details = request.form.get("details", "").strip()
    priority = request.form.get("priority", "متوسطة")
    time_mode = request.form.get("time_mode", "duration")
    deadline_str = request.form.get("deadline", "").strip()
    duration_unit = request.form.get("duration_unit", "minutes")

    if time_mode == "date" and deadline_str:
        try:
            deadline = datetime.fromisoformat(deadline_str)
        except ValueError:
            deadline = datetime.now() + timedelta(minutes=30)
    else:
        try:
            duration_value = int(request.form.get("duration_value", 30))
            if duration_value <= 0:
                duration_value = 1
        except ValueError:
            duration_value = 30

        if duration_unit == "days":
            deadline = datetime.now() + timedelta(days=duration_value)
        elif duration_unit == "hours":
            deadline = datetime.now() + timedelta(hours=duration_value)
        else:
            deadline = datetime.now() + timedelta(minutes=duration_value)

    if title:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO tasks (user_id, title, details, priority, status, deadline)
            VALUES (%s, %s, %s, %s, 'قيد التنفيذ', %s)
            """,
            (user_id, title, details, priority, deadline),
        )
        conn.commit()
        cursor.close()
        conn.close()

    return redirect(url_for("index"))


@app.route("/complete/<int:task_id>", methods=["POST"])
@login_required
def complete_task(task_id):
    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT deadline FROM tasks WHERE id = %s AND user_id = %s",
        (task_id, user_id),
    )
    task = cursor.fetchone()

    if task:
        now = datetime.now()
        if task["deadline"] and now > task["deadline"]:
            cursor.execute(
                "UPDATE tasks SET status = 'انتهى الوقت' WHERE id = %s AND user_id = %s",
                (task_id, user_id),
            )
        else:
            cursor.execute(
                "UPDATE tasks SET status = 'نجح', completed_at = %s WHERE id = %s AND user_id = %s",
                (now, task_id, user_id),
            )
        conn.commit()

    cursor.close()
    conn.close()
    return redirect(url_for("index"))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        details = request.form.get("details", "").strip()
        priority = request.form.get("priority", "متوسطة")
        status = request.form.get("status", "قيد التنفيذ")
        duration_value_str = request.form.get("duration_value", "").strip()
        duration_unit = request.form.get("duration_unit", "minutes")
        deadline_str = request.form.get("deadline", "").strip()

        now = datetime.now()
        deadline = None

        if duration_value_str:
            try:
                duration_value = int(duration_value_str)
                if duration_value > 0:
                    if duration_unit == "days":
                        deadline = now + timedelta(days=duration_value)
                    elif duration_unit == "hours":
                        deadline = now + timedelta(hours=duration_value)
                    else:
                        deadline = now + timedelta(minutes=duration_value)
            except ValueError:
                pass

        if deadline is None and deadline_str:
            try:
                deadline = datetime.fromisoformat(deadline_str)
            except ValueError:
                deadline = None

        if status == "انتهى الوقت" and deadline and deadline > now:
            status = "قيد التنفيذ"

        completed_at = now if status == "نجح" else None

        if title:
            cursor.execute(
                """
                UPDATE tasks
                SET title=%s, details=%s, priority=%s, status=%s, deadline=%s, completed_at=%s
                WHERE id=%s AND user_id=%s
                """,
                (title, details, priority, status, deadline, completed_at, task_id, user_id),
            )
            conn.commit()

        cursor.close()
        conn.close()
        return redirect(url_for("index"))

    cursor.execute(
        "SELECT * FROM tasks WHERE id = %s AND user_id = %s",
        (task_id, user_id),
    )
    task = cursor.fetchone()
    cursor.close()
    conn.close()

    if not task:
        return redirect(url_for("index"))

    return render_template("edit.html", task=task)


@app.route("/delete/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM tasks WHERE id = %s AND user_id = %s",
        (task_id, user_id),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)