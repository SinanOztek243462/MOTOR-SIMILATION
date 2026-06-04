# SaCoS 5000 Toolchain & HILS Simulation Proof-of-Concept

This repository is a proactive Proof-of-Concept (PoC) demonstrating my approach to building robust, failsafe internal tools and CI/CD pipelines, specifically tailored for the **Software Engineer – Automation & Control** role.

## 🎯 Why This Exists?

Your job description emphasized:
> *"Your code is the leverage. Every script, pipeline and internal tool you build makes a team of automation and control engineers faster, safer and more confident."*
> *"Good tools fail loudly and predictably."*

Instead of just telling you I can do this, I built a simulation of a marine engine HILS (Hardware-in-the-Loop) environment to demonstrate my philosophy on toolchains, microservices, and CI/CD.

## 🏗 Architecture & Tech Stack

This project is divided into three main layers, mapping directly to your tech stack:

1. **Physics Engine & REST API (Python/FastAPI):** 
   - A standalone microservice (`motor_api.py`) that simulates engine physics and state.
   - It is completely decoupled from the UI, exposing endpoints for monitoring and fault injections.
2. **Thin Client HILS UI (Python/Tkinter):**
   - A client-side UI (`motor_simulation_ui.py`) that polls the REST API.
   - Demonstrates networking concepts, asynchronous UI updates, and "fail loudly" UI patterns (e.g., blood-red critical logs, cyber-attack simulations).
3. **The Toolchain & CI Pipeline (`sacos_deploy.py` & Jenkinsfile):**
   - **This is the core of the project.** A custom Python CLI that orchestrates the entire build process.
   - It compiles C++ ECU modules (`ecu_limiter.cpp`).
   - It runs Python `unittest` suites. **If tests fail, the build halts immediately** (Failing loudly).
   - If tests pass, it packages the microservice into a Docker container.
   - Includes a `Jenkinsfile` demonstrating how this toolchain integrates into a Pipeline-as-Code ecosystem.

## 🚀 How to Run Locally

You don't need a complex setup to evaluate this. The toolchain handles gracefully degrading itself if certain dependencies are missing on your local machine.

1. Install API dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the deployment toolchain in local mode (This will attempt to compile C++, run Python tests, build Docker, and start the API via Uvicorn):
   ```bash
   python sacos_deploy.py --local
   ```
3. In a separate terminal, launch the Thin Client UI:
   ```bash
   python src/ui/motor_simulation_ui.py
   ```

## 🛠 Key Features for the Automation Team

* **Fault Injection Framework:** Simulate Common Rail Drops, ACC 2.0 Errors, and HT Cooling Leaks via REST API.
* **Safe Degradation:** If the C++ compiler (`g++`) or `docker` is missing on the host machine, the Python toolchain gracefully bypasses those steps rather than crashing obscurely.
* **Cyber Security Mode:** Simulates network breaches where the engine must drop to local control.

## 🤝 Conclusion
I thrive on solving real problems for real users sitting two desks away. This PoC is a glimpse into how I structure tools to make automation engineers faster and more confident in the software they release. I look forward to discussing how I can build the actual toolchain behind the engines that move the world.
