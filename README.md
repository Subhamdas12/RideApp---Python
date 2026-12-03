# RideApp backend (FastAPI)

The ride-hailing backend, in Python with FastAPI. It serves the REST API for
the Next.js app in `RideApp-frontend` (every response is wrapped in
`{timeStamp, data, apiError}`), keeps users logged in with HttpOnly JWT cookies,
and pushes live ride updates over STOMP on SockJS at `/ws`. Data lives in
PostgreSQL with PostGIS.

## Run it

See **[HOW_TO_RUN.md](HOW_TO_RUN.md)** for the full setup of the database,
backend and frontend. Once set up, start the backend with:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

API docs: http://localhost:8080/docs. On startup, missing tables are created
(existing ones are left alone).

## Layout

| Path                                       | What                                              |
| ------------------------------------------ | ------------------------------------------------- |
| `app/main.py`                              | the FastAPI app: CORS, error handling, routers    |
| `app/routers/`                             | REST endpoints (`/auth`, `/rider`, `/driver`, `/wallet`) |
| `app/services/`                            | business logic                                    |
| `app/strategies/`                          | fares, driver matching, payments, OSRM distance   |
| `app/models.py`                            | database tables (SQLAlchemy + GeoAlchemy2)        |
| `app/schemas.py`                           | request/response DTOs (Pydantic)                  |
| `app/api_response.py`, `app/exceptions.py` | the response envelope and error mapping          |
| `app/security.py`, `app/config.py`         | JWT cookies, passwords, settings from `.env`      |
| `app/websocket/`                           | STOMP broker and the SockJS endpoint              |

## Live updates

Clients connect with SockJS to `/ws` (a valid `access_token` cookie is
required) and speak STOMP. Plain STOMP-over-WebSocket clients can use
`/ws/websocket`.

| Topic                                     | When                           |
| ----------------------------------------- | ------------------------------ |
| `/topic/driver/requestRide/{userId}`      | a nearby rider requests a ride |
| `/topic/driver/rideRequestCancelled`      | a rider cancels a request      |
| `/topic/driver/rideCancel/{userId}`       | a rider cancels an accepted ride |
| `/topic/rider/rideAccepted/{userId}`      | a driver accepts               |
| `/topic/rider/rideStart/{userId}`         | the ride starts                |
| `/topic/rider/rideEnd/{userId}`           | the ride ends                  |
| `/topic/rider/rideCancel/{userId}`        | the driver cancels             |

Drivers send their position to `/app/driver/location` as
`{"userId": 1, "coordinates": [longitude, latitude]}`.
