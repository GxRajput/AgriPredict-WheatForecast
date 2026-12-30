# 13. React Native Integration Guide (JavaScript + JSX)

Folder: `Android_Integration/`. Languages: JavaScript and JSX only. No TypeScript.

Files:
- `Services/apiClient.js` - fetch wrapper with timeout, retry and error mapping.
- `JavaScript/format.js` - price, percentage, trend and freshness formatting (English/Urdu labels).
- `Components/ForecastList.jsx` - list of forecast days with interval and trend.
- `Components/LayyahWheatApp.jsx` - main screen: latest price, 7-day, 30-day, explanation,
  warnings, offline state, retry button.
- `App.jsx` - entry component.

This is a demonstration of the API contract for the AgriPredict FYP team. The Python ML project
runs fully without it.

## What the demo does

1. `GET /api/v1/market/latest` -> shows the latest verified price and its date, or a stale warning.
2. `GET /api/v1/forecast/7` and `/30` -> shows the forecast days, trend and intervals.
3. `GET /api/v1/forecast/explanation` -> shows English and Urdu explanation text.
4. Handles service failure with a clear message and a retry button.
5. Shows "No internet / service offline" state.
6. Never shows a forecast without its date, model version and uncertainty note.

## API base URL

- Android emulator: `http://10.0.2.2:8000`
- Real phone on the same Wi-Fi: `http://<laptop-LAN-IP>:8000` (start the API with
  `AGRIPREDICT_API_HOST=0.0.0.0` only on a trusted network)
- iOS simulator: `http://127.0.0.1:8000`

Set it in `Services/apiClient.js` (`API_BASE_URL`) or pass it as a prop.

## How to connect in the real FYP app

1. Copy `Android_Integration/Services`, `JavaScript` and `Components` into the React Native
   project (or import the components).
2. Install no extra package: the demo uses `fetch`.
3. Add `LayyahWheatApp` to a screen.
4. Make sure the phone can reach the laptop. Do not expose the service publicly without auth.
5. For production, add HTTPS and an app-level API key; the demo is local-only.

## Not done (honest)

- The demo was not built or run on an Android device during this work. Only the source and API
  contract were prepared.
- No navigation library, no state library, no styling library was added.
- No model weights are bundled in the app. The app calls the Python service, as required.
