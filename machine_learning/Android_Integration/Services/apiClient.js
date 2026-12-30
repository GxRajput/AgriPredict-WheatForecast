/**
 * Minimal API client for the future AgriPredict Android app (React Native, JavaScript).
 * The ML project works completely without this demonstration.
 *
 * Start the Python API first:
 *   .venv/Scripts/python.exe Prediction_Service/start_api.py
 *
 * Android emulator note: use http://10.0.2.2:8000 to reach the host laptop.
 * Real phone note: use http://<laptop-LAN-IP>:8000 and start the API with host 0.0.0.0 only on a trusted network.
 */

export const DEFAULT_BASE_URL = 'http://10.0.2.2:8000';

async function getJson(url, timeoutMs = 12000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { method: 'GET', signal: controller.signal });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(body.message || body.detail?.message || `HTTP ${response.status}`);
      error.status = response.status;
      error.code = body.status || body.detail?.status || 'HTTP_ERROR';
      throw error;
    }
    return body;
  } finally {
    clearTimeout(timer);
  }
}

export function getLatestPrice(baseUrl = DEFAULT_BASE_URL) {
  return getJson(`${baseUrl}/api/v1/market/latest`);
}

export function getForecast(horizon, baseUrl = DEFAULT_BASE_URL) {
  if (horizon !== 7 && horizon !== 30) {
    return Promise.reject(new Error('Only the 7-day and 30-day horizons are supported.'));
  }
  return getJson(`${baseUrl}/api/v1/forecast/${horizon}`);
}

export function getExplanation(baseUrl = DEFAULT_BASE_URL) {
  return getJson(`${baseUrl}/api/v1/forecast/explanation`);
}

export function getSystemStatus(baseUrl = DEFAULT_BASE_URL) {
  return getJson(`${baseUrl}/api/v1/system/status`);
}
