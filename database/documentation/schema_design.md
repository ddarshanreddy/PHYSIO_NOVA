# Database Schema Design Architecture

## Overview
PHYSIO_NOVA utilizes PostgreSQL as its primary relational store.

## Core Entities
1. **Users (`users`)**
   - `id`: UUID primary key
   - `email`: Unique varchar
   - `hashed_password`: varchar
   - `full_name`: varchar
   - `role`: enum (`patient`, `therapist`, `admin`)
   - `created_at`: timestamptz

2. **Therapy Programs (`therapy_programs`)**
   - `id`: UUID primary key
   - `therapist_id`: UUID foreign key -> `users.id`
   - `patient_id`: UUID foreign key -> `users.id`
   - `title`: varchar
   - `description`: text
   - `status`: enum (`active`, `completed`, `paused`)

3. **Exercise Prescriptions (`prescriptions`)**
   - `id`: UUID primary key
   - `program_id`: UUID foreign key -> `therapy_programs.id`
   - `exercise_name`: varchar
   - `target_reps`: int
   - `target_sets`: int
   - `frequency_per_week`: int

4. **Rehabilitation Sessions (`exercise_sessions`)**
   - `id`: UUID primary key
   - `patient_id`: UUID foreign key -> `users.id`
   - `prescription_id`: UUID foreign key -> `prescriptions.id`
   - `reps_completed`: int
   - `accuracy_score`: float
   - `range_of_motion_min`: float
   - `range_of_motion_max`: float
   - `duration_seconds`: int
   - `started_at`: timestamptz
   - `completed_at`: timestamptz
