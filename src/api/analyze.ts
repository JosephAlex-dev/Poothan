// ============================================================
// POOTHAN — Analysis API Service
// Future endpoints: POST /api/analyze/image
//                   POST /api/analyze/data
//                   POST /api/analyze/multimodal
//
// Currently returns isolated mock data.
// Replace mock branches with real apiClient calls when
// FastAPI backend is ready.
// ============================================================

import type { AnalysisInput, AnalysisResult } from '../types'
import { apiClient } from './client'

// ------ Image-only analysis ------
export async function analyzeImage(_input: AnalysisInput): Promise<AnalysisResult> {
  let fileToUpload: File | Blob;
  
  if (_input.imageFile) {
    fileToUpload = _input.imageFile;
  } else if (_input.capturedImageDataUrl) {
    const res = await fetch(_input.capturedImageDataUrl);
    fileToUpload = await res.blob();
  } else {
    throw new Error('No image provided for analysis.');
  }
  
  const formData = new FormData();
  formData.append('image', fileToUpload, _input.imageFile?.name || 'camera_capture.jpg');
  
  const response = await apiClient.post<AnalysisResult>('/api/analyze/image', formData);
  const data = response.data;
  
  // Normalize confidence (0-1 to 0-100)
  if (data.confidence !== undefined && data.confidence <= 1.0) {
    data.confidence = Math.round(data.confidence * 100);
  }

  // Preserve user's input image URL for side-by-side display
  if (!data.inputImageUrl) {
    if (_input.capturedImageDataUrl) {
      data.inputImageUrl = _input.capturedImageDataUrl;
    } else if (_input.imageFile) {
      data.inputImageUrl = URL.createObjectURL(_input.imageFile);
    }
  }
  
  return data;
}

// ------ Data-only analysis ------
export async function analyzeData(_input: AnalysisInput): Promise<AnalysisResult> {
  if (!_input.dataFile) {
    throw new Error('No data file provided for analysis.');
  }
  const formData = new FormData();
  formData.append('data', _input.dataFile);
  const response = await apiClient.post<AnalysisResult>('/api/analyze/data', formData);
  return response.data;
}

// ------ Multimodal analysis (image + data) ------
export async function analyzeMultimodal(_input: AnalysisInput): Promise<AnalysisResult> {
  let fileToUpload: File | Blob;
  if (_input.imageFile) {
    fileToUpload = _input.imageFile;
  } else if (_input.capturedImageDataUrl) {
    const res = await fetch(_input.capturedImageDataUrl);
    fileToUpload = await res.blob();
  } else {
    throw new Error('No image provided for multimodal analysis.');
  }

  const formData = new FormData();
  formData.append('image', fileToUpload, _input.imageFile?.name || 'camera_capture.jpg');
  if (_input.dataFile) {
    formData.append('data', _input.dataFile);
  }

  const response = await apiClient.post<AnalysisResult>('/api/analyze/multimodal', formData);
  const data = response.data;
  if (data.confidence !== undefined && data.confidence <= 1.0) {
    data.confidence = Math.round(data.confidence * 100);
  }
  return data;
}

// ------ Route dispatcher ------
export async function runAnalysis(input: AnalysisInput): Promise<AnalysisResult> {
  switch (input.mode) {
    case 'image-only':   return analyzeImage(input)
    case 'data-only':    return analyzeData(input)
    case 'multimodal':   return analyzeMultimodal(input)
    default:             return analyzeImage(input)
  }
}

