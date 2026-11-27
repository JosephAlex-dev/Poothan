# POOTHAN — Final Project Audit, Testing, Repair & Cleanup Report

**Tagline:** See Freshness. Predict Shelf Life.  
**Audit Date:** November 27, 2026  

---

## 1. Overall Project Status

- **Was the project running before?**  
  Partially. The backend FastAPI server could start, and existing unit tests passed, **but** the frontend production build (`vite build`) hung indefinitely during CSS transformation, the live dev server froze when the Guided App Tour navigated to `/app/feedback`, dark mode rendered broken styling, the home page hero image failed to load, and multiple security, path-handling, and UI bugs existed.
- **Is the project running now?**  
  **Yes.** Both the backend (`http://127.0.0.1:8000`) and frontend (`http://127.0.0.1:5173`) are running cleanly, the production build completes in **1.06 seconds**, all automated backend unit/security tests (**42/42**) and V4 integration tests (**15/15**) pass, and live image, data, multimodal, and Gemini AI endpoints are working.
- **What is the final condition?**  
  Stable, verified, and ready for normal development, demonstration, and further research testing.

---

## 2. Bugs and Errors Found

1. **Frontend Build & Dev Server Hang (Tailwind CSS v4 Scanning Datasets)**
   - **Problem:** `vite build` hung indefinitely at `transforming...` and the dev server stalled under load.
   - **Where found:** `src/index.css` and `vite.config.ts`.
   - **Cause:** Tailwind CSS v4 (`@import "tailwindcss";`) scanned the entire workspace root by default, including over 100,000 untracked dataset and assignment files (`POOTHAN_Food_Identification_V4/`, `POOTHAN_Clean_Datasets/`, etc.).
   - **Fix:** Scoped Tailwind CSS scanning strictly to `src/` and `index.html` using `@import "tailwindcss" source("../src");` and `@source "../index.html";` in `src/index.css`, and added `**/POOTHAN_*/**`, `**/backend/**`, `**/*.pth`, and `**/*.db` to `server.watch.ignored` in `vite.config.ts`. Build time dropped from hanging indefinitely to **~0.9–1.1s**.

2. **Browser Freeze / Infinite Scroll Loop in Guided App Tour**
   - **Problem:** Opening the Guided App Tour caused automatic page jumps and froze the browser completely when reaching `/app/feedback`.
   - **Where found:** `src/components/tour/AutomatedAppTour.tsx` and `src/components/layout/AppWorkspaceLayout.tsx`.
   - **Cause:** `locateTarget()` called `el.scrollIntoView()` and `setTargetRect()`, and was attached to `window` `scroll` events, triggering an infinite `scroll` -> `scrollIntoView` -> `scroll` loop. The tour also auto-started on first visit and defaulted to `isPlaying = true`, hijacking navigation.
   - **Fix:** Separated one-time `scrollIntoView` (on step change only) from lightweight `updateTargetRect()` (for scroll/resize listeners), defaulted `isPlaying` to `false` (manual step buttons), and changed the tour to open only when clicked or via `?tour=1`.

3. **Broken Dark Mode Theme Toggle**
   - **Problem:** Switching to dark mode applied dark pill highlights over a white background and left dark artifacts stuck after toggling back to light mode.
   - **Where found:** `src/index.css`.
   - **Cause:** `@custom-variant dark (&:where(.dark, .dark *));` uses `:where()`, which gives zero CSS specificity, allowing light-mode `bg-[#FFFFFF]` utilities generated later in the stylesheet to override `dark:bg-[#121D16]`.
   - **Fix:** Changed to `@custom-variant dark (&:is(.dark, .dark *));`, giving `dark:` classes higher specificity than light-mode classes.

4. **Broken Hero Preview Image on Home Page**
   - **Problem:** The Cavendish Banana preview card on `/` showed an empty dark box.
   - **Where found:** `src/pages/Home.tsx` (`<img src="/samples/banana.jpg" />`).
   - **Cause:** `/samples/banana.jpg` does not exist in `public/samples/`.
   - **Fix:** Updated the image path to `/proofs/banana_fresh.jpg`, which exists in `public/proofs/` and loads cleanly (`200 OK`).

