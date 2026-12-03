# RideShare: Video Script

**Goal:** show the app working end to end, then explain how the backend makes it work.
**Length:** about 15–17 minutes (Part 1 ≈ 8 min, Part 2 ≈ 8 min).
**Format of each scene:** **On screen** is what to show or click; **Say** is the voice-over. Exact button labels are in quotes so you can find them quickly.

---

## Before you record (checklist)

- [ ] **Backend running** on `http://localhost:8080`, restarted after the latest changes (you should see `Application startup complete`).
- [ ] **Frontend running** on `http://localhost:3000` (`npm run dev` in `RideApp-frontend`).
- [ ] **Two separate browser windows**, because both accounts share one login cookie on `localhost`:
  - **Window A (normal Chrome):** the **rider**.
  - **Window B (Incognito or another browser):** the **driver**.
- [ ] **Location allowed** for `localhost:3000` in both windows (otherwise the driver can't be matched).
- [ ] **Fresh accounts** for the recording, e.g. `riya@demo.com` (rider) and `arjun@demo.com` (driver), or reuse yours.
- [ ] **Time of day:** fares are **doubled between 6 pm and 9 pm** (surge pricing). Record outside that window for normal fares, or use it as a talking point.
- [ ] **Have open in your editor** (for Part 2): `app/main.py`, `app/security.py`, `app/services/auth.py`, `app/services/rider.py`, `app/services/driver.py`, `app/strategies/fare.py`, `app/strategies/driver_matching.py`, `app/strategies/payment.py`, `app/websocket/broker.py`, `app/routers/wallet.py`, `app/config.py`.
- [ ] **Optional:** pgAdmin open on the `rideApp` database, to show the `driver` table's location column.

**Things to avoid while recording**
- Don't refresh a page while a ride is in progress: the live ride screen isn't restored after a reload.
- Don't log into both accounts in the same browser window.
- Keep both windows side by side for the ride section; the live updates are the best part of the demo.

---

## Part 0: Intro (0:00 – 0:40)

**On screen:** Landing page (`http://localhost:3000`) in dark mode.

**Say:**
> "Hi everyone! In this video I'll show you RideShare, a ride-hailing app I built, a bit like Uber or Ola.
> First I'll walk through the app as a rider and as a driver, booking a real trip from start to finish.
> Then I'll open the code and show how the backend works: authentication, how drivers are matched using geospatial queries, real-time updates over WebSockets, and payments."

---

# PART 1: The app in action

## Scene 1: Landing page & theme (0:40 – 1:20)

**On screen**
1. Scroll the landing page slowly: hero → "Why RideShare" features → "Drive with us" steps.
2. Click the **sun/moon** icon to switch to light mode, then back to dark.

**Say:**
> "This is the landing page. Riders can book a trip, and anyone with a car can sign up to drive, all with the same account.
> The app supports dark and light mode. Your choice is remembered."

---

## Scene 2: Sign up as a rider (1:20 – 2:00)

**On screen (Window A)**
1. Click **"Sign up"**.
2. Keep **"I want to ride"** selected. Fill in name, email, password → **"Create account"**.
3. You land on the rider dashboard.

**Say:**
> "Let's create a rider account. Signing up takes a name, email and password, and I'm logged in straight away.
> Behind the scenes the backend also creates a rider profile and an empty wallet for this user. I'll show that code later."

---

## Scene 3: Rider dashboard tour (2:00 – 2:40)

**On screen**
1. Point at the **"Where to?"** booking card.
2. Point at the **"Wallet balance"** card showing **₹0.00**.
3. Point at **"Your trips"** (empty) and the **"Earn with your car"** card.

**Say:**
> "This is the rider dashboard. On the left I book rides; on the right I have my wallet and my trip history.
> My wallet is empty right now, so let's see what happens if I try to pay with it."

---

## Scene 4: Booking with places search & current location (2:40 – 3:40)

**On screen**
1. Click **"Use my current location"** → pickup fills with *"Current location · …"*.
   (Or type a local place such as **"Prantik Abasan"** and pick it from the list.)
2. In **"Where to?"** type **"Technopolis"** or **"Mahisbathan"** and pick a suggestion.
3. The **map with the route** and the **"Estimated fare"** appear.
4. Select **"Wallet · ₹0.00"** → the red warning appears and **"Request ride"** is disabled.

**Say:**
> "I can use my current location as the pickup, or search for any place, including local landmarks like Technopolis or Mahisbathan. That search is powered by Google Places.
> As soon as both points are set, the app draws the road route on the map and asks the backend for the fare.
> If I choose to pay by wallet, the app checks my balance. With zero rupees it won't let me book, and the backend enforces the same rule."

---

## Scene 5: Add test money to the wallet (3:40 – 4:10)

**On screen**
1. On the wallet card click **"Add money"**.
2. Point at the **"Test mode: no real payment is taken"** note.
3. Pick **₹500** → **"Add ₹500.00"**.
4. Balance shows **₹500.00**; "Recent activity" shows **"Money added"**; the Wallet option now shows **₹500.00**.

**Say:**
> "For testing, there's an 'Add money' option. It calls a hidden test endpoint, so no real payment is involved.
> The balance updates immediately and the top-up appears in my recent activity. Now wallet payment is available."

**(Pause here; switch to Window B.)**

---

## Scene 6: Become a driver (4:10 – 5:00)

**On screen (Window B, incognito)**
1. Go to `http://localhost:3000` → **"Become a driver"** → sign-up opens with **"I want to drive"** selected.
2. Fill in the form → **"Continue to vehicle details"**.
3. On **"Add your vehicle"**, enter a registration number like `WB 74 AB 1234` → **"Register as a driver"**.
4. The success screen shows the vehicle → **"Open driver dashboard"**.

**Say:**
> "Now, in a separate window, I'll sign up as a driver. Choosing 'I want to drive' takes me to driver onboarding.
> I enter my vehicle registration number. Riders will see it so they know which car to look for. And that's it: this account is now both a rider and a driver."

---

## Scene 7: Driver dashboard, going online & live location (5:00 – 5:50)

**On screen**
1. Point at the **"Ride / Drive"** switch at the top.
2. A new driver starts **online**, so the card is already green: *"You're online"*. Click **"Go offline"**, then **"Go online"** to show the switch.
3. Point at the **"Your current location"** card: address, accuracy, small map, and *"Shared with RideShare · last sent …"*.
4. Point at the stat cards (rating, total rides, vehicle) and the driver's wallet.

**Say:**
> "This is the driver dashboard. New drivers start out online, so my position is already being shared with the server every few seconds. I can go offline whenever I like. You can see exactly where the app thinks I am and when it was last sent.
> The server uses this location to decide which drivers get a ride request."

---

## Scene 8: Request a ride and match a driver (5:50 – 6:40)

**On screen (both windows side by side)**
1. **Window A:** with pickup and destination set and **Wallet** selected → **"Request ride"**.
2. **Window A:** shows **"Finding you a driver"** with a **"Cancel request"** button.
3. **Window B:** the **"New request"** card pops up instantly. Point at:
   - fare and "Paid to your wallet";
   - rider name and rating;
   - the map: **dashed green line** = driver → pickup, **blue line** = the trip;
   - **"To pickup"** and **"Trip (pickup → drop-off)"** distances and times.

**Say:**
> "The rider requests the ride… and almost instantly the driver gets it. No refreshing needed; it's pushed over a WebSocket.
> The driver sees the fare, who the rider is, and the route: the dashed line is the way to the pickup, the blue line is the trip itself, with distance and driving time for both.
> The rider can still cancel at this point if they change their mind."

*(Optional: click "Cancel request" in Window A, show the card disappearing in Window B, then request again.)*

---

## Scene 9: Accept, OTP & start the trip (6:40 – 7:30)

**On screen**
1. **Window B:** click **"Accept"** → card becomes **"Pick up …"**.
2. **Window A:** updates to **"Your driver is on the way"**, showing the driver's name, rating, **vehicle number**, and **"Your ride code"** (4 digits).
3. **Window B:** type the code into **"Rider's code"** → **"Start trip"**.
   *(Optionally type a wrong code first to show "OTP is not valid".)*
4. **Window A:** switches to **"Enjoy your trip"**; the progress bar moves to "On trip".

**Say:**
> "When the driver accepts, the rider immediately sees who's coming and the car number, plus a 4-digit ride code.
> The trip can only start when the driver enters that code. It's checked on the server, so the right rider gets in the right car."

---

## Scene 10: Complete the trip and get paid (7:30 – 8:20)

**On screen**
1. **Window B:** click **"Complete trip"** → *"Trip completed"*, *"Your share has been added to your wallet."*
2. **Window A:** **"You've arrived"**, *"Trip complete. Fare … paid from your wallet."*
3. Show both wallet cards: the rider's balance went **down by the fare**; the driver's went **up by 70%** of it.
4. Show **"Your trips"** / **"Trips you drove"** and open one ride's details.

**Say:**
> "The driver completes the trip, and both screens update.
> Because the rider paid by wallet, the fare was taken from the rider's wallet and the driver received their share, 70%. The platform keeps 30%.
> For cash rides, it works the other way round: the driver collects cash, and the platform's 30% is taken from the driver's wallet.
> Both sides can see the ride in their history."

---

# PART 2: How the backend works

## Scene 11: Architecture overview (8:20 – 9:20)

**On screen:** this diagram (draw it on a slide, or show it from this file):

```
 ┌──────────────────────────┐      REST (JSON, JWT in HttpOnly cookies)      ┌─────────────────────────────┐
 │  Next.js frontend         │ ─────────────────────────────────────────────▶ │  FastAPI backend             │
 │  (React, Redux, Tailwind) │ ◀──── WebSocket: STOMP over SockJS (/ws) ────▶ │  (Python, Uvicorn)           │
 │  OpenLayers map           │                                                 │  JWT cookies + bcrypt        │
 │  Google Places / Geocoder │                                                 │  SQLAlchemy + GeoAlchemy2    │
 └──────────────────────────┘                                                 └──────────────┬──────────────┘
          │ routes for the map                                       fares (road distance)   │        │
          ▼                                                                                   ▼        ▼
   OSRM routing API  ◀──────────────────────────────────────────────────────────────  OSRM   PostgreSQL + PostGIS
```

**Say:**
> "Here's the big picture. The frontend is Next.js with Redux. It talks to a Python FastAPI backend in two ways: normal REST calls for actions like booking or accepting a ride, and a WebSocket connection for live updates.
> Data lives in PostgreSQL with the PostGIS extension, which lets us store map points and run 'who is near this place' queries directly in the database.
> Road distances come from OSRM, a free routing service."

---

## Scene 12: Project structure & configuration (9:20 – 10:00)

**On screen:** the `app/` folder tree, then `app/config.py` and `.env.example`.

```
main.py          the FastAPI app: CORS, error handling, routers, startup
routers/         REST endpoints: auth, rider, driver, wallet
services/        business logic: auth, rider, driver, ride, payment, wallet, rating, session
strategies/      fare, driver-matching and payment strategies, OSRM distance
models.py        tables: User, Rider, Driver, RideRequest, Ride, Payment, Wallet, WalletTransaction, Rating, Session
schemas.py       request/response DTOs (Pydantic)
security.py      bcrypt passwords, JWTs, the CurrentUser dependency
api_response.py  the ApiResponse envelope + exception handlers
config.py        settings from .env (Pydantic Settings)
websocket/       STOMP broker + SockJS endpoint at /ws
```

**Say:**
> "The code follows a standard layered structure: routers receive requests, services hold the business logic, and SQLAlchemy models map the database tables.
> Pricing, matching and payments use the strategy pattern, so the algorithm can change without touching the rest of the code. More on that in a minute.
> Secrets like the database password and JWT key aren't in the code. `app/config.py` reads them from a `.env` file with Pydantic Settings."

---

## Scene 13: Authentication & security (10:00 – 11:00)

**On screen:** `app/security.py` (`get_current_user`) → `app/routers/auth.py` → `app/services/auth.py` (`signup`) → `app/services/session.py`.

**Points to show**
- Only the `/auth` endpoints are public; every other route takes the `CurrentUser` dependency. CORS allows `http://localhost:3000` with cookies.
- **Login** returns two JWTs as **HttpOnly cookies**: an **access token (10 minutes)** and a **refresh token (6 months)**. The frontend silently refreshes every 10 minutes.
- `get_current_user` reads the `access_token` cookie on every protected request, verifies the JWT and loads the user; a missing or expired token returns 401.
- **Sessions:** the refresh token is stored in the `session` table, with a limit of **one active session per user** (`SESSION_LIMIT`). Logging in elsewhere logs the old one out.
- **Signup** creates the `User` (role RIDER, bcrypt password), a `Rider` profile and a `Wallet`.
- **Driver onboarding** (`POST /auth/onBoardNewDriver/{userId}`) adds the DRIVER role and a `Driver` row with the vehicle number, available and rated 0.

**Say:**
> "Authentication uses JWTs stored in HttpOnly cookies, so JavaScript in the page can't read them. The access token is short-lived, ten minutes, and the refresh token keeps you logged in.
> A FastAPI dependency checks the cookie on every request. Refresh tokens are tracked in a sessions table, which also limits each user to one active session.
> When you sign up, one call creates your user, your rider profile and your wallet."

---

## Scene 14: Booking a ride: fare & wallet check (11:00 – 11:50)

**On screen:** `request_ride` in `app/services/rider.py`, then `app/strategies/fare.py` and `calculate_distance_km` in `app/strategies/distance.py`.

**Points to show**
- The fare is **road distance from OSRM × ₹10 per km**.
- `ride_fare_calculation_strategy()` switches to **surge pricing (×2)** between **6 pm and 9 pm**.
- **Wallet check:** if the rider chose Wallet and the balance is below the fare, the request is rejected before anything is saved.
- The request is saved as **PENDING**.

**Say:**
> "When a rider books, the backend first prices the trip: the real road distance from OSRM, times ten rupees per kilometre, doubled during the evening rush. That's the strategy pattern in action.
> If the rider is paying by wallet, we make sure they can afford it before saving anything. Then the request is stored as pending."

---

## Scene 15: Finding the nearest drivers with PostGIS (11:50 – 12:50)

**On screen:** `app/strategies/driver_matching.py`, then (optional) pgAdmin showing `driver.current_location`.

**Points to show**
- Driver and ride locations are stored as **`Geometry(Point, 4326)`** columns (GPS latitude and longitude).
- **Matching strategy:** riders rated **4.5 or higher** get the **top-rated drivers within 15 km**; everyone else gets the **nearest drivers within 10 km**, up to 10 drivers.
- The query uses **`ST_DWithin`** and **`ST_Distance`** on the `geography` type, so distances are in **metres**.
- Driver locations arrive over the WebSocket (`/app/driver/location` → `receive_driver_location` in `app/websocket/routes.py`) every few seconds while the driver is online.

**Say:**
> "Here's my favourite part: matching. Drivers' locations are stored as geographic points. While a driver is online, the app sends their position every few seconds.
> To find drivers, I let PostgreSQL do the geometry: `ST_DWithin` finds available drivers within 10 kilometres of the pickup, sorted by distance. Highly-rated riders get the best-rated drivers within 15 kilometres instead.
> Doing this in the database is fast and precise. It's one query instead of loading every driver into Python."

---

## Scene 16: Real-time updates with WebSockets (12:50 – 13:40)

**On screen:** `app/websocket/broker.py`, then the `broker.publish(...)` lines in `app/services/rider.py` / `app/services/driver.py`.

| Topic | Who listens | When it's sent |
|---|---|---|
| `/topic/driver/requestRide/{driverUserId}` | each matched driver | a rider requests a ride |
| `/topic/driver/rideRequestCancelled` | all drivers | a rider cancels before anyone accepts |
| `/topic/rider/rideAccepted/{riderUserId}` | the rider | the driver accepts |
| `/topic/rider/rideStart/{riderUserId}` | the rider | the trip starts (OTP accepted) |
| `/topic/rider/rideEnd/{riderUserId}` | the rider | the trip ends |
| `/topic/rider/rideCancel/{riderUserId}` | the rider | the driver cancels |
| `/topic/driver/rideCancel/{driverUserId}` | the driver | the rider cancels |
| `/app/driver/location` (client → server) | backend | every 5 s while a driver is online |

**Say:**
> "Live updates use STOMP over WebSockets. The frontend subscribes to topics, like 'ride accepted for rider 7', and the backend publishes to them with `broker.publish(...)`, a small STOMP broker built into the app.
> That's why the driver's screen lit up the moment the rider booked, and the rider's screen changed when the driver accepted. Nobody has to refresh."

---

## Scene 17: The ride lifecycle (13:40 – 14:40)

**On screen:** `accept_ride`, `start_ride`, `end_ride` and `cancel_ride` in `app/services/driver.py`.

```
RideRequest: PENDING ──accept──▶ CONFIRMED            (or ──rider cancels──▶ CANCELLED)
Ride:        CONFIRMED ──start (OTP)──▶ ONGOING ──end──▶ ENDED
                 └──cancel (rider or driver)──▶ CANCELLED
```

**Points to show**
- **Accept:** only if the request is still PENDING and the driver is available. The driver becomes **unavailable**, a `Ride` is created with a **random 4-digit OTP**, and the rider is notified.
- **Start:** only the assigned driver, only from CONFIRMED, and only with the **correct OTP**. A `Payment` record is created.
- **End:** only from ONGOING. **Payment is processed**, and the driver becomes available again.
- **Cancel:** only before the trip starts. The other side is notified and the driver is freed up.
- **Ratings:** after a ride ends, rider and driver can rate each other. Each person's rating is the average of all their ratings.

**Say:**
> "Every ride is a small state machine, and each step checks the rules. You can't accept a request someone else took, you can't start without the right code, and you can't end a ride that hasn't started.
> The driver's availability is switched off on accept and back on when the ride ends or is cancelled, so busy drivers don't get new requests."

---

## Scene 18: Payments & wallet (14:40 – 15:30)

**On screen:** `app/strategies/payment.py` (`payment_strategy`, `CashPaymentStrategy`, `WalletPaymentStrategy`), then the `/add_value` route in `app/routers/wallet.py`.

**Points to show**
- **Wallet payment:** debit the rider the full fare; credit the driver **70%**.
- **Cash payment:** the driver keeps the cash; the platform's **30%** is debited from the driver's wallet.
- Every change is recorded as a **`WalletTransaction`** (CREDIT/DEBIT, RIDE/BANKING) and shown under "Recent activity".
- **Test top-up:** `POST /wallet/add_value` is hidden from the API docs and limited to ₹1–₹1,00,000. It can be switched off with `WALLET_ADD_VALUE_ENABLED=false`, which should be done for any real deployment.

**Say:**
> "Payments use the strategy pattern again: one class for cash, one for wallet. With wallet payments, the rider pays the full fare and the driver gets 70%. With cash, the driver already has the money, so the platform's 30% is taken from their wallet.
> Every movement is logged as a wallet transaction. And the 'Add money' button you saw is a hidden test endpoint, easy to turn off before going live."

---

## Scene 19: API conventions & error handling (15:30 – 16:00)

**On screen:** `app/api_response.py` (`ApiResponse`, `register_exception_handlers`), `app/exceptions.py`, then one error in the browser (e.g. the wallet-balance message).

**Say:**
> "Every response has the same shape: a timestamp, the data, and an error object if something went wrong. A global exception handler turns errors into clear messages, like 'Insufficient wallet balance', which the frontend shows directly to the user."

---

## Outro (16:00 – 16:30)

**On screen:** back to the app: rider and driver dashboards side by side.

**Say:**
> "So that's RideShare: riders book with live fares and routes, drivers are matched by real distance using PostGIS, everything updates in real time over WebSockets, and payments flow through wallets with a platform commission.
> Thanks for watching! If you have questions about any part of the code, leave a comment."

---

## Appendix: REST endpoints (for B-roll or a slide)

| Method | Endpoint | Who | What it does |
|---|---|---|---|
| POST | `/auth/signup` | public | Create user + rider profile + wallet; sets login cookies |
| POST | `/auth/login` | public | Log in; sets `access_token` and `refresh_token` cookies |
| POST | `/auth/refresh` | public | New access token from the refresh cookie |
| POST | `/auth/logout` | public | End the session and clear cookies |
| POST | `/auth/onBoardNewDriver/{userId}` | public | Make a user a driver (vehicle number) |
| POST | `/rider/getPricing` | rider | Fare for a pickup/drop-off |
| POST | `/rider/requestRide` | rider | Request a ride (checks wallet if paying by wallet) |
| POST | `/rider/cancelRideRequest/{id}` | rider | Cancel a request before a driver accepts |
| POST | `/rider/cancelRide/{rideId}` | rider | Cancel an accepted ride |
| POST | `/rider/rateDriver` | rider | Rate the driver after the ride |
| GET | `/rider/getMyProfile`, `/rider/getMyRides` | rider | Profile and paginated ride history |
| POST | `/driver/setDriverAvailibility` | driver | Go online/offline |
| POST | `/driver/acceptRide/{rideRequestId}` | driver | Accept a request |
| POST | `/driver/startRide/{rideId}` | driver | Start with the rider's OTP |
| POST | `/driver/endRide/{rideId}` | driver | End the trip and process payment |
| POST | `/driver/cancelRide/{rideId}` | driver | Cancel before starting |
| POST | `/driver/rateRider` | driver | Rate the rider after the ride |
| GET | `/driver/getMyProfile`, `/driver/getMyRides` | driver | Profile and paginated ride history |
| GET | `/wallet/getMyWallet` | any user | Balance and transactions |
| POST | `/wallet/add_value` | any user | **Test only**: add money without payment |
