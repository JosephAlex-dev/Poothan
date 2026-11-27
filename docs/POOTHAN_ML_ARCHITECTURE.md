# POOTHAN — Multimodal Machine Learning Architecture Specification

**Project:** POOTHAN — See Freshness. Predict Shelf Life  
**Document Purpose:** Workstream D — Technical Blueprint for Future Multimodal Deep Learning  
**Status:** Architecture Blueprint (Non-Invasive Planning Phase)  
**Date:** November 2026  

---

## 1. Architectural Philosophy: Simplicity Before Complexity

A core finding of the POOTHAN system audit is that **complex neural architectures cannot compensate for missing or synthetic ground truth**. 

Therefore, POOTHAN adopts a strict, phased evolution:
1. **Phase A (Simple Baseline Anchor — Rule 4):** Establish isolated single-modality baselines:
   - A standard Gradient-Boosted Tree model (LightGBM / CatBoost) trained strictly on structured agricultural inspection and environmental variables.
   - A lightweight CNN (`MobileNetV3-Large`) trained strictly on visual images.
   - A dummy baseline predicting the training mean days per category.
2. **Phase B (Late Fusion Multimodal Architecture):** Concurrently project visual, agricultural inspection, and environmental embeddings into a unified latent space.
3. **Phase C (Physics-Guided Inductive Bias):** Constrain neural predictions with biochemical Arrhenius degradation kinetics to guarantee physical plausibility under temperature stress.

---

## 2. End-to-End Multimodal System Architecture

```mermaid
flowchart TD
    subgraph InputTier [Multi-Source Data Ingestion]
        Img["Produce RGB Photo<br/>(224 x 224 x 3)"]
        Tab["Structured Inspection Data<br/>(agricultural_inspection_schema.json)"]
        Env["Environmental Storage Logs<br/>(Temp °C, RH %, Days Elapsed, Ethylene ppm)"]
    end

    subgraph BranchVision [Branch 1: Visual Feature Extractor]
        Backbone["Pretrained Vision Backbone<br/>(MobileNetV3-Large / EfficientNet-B0)"]
        GAP["Global Average Pooling Layer"]
        VisDense["Dense Projection + LayerNorm + Swish"]
        VisEmb["Visual Embedding Vector<br/>(d_v = 256)"]
    end

    subgraph BranchInspection [Branch 2: Agricultural Inspection Network]
        CatEmbed["Entity Embeddings (Cultivar, Region, Inspector)"]
        ContNorm["Robust Scaler (Firmness N, Weight g, Brix)"]
        CVFeats["OpenCV Color/Texture Descriptors (19-d)"]
        TabMLP["2-Layer MLP (Swish, Dropout 0.15)"]
        TabEmb["Inspection Embedding Vector<br/>(d_t = 128)"]
    end

    subgraph BranchEnv [Branch 3: Environmental Telemetry Network]
        EnvInputs["Mean Temp, Thermal Sum (°C·days), RH %, Ethylene"]
        EnvMLP["Dense Layer + LayerNorm"]
        EnvEmb["Environmental Embedding Vector<br/>(d_e = 64)"]
    end

    subgraph FusionTier [Multimodal Fusion Core]
        CrossAttn["Cross-Attention / Gated Multi-Head Fusion<br/>H = CrossAttention(VisEmb, [TabEmb || EnvEmb])"]
        LatentRep["Unified Multimodal Latent Vector<br/>z = Dense(Concat[H, VisEmb]) (d = 256)"]
    end

    subgraph MultiTaskHeads [Multi-Task Prediction Heads]
        HeadSpecies["Head 1: Produce Identifier<br/>Linear(256, 20) -> Softmax"]
        HeadFresh["Head 2: Freshness Stage<br/>Linear(256, 3) -> Softmax (Fresh / Semi-fresh / Rotten)"]
        HeadSafety["Head 3: Adulteration / Toxicity Alert<br/>Linear(256, 1) -> Sigmoid (P_hazard)"]
        HeadRSL["Head 4: Calibrated Shelf-Life Regression<br/>Quantile MLP -> [q0.10, q0.50, q0.90] (Days)"]
    end

    subgraph Explainability [Transparent Explainability Engine]
        GradCAM["Visual Hotspot Map: Grad-CAM++"]
        SHAP["Tabular Attribution: TreeSHAP / Integrated Gradients"]
    end

    Img --> Backbone --> GAP --> VisDense --> VisEmb
    Tab --> CatEmbed & ContNorm & CVFeats --> TabMLP --> TabEmb
    Env --> EnvInputs --> EnvMLP --> EnvEmb

    VisEmb & TabEmb & EnvEmb --> CrossAttn --> LatentRep

    LatentRep --> HeadSpecies
    LatentRep --> HeadFresh
    LatentRep --> HeadSafety
    LatentRep --> HeadRSL

    VisEmb -.-> GradCAM
    TabEmb -.-> SHAP
```

