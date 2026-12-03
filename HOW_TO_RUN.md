# How to start RideApp

RideApp has three parts:

| Part     | What                         | Address                |
| -------- | ---------------------------- | ---------------------- |
| Database | PostgreSQL with PostGIS      | `localhost:5432`       |
| Backend  | FastAPI (Python), in `app/`  | http://localhost:8080  |
| Frontend | Next.js, in `RideApp-frontend/` | http://localhost:3000 |

Do the **first-time setup** once, then use **[Starting it every day](#starting-it-every-day)**.

---

## First-time setup

### 1. Install the tools

- **Python 3.11 or newer.** Run `py -0` to list the versions you have. The plain
  `python` command may be an older version, so the steps below use `py -3.13`
  (use whichever 3.11+ version you have).
- **PostgreSQL** with the **PostGIS** extension. On Windows, install PostGIS
  with Stack Builder, which comes with PostgreSQL.
- **Node.js 18.18 or newer**, for the frontend.
- A **Google Maps API key**, for the map and place search in the frontend.

### 2. Create the database

Skip this step if you already have the `rideApp` database. Existing tables
and data are used as they are.

In `psql` (or pgAdmin's query tool):

```sql
CREATE DATABASE "rideApp";
\c "rideApp"
CREATE EXTENSION postgis;
```

The quotes matter, because the name has a capital letter. You don't need to
create tables: the backend creates any missing tables when it starts.

### 3. Set up the backend

In PowerShell, from the project folder (`D:\my_projects\RideApp - python`):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
```

Then open `.env` and fill it in:

| Variable                   | What to put                                                        |
| -------------------------- | ------------------------------------------------------------------ |
| `DB_URL`                   | `postgresql://localhost:5432/rideApp`                              |
| `DB_USERNAME`              | your PostgreSQL user, e.g. `postgres`                              |
| `DB_PASSWORD`              | that user's password                                               |
| `JWT_SECRET`               | any random text of **at least 32 characters**                      |
| `WALLET_ADD_VALUE_ENABLED` | optional; `true` allows test top-ups of the wallet (default `true`) |
| `CORS_ORIGINS`             | optional; frontend addresses allowed to call the backend, comma-separated |

### 4. Set up the frontend

```powershell
cd RideApp-frontend
npm install
```

If `RideApp-frontend\.env.local` doesn't exist yet, create it:

```
NEXT_PUBLIC_STATUS=development
NEXT_PUBLIC_BACKEND_DEVELOPMENT_LINK=http://localhost:8080
NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=your-google-maps-api-key
# Optional: country for place suggestions (default "in")
# NEXT_PUBLIC_PLACES_COUNTRY=in
```

---

## Starting it every day

Make sure PostgreSQL is running. It usually starts by itself as a Windows
service. Then open **two terminals**.

**Terminal 1: backend** (from the project folder)

```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

Wait for `Application startup complete.` To check it's up, open
http://localhost:8080/docs. That page lists every endpoint and lets you try them.

In VS Code you can instead use **Run and Debug → "RideApp backend (FastAPI)"**
(needs the Python extension).

**Terminal 2: frontend**

```powershell
cd RideApp-frontend
npm run dev
```

Then open **http://localhost:3000**, sign up, and you're in. To try a full
ride, use two browsers (or a normal and a private window): one account as the
rider, and another that has signed up as a driver from the dashboard.

To stop either one, press `Ctrl+C` in its terminal.

---

## Trying it on a phone (same Wi-Fi)

1. Find your PC's IP address with `ipconfig`, e.g. `192.168.29.164`.
2. In `RideApp-frontend\.env.local`, set
   `NEXT_PUBLIC_BACKEND_DEVELOPMENT_LINK=http://192.168.29.164:8080`.
3. In the backend's `.env`, make sure `CORS_ORIGINS` includes
   `http://192.168.29.164:3000`.
4. Restart both, then open `http://192.168.29.164:3000` on the phone.
   If the phone can't connect, allow ports 3000 and 8080 through Windows Firewall.

Browsers only share your location with `https` sites or `localhost`, so live
location may not work when you open the app by IP address over plain `http`.

---

## Troubleshooting

| Problem | Fix |
| ------- | --- |
| `running scripts is disabled on this system` when activating the venv | Use the commands above, which call `.venv\Scripts\python` directly and don't need activation. |
| Backend stops with `Field required` for `db_url` or `jwt_secret` | `.env` is missing or incomplete. It must be in the project folder, next to `requirements.txt`. |
| `JWT_SECRET must be at least 32 bytes long` | Make `JWT_SECRET` longer. |
| `The PostGIS extension is required` | Install PostGIS, then run `CREATE EXTENSION postgis;` in the `rideApp` database. |
| `connection refused` / can't reach port 5432 | PostgreSQL isn't running. Start its Windows service. |
| `password authentication failed` | Check `DB_USERNAME` and `DB_PASSWORD` in `.env`. |
| Port 8080 already in use | Another program is using it. `netstat -ano \| findstr :8080` shows the process ID. Stop that process, or use another port and change `NEXT_PUBLIC_BACKEND_DEVELOPMENT_LINK` to match. |
| Frontend says `Failed to fetch`, or the browser console shows a CORS error | The backend isn't running, or the frontend's address isn't in `CORS_ORIGINS`. |
| Fare or ride request fails with `Error getting data from OSRM` | Distances come from the public OSRM server, which needs an internet connection. Try again in a moment. |
| Logging in on one browser logs you out on another | That's by design: each user has one session at a time. |
