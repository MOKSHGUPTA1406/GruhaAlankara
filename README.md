# Gruha Alankara - AI-Powered Interior Design Studio

Gruha Alankara is a sophisticated web application that leverages Advanced Vision Transformers (ViT) and Large Language Models to provide personalized interior design recommendations. Users can upload room photos, receive detailed structural and lighting analysis, and generate complete design concepts tailored to their style and budget.

## Core Features
- **Dynamic Room Analysis**: Automated detection of dimensions, lighting quality, and existing furniture using ViT models.
- **AI Design Generation**: Personalized design "stories" and furniture recommendations based on user preferences.
- **3D & AR Visualization**: Interactive 3D furniture previews and a Live AR camera for real-time styling.
- **Furniture Exploration**: Curated furniture pieces with priority-based recommendations and price tracking.
- **Smart Budget Planning**: Visual breakdown of budget allocation across recommended furniture items.
- **Multilingual Voice Assistant**: Integrated gTTS for furniture bookings and design walkthroughs in English, Hindi, Telugu, Tamil, Marathi, and Bengali.
- **Export & Share**: Professional PDF reports and collaborative design sharing.

## Tech Stack
- **Backend**: Flask, Flask-SQLAlchemy, Flask-SocketIO (for real-time progress).
- **Frontend**: Vanilla HTML5, CSS3, JavaScript (Fetch/WebSocket), Model-Viewer (3D).
- **AI/ML**: Transformers (google/vit-base-patch16-224), PIL (Image Processing), gTTS (Voice).
- **Security**: Flask-WTF (CSRF), Flask-Limiter (Rate Limiting), Bleach (Sanitization).

## Setup & Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd GruhaAlankara
   ```

2. **Set up virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```

3. **Configure Environment Variables**:
   ```bash
   cp .env.example .env
   # Edit .env and set your SECRET_KEY, DATABASE_URL, and CLOUDINARY_URL
   # NEW: Set HF_TOKEN (Get at hf.co/settings/tokens) to fix Render OOM errors.
   ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Initialize Database**:
   ```bash
   python init_db.py
   ```

6. **Run the application**:
   ```bash
   python app.py
   ```
   Access the app at `http://127.0.0.1:5000`.

## Deployment (Free Tier)

This project is optimized for **Render.com**:

1.  **Push to GitHub**:
    ```bash
    git push origin main
    ```
2.  **Create a New Web Service** on Render and connect your repository.
3.  **Environment Variables**: In the Render Dashboard, add the following from your `.env`:
    - `FLASK_ENV`: `production`
    - `SECRET_KEY`: `(Generated Key)`
    - `DATABASE_URL`: `(Neon Connection String)`
    - `CLOUDINARY_URL`: `(Cloudinary Environment Variable String)`
4.  **Build Command**: `pip install -r requirements.txt`
5.  **Start Command**: `gunicorn --worker-class eventlet -w 1 app:app`

## GitHub Deployment Readiness
The codebase has been meticulously cleaned for production:
- **All source code comments removed** for a professional, distraction-free codebase.
- **Comprehensive `.gitignore`** protects sensitive data and excludes build artifacts.
- **Security Hardening**: Global CSRF protection and Rate Limiting enabled.
- **Transient Cleanup**: Automated removal of temporary audio bookings and cache files.

## License
MIT License - See LICENSE for details.
