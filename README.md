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
