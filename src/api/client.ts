// ============================================================
// POOTHAN — Axios HTTP Client
// Base client for future FastAPI backend integration.
// Set VITE_API_URL in .env to point to your FastAPI server.
// ============================================================

import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 75000, // 75s to allow Render free tier cold-start wakeups
  headers: {
    'Accept': 'application/json',
  },
})

// Request interceptor — attach auth tokens here when ready
apiClient.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error),
)

// Response interceptor — normalise errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    let message =
      error.response?.data?.detail ??
      error.response?.data?.message ??
      error.message ??
      'An unexpected error occurred.'
      
    if (typeof message === 'string') {
        if (message.includes('Traceback') || message.includes('Internal Server Error')) {
            message = 'Unable to analyze this image due to an internal error. Please try another image.'
        }
    }
    if (error.code === 'ECONNABORTED' || (typeof message === 'string' && message.toLowerCase().includes('timeout'))) {
        message = 'The server took longer than expected to respond. If the cloud backend was waking up from sleep, it should now be ready. Please tap Try Again.'
    } else if (error.code === 'ERR_NETWORK') {
        message = 'POOTHAN could not connect to the backend server. Please check your network connection or verify that VITE_API_URL is configured in your hosting dashboard.'
    }
    
    return Promise.reject(new Error(message))
  },
)

export default apiClient