---

## 3. Detailed Component Specifications

### Branch 1: Visual Optical Stream
- **Backbone:** `MobileNetV3-Large` (or `EfficientNet-B0`).
- **Input Dimensions:** Tensor $\mathbf{X}_{\text{vis}} \in \mathbb{R}^{3 \times 224 \times 224}$.
- **Preprocessing:** Lanczos-4 anti-aliasing upscaling, LAB CLAHE contrast restoration, ImageNet normalization.
- **Representation:** Penultimate global average pooled feature map projected via a linear layer with LayerNorm:
  $$\mathbf{v} = \text{Swish}\left(\text{LN}\left(\mathbf{W}_v \cdot \text{GAP}\left(f_{\text{backbone}}(\mathbf{X}_{\text{vis}})\right) + \mathbf{b}_v\right)\right) \in \mathbb{R}^{256}$$
- **Hardware Footprint:** Peak VRAM $\approx 1.2\text{ GB}$ at batch size $16$ under mixed precision (`torch.amp`).

### Branch 2: Structured Agricultural Inspection Stream
- **Input Data:** Conforms strictly to [`agricultural_inspection_schema.json`](file:///d:/Joseph%20s%20Files/Research/POOTHAN%20%E2%80%94%20See%20Freshness.%20Predict%20Shelf%20Life/agricultural_inspection_schema.json).
- **Categorical Handling:** Low-dimensional entity embeddings:
  - Cultivar / Variety ($d=8$).
  - Manual firmness class ($d=4$).
  - Finger breakability / Crispness ($d=4$).
  - Shake sound test ($d=4$).
- **Continuous Physical Measurements:**
  - Penetrometer firmness ($N$), analytical mass ($g$), refractometer ($^\circ\text{Brix}$), moisture loss ($\%$). Normalized via `RobustScaler` (median / IQR centering).
- **Classical OpenCV Visual Descriptors:**
  - 19-dimensional hand-engineered color and textural feature vector ($\mathbf{x}_{\text{cv}}$) extracted by [`rule_engine.py`](file:///d:/Joseph%20s%20Files/Research/POOTHAN%20%E2%80%94%20See%20Freshness.%20Predict%20Shelf%20Life/backend/app/services/rule_engine.py). Acts as an explicit inductive bias to prevent deep net color confusion.
- **Projection:**
  $$\mathbf{u} = \text{MLP}_{\text{inspection}}\left([\mathbf{e}_{\text{cat}} \,\|\, \mathbf{x}_{\text{cont}} \,\|\, \mathbf{x}_{\text{cv}}]\right) \in \mathbb{R}^{128}$$

### Branch 3: Environmental Telemetry Stream
- **Input Data:**
  - Ambient temperature ($T_{\text{ambient}}$ in $^\circ\text{C}$).
  - Relative humidity ($\text{RH}$ in $\%$).
  - Storage duration ($t_{\text{storage}}$ in days).
  - Thermal dose accumulation ($D_{\text{thermal}} = \int \max(0, T - T_{\text{base}})\,dt$).
  - Ethylene gas concentration ($ppm$).
- **Projection:**
  $$\mathbf{w} = \text{Swish}\left(\text{LN}\left(\mathbf{W}_e \cdot \mathbf{x}_{\text{env}} + \mathbf{b}_e\right)\right) \in \mathbb{R}^{64}$$

### Fusion Tier: Cross-Attention & Gated Aggregation
Rather than naive concatenation, the visual embedding queries the combined inspection and environmental feature context via scaled dot-product cross-attention:
$$\mathbf{K}, \mathbf{V} = \mathbf{W}_k [\mathbf{u} \,\|\, \mathbf{w}], \quad \mathbf{W}_v [\mathbf{u} \,\|\, \mathbf{w}]$$
$$\mathbf{Q} = \mathbf{W}_q \mathbf{v}$$
$$\mathbf{H} = \text{Softmax}\left(\frac{\mathbf{Q} \mathbf{K}^T}{\sqrt{d_k}}\right) \mathbf{V}$$
$$\mathbf{z} = \text{Swish}\left(\mathbf{W}_{\text{fuse}} [\mathbf{v} \,\|\, \mathbf{H}] + \mathbf{b}_{\text{fuse}}\right) \in \mathbb{R}^{256}$$

---

## 4. Multi-Task Objective & Physics-Guided Loss Formulation

The network is optimized end-to-end using a joint multi-task loss combining classification, continuous quantile regression, and biochemical Arrhenius physics regularization:

$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{species}} + \alpha \mathcal{L}_{\text{freshness}} + \beta \mathcal{L}_{\text{hazard}} + \gamma \mathcal{L}_{\text{RSL}} + \lambda \mathcal{L}_{\text{Arrhenius}}$$

Where:
1. **$\mathcal{L}_{\text{species}}$ (Cross-Entropy):** Standard 20-class botanical classification loss.
2. **$\mathcal{L}_{\text{freshness}}$ (Focal Loss):** 3-class biological freshness loss (`Fresh`, `Semi-fresh`, `Rotten`), addressing class imbalance during early decay.
3. **$\mathcal{L}_{\text{hazard}}$ (Binary Cross-Entropy):** Orthogonal detection head outputting probability of chemical adulteration or severe toxic greening.
4. **$\mathcal{L}_{\text{RSL}}$ (Pinball / Quantile Loss):** Enables the model to predict median shelf life ($\hat{y}_{0.50}$) along with lower and upper confidence bounds ($\hat{y}_{0.10}, \hat{y}_{0.90}$):
   $$\mathcal{L}_{\text{pinball}}(y, \hat{y}_q) = \max\left(q(y - \hat{y}_q), \; (1-q)(\hat{y}_q - y)\right)$$
5. **$\mathcal{L}_{\text{Arrhenius}}$ (Physics Inductive Bias Regularizer):** Penalizes models whose shelf-life predictions violate the Arrhenius reaction rate relation with respect to temperature:
   $$\mathcal{L}_{\text{Arrhenius}} = \left\| \frac{\partial \hat{y}}{\partial T} - \left(-\frac{E_a}{R T^2} \hat{y}\right) \right\|^2$$
   This prevents the neural network from predicting absurd non-physical behaviors (such as produce surviving longer under high thermal stress).

---

## 5. Data Prerequisites by Subsystem

| Subsystem / Branch | Minimum Required Training Data | Status in Current Repository | Blocking Dependency |
| :--- | :--- | :--- | :--- |
| **Vision Branch** | $\ge 500$ images per crop across 3 clean freshness stages. | **PARTIALLY AVAILABLE** (AgriFreshNET 8 crops clean; internet 20-crop merged data needs deduplication). | Independent test split needed. |
| **Inspection Branch** | $\ge 200$ structured records with manual firmness ratings, breakability checks, and weight data. | **NOT AVAILABLE** (Schema defined in `agricultural_inspection_schema.json`, but physical logs not yet recorded). | Field data collection needed. |
| **Environmental Branch** | Time-series temperature and RH paired with real storage lots. | **NOT AVAILABLE** (Only synthetic simulations exist in Dataset 2). | IoT chamber sensor logs needed. |
| **RSL Regression Head** | Longitudinal time-series tracking identical specimens until terminal loss of marketability ($Y = T_{\text{unmarketable}} - t$). | **NOT AVAILABLE** (Table II was a synthetic demonstration placeholder). | Execution of [`POOTHAN_DATA_COLLECTION_PROTOCOL.md`](file:///d:/Joseph%20s%20Files/Research/POOTHAN%20%E2%80%94%20See%20Freshness.%20Predict%20Shelf%20Life/POOTHAN_DATA_COLLECTION_PROTOCOL.md). |
