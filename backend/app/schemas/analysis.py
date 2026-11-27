from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field
from pydantic import BaseModel
from datetime import datetime

class ShelfLifeEstimate(BaseModel):
    minDays: int
    maxDays: int
    unit: Literal['days', 'hours', 'weeks']
    isEstimate: Literal[True] = True

class VisualFactors(BaseModel):
    colorCondition: Optional[str] = None
    textureCondition: Optional[str] = None
    surfaceCondition: Optional[str] = None
    overallVisualNote: Optional[str] = None

class FactorValueUnit(BaseModel):
    value: float
    unit: str
    note: Optional[str] = None

class EnvironmentalFactors(BaseModel):
    temperature: Optional[FactorValueUnit] = None
    humidity: Optional[FactorValueUnit] = None
    storageDuration: Optional[FactorValueUnit] = None
    storageEnvironment: Optional[str] = None

class PredictionFactor(BaseModel):
    name: str
    value: Optional[str | float] = None
    unit: Optional[str] = None
    status: Optional[Literal['positive', 'neutral', 'negative', 'unknown']] = 'unknown'
    note: Optional[str] = None

class DatabaseProof(BaseModel):
    referenceImageUrl: str
    datasetName: str
    sampleId: str
    exemplarCategory: str
    conditionLabel: str
    similarityScore: float
    description: str
    morphologicalMarkers: Optional[List[str]] = None

class AnalysisResult(BaseModel):
    id: str
    timestamp: str
    foodType: Optional[str] = None
    foodTypeConfidence: Optional[float] = None
    freshnessStage: Literal['fresh', 'semi-fresh', 'deteriorating', 'spoiled', 'unknown']
    freshnessScore: Optional[float] = None
    estimatedShelfLife: Optional[ShelfLifeEstimate] = None
    confidence: float
    confidenceLevel: Literal['high', 'moderate', 'low', 'insufficient']
    inputSources: List[Literal['image', 'data', 'multimodal', 'camera']]
    analysisMode: Literal['image-only', 'data-only', 'multimodal']
    visualFactors: Optional[VisualFactors] = None
    environmentalFactors: Optional[EnvironmentalFactors] = None
    predictedFactors: Optional[List[PredictionFactor]] = None
    summaryExplanation: str
    detailedExplanation: Optional[str] = None
    whyThisResult: Optional[List[str]] = None
    limitations: Optional[List[str]] = None
    recommendation: Optional[str] = None
    modelVersion: Optional[str] = None
    backendVersion: Optional[str] = None
    classProbabilities: Optional[Dict[str, float]] = None
    databaseProof: Optional[DatabaseProof] = None
    inputImageUrl: Optional[str] = None
    heatmapImageUrl: Optional[str] = None
    gradcamMetadata: Optional[Dict[str, Any]] = None
    isMockData: bool

