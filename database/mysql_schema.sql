-- MySQL 8.0+ Schema for AI-Based Study Assistant
-- Run this script if deploying with MySQL, then set DATABASE_URL in .env

CREATE DATABASE IF NOT EXISTS ai_study_assistant
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE ai_study_assistant;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(160) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  academic_program VARCHAR(120) NOT NULL DEFAULT 'B.Tech Computer Science',
  semester VARCHAR(60) NOT NULL DEFAULT 'Semester 5',
  daily_target_hours FLOAT NOT NULL DEFAULT 5.0,
  preferred_study_time ENUM('morning', 'afternoon', 'evening', 'flexible') NOT NULL DEFAULT 'evening',
  learning_style ENUM('balanced', 'pomodoro', 'deep_work') NOT NULL DEFAULT 'balanced',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS subjects (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  name VARCHAR(120) NOT NULL,
  code VARCHAR(32) NOT NULL DEFAULT '',
  score FLOAT NOT NULL,
  total_marks FLOAT NOT NULL DEFAULT 100.0,
  previous_score FLOAT NOT NULL DEFAULT 0.0,
  target_score FLOAT NOT NULL DEFAULT 85.0,
  total_topics INT NOT NULL DEFAULT 10,
  completed_topics_json TEXT NOT NULL,
  difficult_topics_json TEXT NOT NULL,
  all_topics_json TEXT NOT NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_subjects_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assessment_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  subject_id INT NOT NULL,
  title VARCHAR(140) NOT NULL,
  score FLOAT NOT NULL,
  total_marks FLOAT NOT NULL DEFAULT 100.0,
  percentage FLOAT NOT NULL,
  recorded_at DATE NOT NULL,
  CONSTRAINT fk_assessment_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_assessment_subject FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS study_schedule (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  subject_id INT NOT NULL,
  day_of_week VARCHAR(20) NOT NULL,
  slot_order INT NOT NULL DEFAULT 1,
  start_time VARCHAR(20) NOT NULL,
  end_time VARCHAR(20) NOT NULL,
  duration_minutes INT NOT NULL,
  break_minutes INT NOT NULL DEFAULT 10,
  topic VARCHAR(180) NOT NULL,
  session_type ENUM('study', 'revision', 'practice') NOT NULL DEFAULT 'study',
  learning_target VARCHAR(255) NOT NULL,
  is_completed BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT fk_schedule_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_schedule_subject FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS study_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  subject_id INT NOT NULL,
  topic VARCHAR(180) NOT NULL,
  duration_minutes INT NOT NULL,
  session_type ENUM('study', 'revision', 'practice') NOT NULL DEFAULT 'study',
  notes VARCHAR(255) NOT NULL DEFAULT '',
  logged_date DATE NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_logs_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_logs_subject FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_messages (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  sender ENUM('user', 'assistant') NOT NULL,
  message TEXT NOT NULL,
  intent VARCHAR(60) NOT NULL DEFAULT 'general',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