5. **Raw `$` LaTeX Math Text on Marketing & Research Pages**
   - **Problem:** Strings like `($E_a$)`, `($\Delta E$)`, `$Q_{10}$`, `Arrhenius $R^2$`, and `$k(T) = A \cdot \exp(-E_a/RT)$` displayed literally with `$` signs in the browser.
   - **Where found:** `src/pages/Home.tsx`, `src/pages/marketing/HowItWorksPage.tsx`, and `src/pages/marketing/ResearchPage.tsx`.
   - **Cause:** No client-side LaTeX renderer (KaTeX/MathJax) is installed, so `$...$` rendered as plain text.
   - **Fix:** Replaced raw `$...$` markup with readable scientific Unicode (`ΔE`, `Eₐ`, `Q₁₀`, `R²`, `k(T) = A · exp(-Eₐ / RT)`).

6. **Broken "View" Action, Missing "Spoiled" Tab, and Misleading Empty Metric on My Food**
   - **Problem:** Clicking "View" on a row in My Food went to `/app/results` without loading that item's data; the `Spoiled` filter tab was missing; and `Est. Waste Prevented` showed `92%` when `0` items existed.
   - **Where found:** `src/pages/workspace/MyFood.tsx`, `src/context/AppContext.tsx`, `src/types/index.ts`, and `backend/app/api/routes_analysis.py`.
   - **Cause:** `HistoryEntry` did not store or fetch the selected record, the `spoiled` tab was omitted from the tab array, and `totalCount === 0` fell back to `92`.
   - **Fix:** Stored compact `fullResult` in `HistoryEntry`, added `GET /api/analyze/history` and `GET /api/analyze/history/{analysis_id}` endpoints, wired `handleViewItem` to select/fetch the exact row, added the `Spoiled` filter tab, and displayed `—` when inventory is empty.

7. **Direct State Mutation, Unused Settings, & UI Polish on Results / Settings**
   - **Problem:** `Results.tsx` mutated `result.foodType` directly (`oxlint` warning) and used `window.prompt`/`window.alert`; `Settings.tsx` toggles (`temperatureUnit`, `shelfLifeUnit`, `showConfidenceDetails`, `showTechnicalLabels`) had no effect on `ResultComponents.tsx`; Gemini `visualFactors` were not displayed; `Button.tsx` referenced undefined CSS variables causing poor contrast on `Ask Gemini`; and `Settings` `<select>` showed double dropdown arrows.
   - **Where found:** `src/pages/Results.tsx`, `src/components/results/ResultComponents.tsx`, `src/components/ui/Button.tsx`, `src/pages/Settings.tsx`, `src/pages/Analyze.tsx`.
   - **Fix:** Added immutable `UPDATE_FOOD_TYPE` reducer action, inline correction form, interactive "Ask POOTHAN Gemini AI" box (with markdown asterisk cleanup), wired all Settings controls into `ResultComponents.tsx`, rendered `visualFactors` and `environmentalFactors`, fixed `Button.tsx` primary colors, kept `/app/analyze` navigating to `/app/results`, and cleaned up the `<select>` arrow and shelf-life disclaimer pill width.

8. **False "Human Portrait" OOD Rejection on Red Produce (V4 Logit Calibration)**
   - **Problem:** Real red apples (such as `ds1_FreshApple_freshApple (108).jpg`, predicted as `Apple` at 82.65% confidence) were falsely rejected as `"Non-food subject detected (human portrait, face, or background)"`.
   - **Where found:** `backend/app/ml/food_detector.py` (Check B).
   - **Cause:** Red/orange/tan produce falls into YCrCb warm/skin-tone color ranges (`skin_ratio = 0.542`), and V4's label smoothing (`0.1`) caps `max_logit` around `4.0–5.5`, whereas Check B required `confidence >= 0.85` AND `max_logit >= 6.0`.
   - **Fix:** Calibrated Check B so warm-toned images are only rejected as human portraits when `skin_ratio > 0.50` **and** produce classification confidence is weak (`confidence < 0.72` or `max_logit < 3.8`). Re-tested on `ds1_FreshApple_freshApple (108).jpg`: it now passes cleanly as `Apple` (`82.65%`), `fresh`, with Grad-CAM++ heatmap, Database Proof, and Gemini Vision visual factors.

