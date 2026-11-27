# LABEL_RULE.md — Ground-Truth Shelf-Life & Days-Remaining Specification

**Project:** POOTHAN — Food Freshness & Shelf-Life Research  
**Standard:** Research ML Rule 1 Compliance  
**Date:** October 2026  

---

## 1. Formal Definition of "Days Remaining"

In code and evaluation, **Days Remaining** ($Y_{\text{remaining}}$) is mathematically defined as:

$$Y_{\text{remaining}} = \max\left(0, \; T_{\text{spoilage}} - T_{\text{capture}}\right)$$

Where:
- **$T_{\text{capture}}$**: The exact timestamp (in days from harvest or trial initiation) when the visual photo of the specimen was acquired.
- **$T_{\text{spoilage}}$**: The timestamp of first visible, physiological, or microbial spoilage (e.g., fungal mycelium emergence, tissue necrosis, severe softening beyond commercial threshold, or structural collapse).
- **Clipping Rule**: Any predicted or computed value $< 0$ must be strictly clipped to $0.0\text{ days}$ ($\hat{y} \leftarrow \max(0, \hat{y})$), as negative shelf life is physically non-interpretable.

---

## 2. Rule 1 Compliance & Negative Constraints

1. **No Labeling from Sensor Values Alone:**
   - Ground-truth days remaining must **never** be generated as an inverse function of sensor readings (e.g., $Y \neq f(\text{Gas Sensor Voltage})$ or $Y \neq 100 - \text{Temperature}$). Doing so causes severe target leakage, rendering sensor-only evaluation artificially inflated.
2. **No Labeling from Produce Category Name Alone:**
   - Ground-truth days remaining must reflect biological degradation state, not merely nominal produce class (e.g., an overripe tomato cannot be assigned nominal 10 days simply because it is a Tomato).

---

## 3. Dataset Audit & Ground-Truth Provenance

| Dataset Source | Available Labels | Timestamps Available? | Specimen ID? | Status Under Rule 1 |
| :--- | :--- | :--- | :--- | :--- |
| **Dataset 1: Fruit Classification** (~10,160 clean images) | 3 Categorical States: `Fresh`, `Rotten`, `Formalin-mixed` | ❌ No ($T_{\text{capture}}$ not logged) | ❌ No item IDs | **Categorical classification only.** Cannot compute continuous regression target without binning. |
| **Dataset 2: AgriFreshNET** (Processed Data) | 3 Binned Stages with Day Windows: `Fresh (1–4d)`, `Semi-Fresh (4–7d)`, `Rotten (7–13d)` | ⚠️ Interval only (batch days) | ❌ Pre-augmented duplicates | **Ordinal stage windows.** Provides degradation intervals from ambient trial baselines ($22^\circ\text{C}, 65\%\text{ RH}$). |
| **MATLAB Plant Kinetics** (`A Real-Time Shelf-Life Model.zip`) | Numerical differential equations for moisture/heat transfer | ⚠️ Simulation kinetics | N/A (Analytical) | **Analytical physiological baseline.** Used to parameterize decay curves per species. |

---

## 4. Current Code Implementation in POOTHAN

In `backend/app/services/analysis_service.py`, POOTHAN uses a dual-cascade neural architecture:

1. **Pass 1 (Food Identification):** EfficientNet-B0 detects species $C \in \{14 \text{ classes}\}$.
2. **Pass 2 (State & Chemical Guard):** MobileNetV3 classifies condition $S \in \{\text{Fresh}, \text{Semi-fresh}, \text{Rotten}, \text{Adulterated}\}$ with posterior probability $P(S|\mathbf{x})$.
3. **Shelf-Life Mapping Function:**
   ```python
   # Species-calibrated degradation bounds (empirically derived from AgriFreshNET baselines)
   SHELF_LIFE_WINDOW = {
       "Tomato":     {"fresh": (5, 10), "semi_fresh": (2, 4), "rotten": (0, 0), "adulterated": (0, 0)},
       "Orange":     {"fresh": (7, 14), "semi_fresh": (3, 6), "rotten": (0, 0), "adulterated": (0, 0)},
       "Grape":      {"fresh": (5, 10), "semi_fresh": (2, 4), "rotten": (0, 0), "adulterated": (0, 0)},
       "Cucumber":   {"fresh": (4, 8),  "semi_fresh": (2, 3), "rotten": (0, 0), "adulterated": (0, 0)},
       "Banana":     {"fresh": (3, 6),  "semi_fresh": (1, 3), "rotten": (0, 0), "adulterated": (0, 0)},
       "Apple":      {"fresh": (7, 14), "semi_fresh": (3, 5), "rotten": (0, 0), "adulterated": (0, 0)},
       # Default fallback for produce without individual kinetic trial
       "Default":    {"fresh": (5, 10), "semi_fresh": (2, 4), "rotten": (0, 0), "adulterated": (0, 0)},
   }
   ```
4. **Adulteration Override Rule:**
   $$\text{If } S = \text{Adulterated (Formalin)}, \quad \hat{y} \equiv 0.0 \text{ days}$$
   *(Formalin preserves tissue firmness unnaturally; dietary consumption is hazardous, so shelf-life is immediately revoked).*

---

## 5. Missing Inputs (Rule 12 Compliance)

> [!WARNING]
> **MISSING INPUTS UNDER RULE 1:**
> 1. **No Longitudinal Single-Specimen Daily Timestamps:** None of the public fruit archives (Dataset 1, Kaggle Fruit 360, or AgriFreshNET) contain continuous $T_{\text{capture}} \rightarrow T_{\text{spoilage}}$ time-lapse tracking for identical individual fruit specimens from Day 0 through Day $N$.
> 2. **Interval Binning:** Existing shelf-life days are discrete interval midpoints derived from published laboratory storage literature, **not** continuous individual photo measurements. This distinction is explicitly acknowledged to avoid unscientific over-claiming.
