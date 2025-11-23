
PRAGMA foreign_keys = ON;

-- Users
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT CHECK(role IN ('admin','teacher','student')) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- Requests to administration/principal
CREATE TABLE IF NOT EXISTS requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  subject TEXT NOT NULL,
  body TEXT NOT NULL,
  status TEXT CHECK(status IN ('open','in_progress','closed')) DEFAULT 'open',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_requests_user ON requests(user_id);

-- Availability slots (admin/teachers)
CREATE TABLE IF NOT EXISTS availability_slots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  owner_id INTEGER NOT NULL,
  role TEXT CHECK(role IN ('admin','teacher')) NOT NULL,
  date TEXT NOT NULL,        -- YYYY-MM-DD
  start_time TEXT NOT NULL,  -- HH:MM
  end_time TEXT NOT NULL,    -- HH:MM
  is_booked INTEGER CHECK(is_booked IN (0,1)) DEFAULT 0,
  FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_slots_owner ON availability_slots(owner_id);
CREATE INDEX IF NOT EXISTS idx_slots_date ON availability_slots(date);

-- Appointments
CREATE TABLE IF NOT EXISTS appointments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  requester_id INTEGER NOT NULL,
  approver_id INTEGER NOT NULL, -- admin or teacher
  role TEXT CHECK(role IN ('admin','teacher')) NOT NULL,
  date TEXT NOT NULL,
  start_time TEXT NOT NULL,
  end_time TEXT NOT NULL,
  status TEXT CHECK(status IN ('booked','completed','cancelled')) DEFAULT 'booked',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (requester_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (approver_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_appt_requester ON appointments(requester_id);

-- Question papers
CREATE TABLE IF NOT EXISTS question_papers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  subject TEXT NOT NULL,
  year INTEGER NOT NULL,
  file_path TEXT NOT NULL,
  uploaded_by INTEGER NOT NULL,
  uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Digital library items
CREATE TABLE IF NOT EXISTS library_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  file_path TEXT NOT NULL,
  uploaded_by INTEGER NOT NULL,
  uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Assignments
CREATE TABLE IF NOT EXISTS assignments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  course TEXT NOT NULL,
  description TEXT,
  due_date TEXT,             -- YYYY-MM-DD
  student_id INTEGER NOT NULL,
  file_path TEXT NOT NULL,
  submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  score INTEGER CHECK(score BETWEEN 0 AND 100),
  feedback TEXT,
  evaluated_by INTEGER,
  evaluated_at DATETIME,
  FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (evaluated_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Seed data
INSERT INTO users (name, email, password_hash, role) VALUES
  ('Principal', 'principal@campus.edu', '{ADMIN_HASH}', 'admin'),
  ('Prof. Teacher', 'teacher@campus.edu', '{TEACHER_HASH}', 'teacher'),
  ('Student User', 'student@campus.edu', '{STUDENT_HASH}', 'student');

-- Availability for next few days (demo)
INSERT INTO availability_slots (owner_id, role, date, start_time, end_time) VALUES
  (1, 'admin', date('now'), '10:00', '10:20'),
  (1, 'admin', date('now'), '10:30', '10:50'),
  (2, 'teacher', date('now','+1 day'), '14:00', '14:30'),
  (2, 'teacher', date('now','+1 day'), '15:00', '15:30');