9. **Path Traversal, Hardcoded Admin Passcode, Unauthenticated Delete, & Credential Exposure**
   - **Problem:** User-supplied `corrected_food_type`/`analysis_id` in `routes_feedback.py` and `full_path` in `main.py` lacked path-traversal confinement; `ADMIN_PASSCODE` was hardcoded in source code and docstrings; `DELETE /api/data/history` had no authentication; `Gemi_.txt` and `.env` lacked full ignore rules; `config.py` initially miscalculated `BACKEND_DIR` depth; and SQLAlchemy used deprecated `datetime.utcnow`.
   - **Where found:** `backend/app/utils/path_security.py`, `backend/app/main.py`, `backend/app/api/routes_feedback.py`, `backend/app/api/routes_data.py`, `backend/app/api/routes_analysis.py`, `backend/app/config.py`, `backend/app/db/models.py`, `.gitignore`, `backend/.gitignore`, `backend/.dockerignore`.
   - **Fix:** Added centralized `resolve_confined_path` and sanitizers, moved admin passcode to environment configuration with `hmac.compare_digest`, protected `DELETE /api/data/history` and `POST /api/training/curate-corrections`, added HTTP security headers and secret-redacting logging filters, fixed `BACKEND_DIR` depth in `config.py`, updated `models.py` to timezone-aware UTC, and sent Gemini API keys via `x-goog-api-key` headers only.

10. **Header Nav Wrapping & Redundant App Tour Controls**
    - **Problem:** Desktop header links wrapped onto two lines at `1440px`, and three separate `App Tour` triggers appeared at once in the workspace while the `App Tour` button on `/` did nothing.
    - **Where found:** `src/components/layout/MarketingLayout.tsx` and `src/components/common/WelcomeBanner.tsx`.
    - **Fix:** Made the desktop marketing header single-line with `whitespace-nowrap`, routed `/` welcome banner `App Tour` to `/app/analyze?tour=1`, and hid the duplicate banner tour button inside `/app/*`.

---

## 3. Frontend and UI/UX

- **Pages checked:** `/`, `/product`, `/how-it-works`, `/research`, `/about`, `/privacy`, `/app/food`, `/app/analyze`, `/app/results`, `/app/feedback`, `/app/settings`.
- **Broken buttons/features fixed:** Home banana preview image, `ThemeToggle` dark/light mode, `/` `App Tour` button, `/app/food` `View` row button and `Spoiled` filter tab, `/app/results` food correction flow and `Ask Gemini` button contrast, `/app/settings` unit/display toggles and dropdown chevron, and the freezing Guided App Tour.
- **Visual & responsive improvements:** Single-line desktop navbar at `1440px`, clean dark mode surface rendering, proper scientific notation without raw `$` signs, no page-level horizontal overflow on `390x844` mobile viewports, and clean `ResultComponents` cards for Gemini Vision optical factors and Arrhenius telemetry.
- **Unfinished / minor remaining items:**
  - `src/lib/supabase.ts` and `@supabase/supabase-js` are configured in `.env.local` for future cloud auth/storage but are not yet wired into UI pages (analysis history currently uses browser `localStorage` + backend SQLite).
  - The `"GitHub Repository"` links in `AboutPage.tsx` and `MarketingLayout.tsx` still point to generic `https://github.com` rather than a specific project repo URL.
  - On `390x844` mobile, `/app/food` uses horizontal scroll containers for the wide data table and filter bar (page itself has zero horizontal overflow).

---

## 4. Backend and API

- **What was tested:** Startup (`uvicorn`), `/api/health`, `/api/ml/health`, `/api/gemini/health`, `/api/analyze/image`, `/api/analyze/data`, `/api/analyze/multimodal`, `/api/analyze/history`, `/api/analyze/history/{id}`, `/api/analyze/gemini-insights`, `/api/data/inspect`, `/api/data/history`, `/api/feedback/comments`, `/api/feedback/correction`, `/api/training/status`, and `/api/training/curate-corrections`.
- **What was broken:** `POST /api/analyze/data` returned a placeholder stub instead of real telemetry analysis; `GET /api/analyze/history` endpoints were missing; `DELETE /api/data/history` was unauthenticated; `routes_feedback.py` had path traversal and a hardcoded passcode; `file_validation.py` could crash on `None` filenames; `config.py` resolved `BACKEND_DIR` one directory too high; and `backend/requirements.txt` omitted `openpyxl`.
- **What was repaired:** Implemented `perform_data_telemetry_analysis` (Arrhenius + Gemini), added history retrieval endpoints, secured all endpoints and filesystem paths, fixed `config.py`, eliminated `datetime.utcnow()` warnings, and added `openpyxl>=3.1.0` to `backend/requirements.txt`.
- **What remains:** `backend/app/services/supabase_service.py` remains a stub waiting for Supabase table schema/integration if cloud DB sync is desired later; `backend/app/utils/file_validation.py` + `routes_analysis.py` are fully operational.

