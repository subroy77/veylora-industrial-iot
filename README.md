# VEYLORA — Operational Intelligence Platform

Software-only virtual factory and configurable production-risk demonstration. The initial demonstration profile models an ice-cream manufacturing process, while scenario inputs are intended to be adaptable across manufacturing environments.

## License

This repository is licensed under the MIT License. See [LICENSE](LICENSE).

Copyright (c) 2026 Subrata Roy.

The MIT License permits use, modification, distribution, sublicensing and sale of copies, provided the copyright and permission notice are retained. It does not grant rights to the VEYLORA name, logo or other trademarks. Third-party components remain subject to their respective licences.

## Demonstration disclosure

All factory assets, sensor readings, batches, operating conditions, event evidence and exposure quantities are synthetic. This application is not connected to Dairy Day or any physical factory, PLC, SCADA, MES or ERP system. It is advisory demonstration software only; it does not control equipment, certify food safety, release batches or make validated failure predictions.

## Run locally

- macOS, Windows or Linux
- Python 3.9+
- Internet access for initial dependency installation

On macOS, extract the project and run:

```bash
chmod +x run_mac.command
./run_mac.command
```

Then open the URL printed by Streamlit, normally http://localhost:8501.

## Scenario Studio

Scenario Studio supports six configurable patterns: process deviation, equipment condition anomaly, production-line bottleneck, cold-storage excursion, batch exposure/traceability review, and combined cross-process incident. Configure site, line, product, batch, quantity, production rate, duration, signal, baseline and limits, then run the synthetic scenario.

## Run tests

```bash
python -m pip install -r requirements.txt
python tests/smoke_test.py
```

## Streamlit Community Cloud

This repository is structured for Streamlit Community Cloud. Set the main file to `app.py` and use `requirements.txt` for dependencies.

## Free demo hosting (Streamlit Community Cloud)

For a free public demo that can sleep when inactive, use **Streamlit Community Cloud** instead of Cloudflare Containers. It is not guaranteed to stay awake continuously, but it requires no paid server and is the simplest fit for this prototype.

1. Sign in at https://share.streamlit.io/ with GitHub.
2. Choose **Create app** and select repository `subroy77/veylora-industrial-iot`, branch `main`, file `app.py`.
3. Click **Deploy** and wait for the build.
4. Share the generated `*.streamlit.app` URL.

No Docker, Wrangler, Cloudflare Container or paid hosting is needed for this route. The app uses demo/synthetic data; its local SQLite state may reset or be isolated across restarts. Free hosting may sleep when idle, have resource limits, and is not intended for nonstop availability.

## Deploy on Cloudflare Workers + Containers

VEYLORA is a Streamlit application, so it must run as a container rather than as a static Cloudflare Pages site. This repository includes a Dockerfile and a Worker/ Durable Object proxy that forwards HTTP and WebSocket traffic to Streamlit on port 8501.

### Option A — Connect the repository with Cloudflare Workers Builds

1. In the Cloudflare dashboard, open **Workers & Pages** and create a Worker from the Git repository.
2. Connect `subroy77/veylora-industrial-iot` and select the `main` branch.
3. Set the project root directory to `/` (repository root).
4. Set the build command to `npm install`.
5. Set the deploy command to `npx wrangler deploy`.
6. Confirm the Worker is configured for the Workers Paid plan with Containers enabled, then deploy the production branch.
7. Wait for the first container image build and provisioning to finish. Open the assigned `workers.dev` URL and test the Command Centre and Scenario Studio.

### Option B — Deploy from a machine with Docker

```bash
npm install
npx wrangler login
npx wrangler deploy
```

Docker Desktop (or another Docker-compatible engine) must be running because Wrangler builds the Docker image from the included Dockerfile.

### Demo hosting notes

- Cloudflare Containers are a Workers Paid feature. Container compute, memory and disk usage are metered; review current Cloudflare pricing before sharing the demo widely.
- The demo uses one shared container instance so Streamlit WebSocket sessions route consistently. Visitors share the synthetic demo database and can affect the displayed simulation state for other visitors.
- The SQLite database is stored inside the container filesystem. Treat it as disposable demo state; it is not a durable database and can reset when the container is replaced or recreated.
- All factory data and telemetry remain synthetic. No physical factory, Dairy Day, PLC, SCADA, MES or ERP system is connected.
- This public demo has no user authentication or role-based access control. Do not enter confidential, personal or customer data. For a restricted audience, protect the Worker with Cloudflare Access before sharing the URL.

## Project structure

```text
LICENSE
app.py
dairyguard/engine.py
tests/smoke_test.py
requirements.txt
packages.txt
.streamlit/config.toml
Procfile
run_mac.command
```

## Limitations

- All data is simulated; no customer data or factory integration is included.
- Thresholds and exposure calculations are user-configured demonstration values, not validated process limits or actual loss estimates.
- MQTT, OPC UA, Modbus, live PLC/SCADA integration, authentication, role-based access control and production deployment hardening are not implemented.
- Before a customer pilot, confirm actual process flow, approved limits, data access, quality procedures, cybersecurity controls and cost assumptions with the customer.
