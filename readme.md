🌀 SlotSwapper — Django Slot Exchange App

SlotSwapper is a Django-based slot management and swapping platform that allows users to create, view, and exchange event slots with each other in real-time.

🚀 Features

✅ User Authentication — JWT-based login/signup
✅ Event Management — Create, edit, and mark events as swappable
✅ Slot Marketplace — Browse available swappable slots from other users
✅ Swap Requests — Send and respond (accept/reject) to swap requests
✅ Minimal Frontend — Built with Bootstrap + Vanilla JS (static/app.js)
✅ Postman Collection — Ready-to-test API endpoints included

🧩 Tech Stack

Backend: Django REST Framework

Auth: JWT (via rest_framework_simplejwt)

Database: SQLite (default, easily switchable to PostgreSQL/MySQL)

Frontend: HTML + Bootstrap + JS

API Testing: Postman

⚙️ Setup Instructions
1️⃣ Clone the repo
git clone https://github.com/<your-username>/SlotSwapper.git
cd SlotSwapper

2️⃣ Create a virtual environment
python -m venv myenv
myenv\Scripts\activate   # (on Windows)
source myenv/bin/activate  # (on Mac/Linux)

3️⃣ Install dependencies
pip install -r requirements.txt

4️⃣ Run migrations
python manage.py makemigrations
python manage.py migrate

5️⃣ Start the server
python manage.py runserver

6️⃣ Open the app

Visit 👉 http://127.0.0.1:8000/

🧪 API Testing with Postman

Import the file: postman_collection.json

Run endpoints in order:

Signup → /signup/

Login → /api/auth/token/

Create Event → /events/

Get Swappable Slots → /swappable-slots/

Create Swap Request → /swap-request/

Respond to Swap → /api/swap-response/<id>/

All endpoints require Bearer <access_token> authentication (except signup/login).

🖥️ Frontend Guide

Login / Signup → handled in templates/login.html & templates/signup.html

Dashboard → view and create events

Marketplace → request swaps

Requests → accept or reject incoming swap requests

The app’s JS logic lives in: static/app.js

📚 Example Screens

Signup/Login

Dashboard (create + mark slots swappable)

Marketplace (view available slots)

Requests (accept/reject swap)

(Optional: Add screenshots here later)

🧠 Developer Notes

If you change endpoints, update them in static/app.js

Backend does not require /api/ prefix — adjust as needed

The swap response endpoint expects:

{ "action": "accept" }  // or "reject"

🤝 Contributing

Pull requests are welcome!
For major changes, open an issue first to discuss what you’d like to change.