---

## 5. Machine Learning

- **Models and pipelines tested:**
  - **Food Type Detector (V4):** `backend/models/food_detector_v4.pth` (EfficientNet-B0, 20 produce classes, CUDA `NVIDIA GeForce GTX 1650` & CPU shape `(1, 20)` verified).
  - **Freshness Classifier (v2):** `backend/models/freshness_model_v2.pth` (MobileNetV3-Large, `Fresh`, `Semi-fresh`/`Rotten`/`Adulterated` + Grad-CAM++ & LayerCAM).
  - **Neuro-Symbolic Rule Engine & Botanical Inspectors:** Potato sprouting/black scurf/greening and banana/mango/apple ripening spotting rules.
  - **Arrhenius Kinetic Fusion:** `ArrheniusFusionService` for temperature/humidity/storage-days scaling.
  - **Gemini Vision & Telemetry Integration:** `gemini-3.5-flash` (with automatic fallback chain) loaded securely via `Gemi_.txt`.
- **Model-loading & prediction workflows:** Successful. All checkpoints passed SHA-256 integrity checks (`V4`, `V2` backup, and `Freshness v2`). End-to-end inference on `Tomato` (`1.000` confidence) and `Apple` (`0.826` confidence, `fresh`, `0.95` score, `4–8 days`, Grad-CAM++ heatmap, Database Proof, and Gemini Vision optical breakdown) succeeded.
- **What was repaired:** Calibrated Check B in `backend/app/ml/food_detector.py` (`skin_ratio > 0.50` with `confidence < 0.72` or `max_logit < 3.8`) so red/warm-toned V4 produce (like Apples) are not falsely flagged as human portraits, and integrated Gemini Vision + telemetry enrichment with safe local fallback.
- **Limitations found:** Very low-resolution thumbnails (such as the `100x100` `public/samples/apple.jpg`) are intentionally rejected by the OOD/quality safeguard; live camera capture could not be physically tested in headless browser automation due to lack of a physical webcam stream.
- **Strict confirmation:** **No model retraining and no dataset modifications were performed** during this audit/repair (only read-only smoke verification of the curation/SFT export script was run earlier without altering model weights or datasets).

---

## 6. Testing Summary

| Test | Result | Details |
|---|---|---|
| Frontend build | PASS | `npm run lint` (`0` errors, 13 pre-existing hook/compiler warnings) and `npm run build` (`tsc -b && vite build`) succeeded in `1.06s`. |
| Backend startup | PASS | `uvicorn app.main:app --host 127.0.0.1 --port 8000` started cleanly and loaded V4 (20 classes) + MobileNetV3-Large v2 on CUDA. |
| API testing | PASS | **42/42** pytest tests passed (`test_health`, `test_data`, `test_analysis`, `test_cv_preprocessing`, `test_potato_analysis`, `test_gemini_security`) + live `/api/analyze/data`, `/api/analyze/multimodal`, `/api/analyze/history`, and `/api/analyze/gemini-insights` verified `200 OK`. |
| Database integration | PASS | SQLite (`backend/poothan.db`) verified reading/writing `analysis_records` and `feedback_comments` (`T13` + `/api/analyze/history` + `/api/feedback/comments`). |
| ML inference | PASS | **15/15** tests in `backend/tests/test_v4_integration.py` passed + live `ds1_FreshApple_freshApple (108).jpg` predicted `Apple`, `fresh`, `4–8 days`, with Grad-CAM++ heatmap, Database Proof, and `gemini-3.5-flash` visual factors. |
| UI interactions | PASS | Browser automation verified Home preview/slider/theme toggle, Marketing pages, `/app/food` sample loading/tabs/search/View, `/app/analyze` Upload/Camera tabs, `/app/results` Ask Gemini + correction toggle, `/app/feedback` tabs/search, and `/app/settings` controls. |
| Responsive testing | PASS | Verified at `1440x900` desktop and `390x844` mobile across `/`, `/app/food`, `/app/analyze`, and `/app/feedback` with zero page-level horizontal overflow. |
| End-to-end testing | PASS | Live upload on `/app/analyze` -> `/api/analyze/image` (`200`) -> `/app/results` -> `/api/analyze/gemini-insights` (`200`) verified; physical live webcam feed was not tested (BLOCKED for physical hardware in headless browser, though camera-unavailable UI fallback rendered cleanly). |
| Security checks | PASS | Verified `Gemi_.txt` & `.env` ignored by Git, raw key never exposed in API/logs/UI, path traversal blocked (`serve_spa`, `submit_correction`, `resolve_confined_path`), admin auth enforced on `DELETE /api/data/history` and `/api/training/curate-corrections`, and HTTP security headers present. |

