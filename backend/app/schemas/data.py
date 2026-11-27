from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel

class ColumnStats(BaseModel):
    name: str
    type: str  # 'numeric', 'categorical', 'datetime', etc.
    missing_count: int
    mean: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    unique_count: Optional[int] = None

class DataInspectionResult(BaseModel):
    filename: str
    extension: str
    size_bytes: int
    detected_format: str
    
    # For tabular data (CSV, Excel)
    sheet_names: Optional[List[str]] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    columns: Optional[List[str]] = None
    numeric_columns: Optional[List[str]] = None
    non_numeric_columns: Optional[List[str]] = None
    column_stats: Optional[List[ColumnStats]] = None
    
    # For MAT files
    mat_variables: Optional[List[Dict[str, str]]] = None  # name, type/shape
    
    # Generic warnings/notes
    notes: Optional[List[str]] = None
