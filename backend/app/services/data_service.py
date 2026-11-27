import pandas as pd
import io
import os
from typing import List, Dict, Any
from app.schemas.data import DataInspectionResult, ColumnStats
from app.services.mat_service import inspect_mat_file

def _get_column_stats(df: pd.DataFrame) -> List[ColumnStats]:
    stats = []
    for col in df.columns:
        col_type = str(df[col].dtype)
        missing = int(df[col].isna().sum())
        
        stat = ColumnStats(
            name=str(col),
            type=col_type,
            missing_count=missing
        )
        
        if pd.api.types.is_numeric_dtype(df[col]):
            stat.mean = float(df[col].mean()) if not pd.isna(df[col].mean()) else None
            stat.min = float(df[col].min()) if not pd.isna(df[col].min()) else None
            stat.max = float(df[col].max()) if not pd.isna(df[col].max()) else None
        else:
            stat.unique_count = int(df[col].nunique())
            
        stats.append(stat)
    return stats

def inspect_data_file(file_bytes: bytes, filename: str) -> DataInspectionResult:
    """
    Inspects tabular (CSV, XLSX) or MAT data files and extracts structure/metadata.
    Does NOT infer column meanings or guess contents.
    """
    ext = os.path.splitext(filename)[1].lower()
    size = len(file_bytes)
    
    result = DataInspectionResult(
        filename=filename,
        extension=ext,
        size_bytes=size,
        detected_format="unknown"
    )

    if ext == '.mat':
        result.detected_format = "MATLAB Data"
        try:
            result.mat_variables = inspect_mat_file(file_bytes)
        except Exception as e:
            result.notes = [f"Failed to parse MAT file: {str(e)}"]
        return result

    # Handle tabular data (pandas)
    try:
        if ext == '.csv':
            result.detected_format = "CSV"
            df = pd.read_csv(io.BytesIO(file_bytes))
        elif ext in ['.xlsx', '.xls']:
            result.detected_format = "Excel"
            xl = pd.ExcelFile(io.BytesIO(file_bytes))
            result.sheet_names = xl.sheet_names
            # Read first sheet for preview
            df = pd.read_excel(xl, sheet_name=0)
        else:
            result.notes = [f"Unsupported tabular format: {ext}"]
            return result
            
        # Extract basic DataFrame stats
        result.row_count = len(df)
        result.column_count = len(df.columns)
        result.columns = list(df.columns.astype(str))
        
        numeric_cols = df.select_dtypes(include='number').columns.tolist()
        result.numeric_columns = [str(c) for c in numeric_cols]
        
        non_numeric_cols = df.select_dtypes(exclude='number').columns.tolist()
        result.non_numeric_columns = [str(c) for c in non_numeric_cols]
        
        result.column_stats = _get_column_stats(df)
        
    except Exception as e:
        result.notes = [f"Failed to parse data file: {str(e)}"]
        
    return result
