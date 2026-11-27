# POOTHAN

**See Freshness. Predict Shelf Life.**

POOTHAN is a full-stack agricultural produce quality and shelf-life prediction platform. It combines multi-space computer vision, deep convolutional neural networks, neuro-symbolic botanical rules, Arrhenius chemical kinetics, and Gemini AI multimodal verification to assess produce freshness and estimate remaining shelf life.

---

## Main Features

- **Dual-Model Computer Vision Pipeline:**
  - **Food Type Identification (V4):** EfficientNet-B0 trained across 20 produce classes (`Almond`, `Apple`, `Banana`, `BellPepper`, `BitterGourd`, `Capsicum`, `Carrot`, `Cashew`, `ChilePepper`, `CocoaBean`, `Cucumber`, `Fig`, `Grape`, `Mango`, `Okra`, `Orange`, `Potato`, `Raisin`, `Strawberry`, `Tomato`) with Out-of-Distribution (OOD) and image-quality safeguards.
  - **Freshness & Adulteration Classification (v2):** MobileNetV3-Large classifying `Fresh`, `Semi-fresh`, `Rotten`, and `Adulterated` (formalin preservation) states.
- **Visual Explainability (Grad-CAM++ & LayerCAM):** Generates spatial attention heatmaps highlighting the exact surface regions driving freshness predictions.
- **Neuro-Symbolic Botanical Rules:** Distinguishes natural ripening markers (e.g., banana sugar spots, mango lenticels) from true microbial rot, and flags potato sprouting, black scurf (*Rhizoctonia solani*), and chlorophyll greening (solanine risk).
- **Arrhenius Kinetic Shelf-Life Estimation:** Scales remaining shelf life dynamically using storage temperature, relative humidity, and storage duration.
- **Gemini AI Multimodal Integration:** Enriches visual and telemetry predictions with optical surface breakdowns, storage guidance, and an interactive **Ask POOTHAN Gemini AI** assistant on scan results.
- **Workspace & Community Feedback:** Includes a produce inventory tracker (`My Food`), CSV export, interactive guided tour, dark/light theme, PWA installability, and an admin-protected tester feedback hub.

---

## Technology Stack

- **Frontend:** React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Axios, Lucide Icons, PapaParse, Vite PWA.
- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy, SQLite, HTTPX.
- **Machine Learning & Vision:** PyTorch, Torchvision, OpenCV (`opencv-python-headless`), Pillow, NumPy, Pandas, OpenPyXL, Google Gemini API.
- **Deployment:** Vercel (`vercel.json`) for frontend, Render (`render.yaml`) or Docker (`backend/Dockerfile`) for backend.

---

## System Architecture

```text
POOTHAN_GITHUB_EXPORT/
├── src/                  # React + TypeScript frontend application
├── public/               # Static assets, PWA icons, and reference proof images
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes (analysis, data, feedback, health, training)
│   │   ├── cv/           # Image validation & multi-color-space preprocessing
│   │   ├── db/           # SQLAlchemy models & SQLite database setup
│   │   ├── ml/           # FoodTypePredictor (V4/V2), FreshnessPredictor, Grad-CAM++, Metric Learning
│   │   ├── services/     # Analysis pipeline, Arrhenius fusion, Gemini AI, Rule Engine
│   │   └── utils/        # Path confinement, file validation, secret-redacting logging
│   ├── models/           # Pre-trained PyTorch weights (.pth) & label configs
│   ├── scripts/          # Training, evaluation, and Gemini curation/SFT scripts
│   └── tests/            # Unit, security, CV, and integration tests
├── docs/                 # Technical reports and architecture documentation
├── .env.example          # Frontend environment template
└── README.md
```

---

## Setup & Installation

### 1. Frontend Setup

```bash
npm install
cp .env.example .env.local
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
# Windows:
.\venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### 3. Environment Variable Configuration

Never commit `.env`, `.env.local`, or credential files.

- **Frontend (`.env.local`):**
  - `VITE_API_URL` — Backend URL (default `http://localhost:8000`)
  - `VITE_SUPABASE_URL` / `VITE_SUPABASE_PUBLISHABLE_KEY` — Optional Supabase client config
- **Backend (`backend/.env`):**
  - `FOOD_DETECTOR_VERSION=v4` (`v4` default, or `v2` for rollback)
  - `ADMIN_PASSCODE` — Passcode for protected feedback moderation, history deletion, and training curation endpoints
  - `GEMINI_ENABLED=true`
  - `GEMINI_API_KEY` — Your Gemini API key (or place a local `Gemi_.txt` credential file in the project root, which is gitignored)
  - `GEMINI_PRIMARY_MODEL=gemini-3.5-flash`

### 4. Database Setup

POOTHAN automatically initializes its local SQLite database (`backend/poothan.db`) on backend startup via SQLAlchemy (`models.Base.metadata.create_all`).

### 5. ML Model Setup

Required inference weights are included in `backend/models/`:
- `food_detector_v4.pth` (15.67 MB)
- `food_detector_v2.pth` (15.67 MB)
- `freshness_model_v2.pth` (16.24 MB)
- `food_labels_v2.json`, `freshness_labels_v2.json`, `poothan_freshness_model_info.json`, `produce_registry.json`

---

## How Analysis Works

1. **Image Analysis (`POST /api/analyze/image`):** Validates binary magic bytes, enhances contrast/resolution, runs `FoodTypePredictor` (V4) with OOD/blur/lighting checks, runs `FreshnessPredictor` (MobileNetV3-Large) + Grad-CAM++, applies botanical & neuro-symbolic rules, and enriches the explanation with Gemini Vision.
2. **Freshness Classification:** Outputs `fresh`, `semi-fresh`, `deteriorating`, `spoiled`, or `unknown` with calibrated confidence scores and probability distributions.
3. **Shelf-Life Estimation (`POST /api/analyze/data`, `/api/analyze/multimodal`):** Combines visual freshness baselines with storage temperature, relative humidity, and storage duration via the Arrhenius reaction rate equation.

---

## Running the Complete Application

Open two terminals from the repository root:

- **Terminal 1 — Backend:**
  ```bash
  cd backend
  .\venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
  ```
- **Terminal 2 — Frontend:**
  ```bash
  npm run dev
  ```

Open `http://127.0.0.1:5173/` in your browser (API docs at `http://127.0.0.1:8000/docs`).

---

## Testing & Production Build

```bash
# Backend unit, CV, and security tests
cd backend
.\venv\Scripts\python.exe -m pytest tests/ --ignore=tests/test_v4_integration.py -v

# Live V4 integration tests (with backend running on 127.0.0.1:8000)
.\venv\Scripts\python.exe tests\test_v4_integration.py

# Frontend lint & production build
cd ..
npm run lint
npm run build
```

---

## Known Limitations

- Shelf-life estimates are probabilistic projections, not laboratory microbiological certifications.
- Very low-resolution or blurry images are intentionally rejected by the OOD quality gate.
- Live camera capture requires browser camera permissions and a physical webcam.

---

## Dataset & Model Availability

Full training and evaluation datasets (`dataset/`, `research_data/`, `POOTHAN_Food_Identification_V4/`) are excluded from this repository due to size and storage limits. Pre-trained inference weights are included directly in `backend/models/`.

---

## Future Development Scope

- Cloud database synchronization via Supabase (`backend/app/services/supabase_service.py` and `src/lib/supabase.ts`).
- Route-level frontend code splitting (`React.lazy`) to further reduce initial JS bundle size.
- Expanded cultivar coverage via Open-Set Metric Learning (`/api/analyze/produce/register`) and Gemini SFT curation.