---

## 7. Files and Folders Removed

### Permanently Removed (Starter Leftovers, Empty Stubs, & Build Caches)
- `src/App.css` — Unused default Vite starter stylesheet (never imported anywhere); safe to remove.
- `src/assets/react.svg`, `src/assets/vite.svg`, `src/assets/hero.png` (and empty `src/assets/` folder) — Unused Vite template assets with zero references; safe to remove.
- `dev-dist/` — Temporary Vite PWA dev-mode cache directory (`devOptions.enabled: false`); safe to remove.
- `backend/app/dependencies.py` and `backend/app/api/routes_files.py` — 0-byte empty placeholder files with zero imports; safe to remove.
- Empty `src/components/history/` and `src/components/workflow/` directories (after archiving their unused files).
- Unused npm dependencies `recharts` and `framer-motion` (41 packages removed via `npm uninstall`, zero imports in `src/`).

### Moved Safely to Archive (Not Deleted)
- Moved 10 unreferenced legacy v1 UI components to `archive/legacy_frontend/`:  
  `AppLayout.tsx`, `MobileNav.tsx`, `Navbar.tsx`, `CameraCapture.tsx`, `DataUploader.tsx`, `ImageUploader.tsx`, `InputMethodCard.tsx`, `HistoryItem.tsx`, `GuidedTourModal.tsx`, `PipelineFlowCanvas.tsx`.
- Moved 2 one-off dataset copy scripts from `backend/` to `scripts/archive/`:  
  `add_fresh_grapes.py`, `copy_grapes.py`.

---

## 8. Files and Folders Added or Modified

- **Frontend Fixes & Optimization:**
  - `src/index.css` & `vite.config.ts` — Scoped Tailwind v4 scanning to `src/`, fixed dark-mode CSS specificity, and expanded watcher ignore list.
  - `src/pages/Home.tsx`, `src/pages/marketing/HowItWorksPage.tsx`, `src/pages/marketing/ResearchPage.tsx` — Fixed broken banana hero image (`/proofs/banana_fresh.jpg`), replaced raw `$` math syntax with clean Unicode symbols, and updated class count label (`20 Classes`).
  - `src/components/layout/MarketingLayout.tsx`, `src/components/layout/AppWorkspaceLayout.tsx`, `src/components/common/WelcomeBanner.tsx`, `src/components/tour/AutomatedAppTour.tsx` — Fixed single-line desktop nav wrapping, eliminated the infinite scroll loop in the guided tour, and made tour triggers consistent.
  - `src/types/index.ts`, `src/context/AppContext.tsx`, `src/pages/workspace/MyFood.tsx`, `src/pages/Results.tsx`, `src/components/results/ResultComponents.tsx`, `src/components/ui/Button.tsx`, `src/pages/Analyze.tsx`, `src/pages/Settings.tsx` — Fixed `View` history loading, added `Spoiled` filter tab, fixed empty-state metric (`—`), removed direct state mutation, wired all Settings toggles/units, rendered Gemini `visualFactors` & `environmentalFactors`, added `Ask POOTHAN Gemini AI`, and polished button contrast/select styling.
- **Backend Security, API, & Gemini Integration:**
  - Added `backend/app/utils/path_security.py`, `backend/app/services/gemini_credentials.py`, `backend/app/services/gemini_service.py`, `backend/app/api/routes_training.py`, `backend/scripts/gemini_train_pipeline.py`, `backend/tests/test_gemini_security.py`, and `backend/.dockerignore`.
  - Updated `backend/app/config.py`, `backend/app/utils/logging.py`, `backend/app/utils/file_validation.py`, `backend/app/main.py`, `backend/app/db/models.py`, `backend/app/api/routes_analysis.py`, `backend/app/api/routes_data.py`, `backend/app/api/routes_feedback.py`, `backend/app/api/routes_health.py`, `backend/app/services/analysis_service.py`, `backend/app/ml/food_detector.py`, `backend/app/ml/metric_learning.py`, `backend/requirements.txt`, `.gitignore`, `backend/.gitignore`, `backend/.env`, `backend/.env.example`.

---

## 9. Remaining Problems

