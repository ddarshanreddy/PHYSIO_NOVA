# PHYSIO_NOVA API Specifications

Base URL: `/api/v1`

## Health & Status
- `GET /`: Service heartbeat and version
- `GET /health`: System health status

## Planned Endpoints (Future Phases)

### Authentication
- `POST /api/v1/auth/register`: Create user account
- `POST /api/v1/auth/token`: Login and retrieve JWT bearer token
- `GET /api/v1/auth/me`: Current user profile

### Rehabilitation Programs
- `GET /api/v1/programs`: List assigned therapy programs
- `POST /api/v1/programs`: Create therapy program (therapist only)
- `GET /api/v1/programs/{id}`: Retrieve program details and exercise prescriptions

### Exercise & Posture Sessions
- `POST /api/v1/sessions`: Record completed rehabilitation session with telemetry
- `GET /api/v1/sessions/{id}`: Detailed session metrics (ROM, repetition logs, accuracy score)
- `GET /api/v1/sessions/patient/{patient_id}`: Patient session history and progress tracking

### Real-Time Telemetry
- `WS /ws/rehab/{session_id}`: Real-time biomechanical feedback stream

