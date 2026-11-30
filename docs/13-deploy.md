# 13. Deploying: frontend on Vercel, backend on Render

```
Browser ──► Vercel (React build, static)
   │
   └─ /api calls ──► Render web service "jyotish-vigyan-api" (one Docker container)
                       ├─ Node gateway   public, listens on $PORT
                       └─ Python compute internal, 127.0.0.1:8001 (never exposed)
```
Deploy the branch `rebuild/modular`. `main` still holds the old v1 app and its Dockerfile.

## Environment variables

### Render (backend), the only two you set
| Name | Value | Why |
|---|---|---|
| `ALLOWED_ORIGIN` | your Vercel address, e.g. `https://jyotish-vigyan.vercel.app` (several allowed, comma separated, no path) | Without it the browser blocks the frontend's calls to the backend (CORS). Add custom domains here too |
| `TRUST_PROXY` | `1` | Render's load balancer sits in front, so every visitor would otherwise look like one address and share a single 60-per-minute limit. `render.yaml` already sets it |

Leave these alone:
| Name | Why |
|---|---|
| `PORT` | Render sets it itself (10000). The gateway listens on it |
| `COMPUTE_URL` | The Dockerfile sets `http://127.0.0.1:8001`, the Python service in the same container |
| `CITY_DB`, `STATIC_DIR` | Defaults are right (the city database is copied into the image; the frontend is not served from here) |

There are no secrets and no API keys: the app calls no outside service and uses no AI.

### Vercel (frontend)
| Name | Value | Why |
|---|---|---|
| `VITE_API_BASE` | the Render address, e.g. `https://jyotish-vigyan-api.onrender.com` (no trailing slash needed, no `/api`) | The page calls `${VITE_API_BASE}/api/...`. It is read **at build time**, so redeploy after changing it |

Project settings: Root Directory `web`, Framework Vite, Build Command `npm run build`, Output Directory `dist`.

## Order (each address is needed by the next step)
1. **Render:** New > Blueprint > pick this repo and the branch `rebuild/modular`. It reads `render.yaml`. Leave `ALLOWED_ORIGIN` empty for now. Wait for the deploy and copy the service address. `https://<address>/api/health` should answer `{"ok":true}`.
2. **Vercel:** import the repo, set the settings above, add `VITE_API_BASE` = the Render address, deploy. Copy the Vercel address.
3. **Render:** set `ALLOWED_ORIGIN` = the Vercel address and let it redeploy. Open the Vercel page and make a prediction.

## Things to know
- **Cold starts.** Render's free plan sleeps the service after about 15 minutes idle; the first request then takes tens of seconds. The page shows "Computing…" meanwhile. A paid plan removes this.
- **Rate limit** is 60 requests per minute per visitor, kept in memory, so it assumes one instance. It reads the visitor from the first `X-Forwarded-For` entry, which a determined caller can fake; it protects against accidents, not attacks.
- **The compute service has no login.** It is only reachable inside the container, which is why it is one service and not two.
- **Swiss Ephemeris licence (`06`, G22):** serving it publicly falls under the AGPL. Settle it before sharing the link widely.
- **Local development is unchanged:** leave `VITE_API_BASE` unset and the Vite proxy sends `/api` to the local gateway.
- **Tested locally:** the image was built and run with these settings; health, city search, predict, the allowed-origin and other-origin cross-origin checks and the per-visitor limit were all exercised.
