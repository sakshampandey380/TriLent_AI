# 🧠 TrilNtel AI Backend

> A production-ready FastAPI backend combining multiple AI-powered systems into one intelligent platform.

---

## 🚀 Overview

**TrilNtel AI** is a scalable backend application that integrates three powerful AI workflows:

* 🏠 **House Price Prediction** (Image + Address)
* 🩺 **Health Assistance Chat** (with memory & screening)
* 📈 **Finance Forecasting** (ROI + Business Planning)

---

## ✨ Features

* 🔐 JWT Authentication (Register / Login / User)
* 🏠 AI-based house price prediction using image + location
* 🩺 Health chat with memory + basic image screening
* 📊 Finance forecasting with ROI prediction
* 🤖 AI suggestions powered by Groq
* 🧠 Machine Learning models using PyTorch
* 🖼️ Image processing using OpenCV
* 🌍 Geolocation via OpenCage API
* 🗄️ PostgreSQL + SQLAlchemy database
* 🐳 Docker support

---

## 🏗️ Project Structure

```
ai_multi_app/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── dependencies.py
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── database/
│   ├── utils/
│   ├── storage/
│   └── static/
├── migrations/
├── requirements.txt
├── dockerfile
└── README.md
```

---

## ⚙️ Tech Stack

* **Backend:** FastAPI
* **Database:** PostgreSQL
* **ORM:** SQLAlchemy
* **AI/ML:** PyTorch
* **Computer Vision:** OpenCV
* **AI Engine:** Groq
* **Geocoding:** OpenCage
* **Containerization:** Docker

---

## ⚡ Getting Started

### 1️⃣ Clone Repository

```bash
git clone https://github.com/your-username/trilntel-ai.git
cd trilntel-ai
```

---

### 2️⃣ Create Virtual Environment

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
```

---

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4️⃣ Setup Environment Variables

Create `.env` file:

```
DATABASE_URL=postgresql://user:password@localhost/trilntel_ai
SECRET_KEY=your_secret_key
```

---

### 5️⃣ Run Server

```bash
uvicorn app.main:app --reload
```

---

## 📊 API Documentation

* Swagger UI → http://127.0.0.1:8000/docs
* Health Check → http://127.0.0.1:8000/healthz

---

## 🧪 API Endpoints

### 🔐 Authentication

* `POST /api/v1/auth/register`
* `POST /api/v1/auth/login`

### 🏠 House Prediction

* `POST /api/v1/house/predict`

### 🩺 Health

* `POST /api/v1/health/profile`
* `POST /api/v1/health/chat`

### 📈 Finance

* `POST /api/v1/finance/profile`
* `POST /api/v1/finance/forecast`

---

## 🧠 AI Models

* `house_price_model.pt`
* `health_model.pt`
* `finance_model.pt`

⚠️ Models auto-generate if missing during startup.

---

## 🐳 Docker Setup

```bash
docker build -t trilntel-ai .
docker run --env-file .env -p 8000:8000 trilntel-ai
```

---

## 🚀 Push to GitHub (VS Code)

```bash
git init
git add .
git commit -m "Initial commit"

git remote add origin https://github.com/your-username/trilntel-ai.git

git branch -M main
git push -u origin main
```

---

## 📌 Important Notes

* Health suggestions are **not medical advice**
* Financial predictions are **estimates only**
* Do NOT upload:

  * venv/
  * .env
  * large model files

---

## 🛠️ Future Improvements

* Add frontend (React / Next.js)
* Deploy on cloud (AWS / Render)
* Use real-world trained ML models
* Convert into SaaS product

---

## 👨‍💻 Author

**Saksham Pandey**

---

## ⭐ Support

If you like this project, give it a ⭐ on GitHub!