1. **Pre-existing ESLint/Oxlint Warnings (13 warnings, 0 errors):** `oxlint` reports non-blocking React Compiler / hook-dependency hints (`set-state-in-effect` and `exhaustive-deps`) in `InstallPrompt.tsx`, `WelcomeBanner.tsx`, `AutomatedAppTour.tsx`, `FeedbackHub.tsx`, `Analyze.tsx`, and `AppContext.tsx` (plus archived legacy files). None cause runtime failures, and they were left minimal to avoid invasive refactors.
2. **Large Frontend JS Bundle Chunk Warning:** `vite build` notes `dist/assets/index-*.js` is `558.73 kB` (>500 kB threshold); route-level `React.lazy()` code splitting can reduce initial bundle size in a future optimization pass.
3. **Physical Camera Stream Untested in Headless Browser:** Headless browser automation verified the `"Live Camera"` UI tab and fallback handling, not a live physical hardware webcam stream.
4. **External Placeholders:** `AboutPage.tsx` and `MarketingLayout.tsx` link `"GitHub Repository"` to `https://github.com`, and `supabase_service.py` / `src/lib/supabase.ts` remain unused placeholders until a Supabase schema is provisioned.

---

## 10. How to Run POOTHAN

### Start the Backend
```powershell
cd backend
.\venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

### Start the Frontend
```powershell
npm run dev
```

### Run Tests
```powershell
# Backend unit, CV, security, and Gemini API tests
cd backend
.\venv\Scripts\python.exe -m pytest tests/ --ignore=tests/test_v4_integration.py -v

# Live V4 integration suite (requires backend running on 127.0.0.1:8000)
.\venv\Scripts\python.exe tests\test_v4_integration.py

# Frontend linter
cd ..
npm run lint
```

### Build the Production Version
```powershell
npm run build
```

---

## 11. Final Bill — Work Completed

| Work completed | What was done |
|---|---|
| Bug fixing | Fixed 10 verified issues across build tooling, guided tour hang, dark mode CSS, broken image, raw math text, MyFood View/filters, Results mutation/buttons, V4 portrait filter, and security/paths |
| Frontend | Repaired navigation wrapping, tour scroll loop, dark mode, MyFood View & Spoiled tab, Results Gemini Q&A & optical cards, and wired Settings controls |
| Backend | Added `GET /api/analyze/history` endpoints, replaced data-only stub with Arrhenius + Gemini analysis, added `routes_training.py`, secured all file paths and admin routes |
| ML pipeline | Verified V4 (`20` classes) + MobileNetV3-Large v2 (`SHA-256` intact, no retraining/dataset changes) and calibrated Check B logit/skin-tone gate for red/warm produce |
| Testing | Executed **42** pytest unit/security tests (`42/42` passed), **15** live V4 integration tests (`15/15` passed), `oxlint` (`0` errors), `tsc -b && vite build`, live Apple/Data/Multimodal/Gemini API checks, and live desktop + mobile browser verification |
| Cleanup | Removed 7 unused starter/empty/cache items, safely archived 10 legacy UI components and 2 ad-hoc scripts |
| Optimization | Removed `recharts` and `framer-motion` (41 unused npm packages) and fixed Tailwind v4 scanning so `vite build` runs in `1.06s` |

### FINAL VERDICT

- **What was wrong with POOTHAN?**  
  Tailwind v4 scanned 100,000+ dataset files causing builds to hang, the Guided App Tour triggered an infinite scroll loop that froze the browser, dark mode specificity was broken, the home banana image was missing, raw `$` LaTeX strings appeared on pages, `My Food` "View" buttons did not load clicked items, V4 red produce was over-filtered by a V2-era skin-tone logit check, and several backend paths/admin controls were unguarded.
- **What has been fixed?**  
  All 10 confirmed functional, build, ML-gating, UI/UX, and security issues listed above have been repaired and verified with tests.
- **What is working now?**  
  Frontend dev and production builds, dark/light theming, marketing and workspace pages, SQLite and browser history, image/data/multimodal inference with PyTorch V4 + Freshness v2 + Grad-CAM++ + Arrhenius kinetics + live Gemini Vision & Q&A, and all security/path protections.
- **What still needs attention?**  
  Optional route-level code splitting for the 558 kB JS bundle, replacing the generic `https://github.com` footer link if a public repo exists, physical webcam testing on a real device, and configuring a Supabase table schema if cloud sync is desired later.
- **Is POOTHAN ready?**  
  **Yes** — POOTHAN is clean, secure, verified, and ready for normal development, live demonstration, and deployment.
