# AGR-03: NPK Synergy Ratios (Rice vs. Maize)

**Student:** Jerich Largo Ongjoco (TUPM-26-1852)  
**Course:** Computer Programming 1 (BS Electronics and Communications Engineering, TUP Manila)  
**Topic ID:** AGR-03 (Smart Agriculture - NPK Synergy Ratios)

## Project Overview
This Flask web application extends the Activity 10 foundation into an engineering data analytics platform comparing Rice and Maize nutrient synergy ratios (N:P, N:K, P:K) from `sensor_crop_dataset.csv` (20,000 rows) under the filter `Soil_Type in [Loamy, Clay]` and `pH_Value between 5.5 and 7.5`.

## Features and Structure
- **Retained from Activity 10:** Flask application structure (`app.py`), SQLAlchemy models (`models.py`), WTForms validation (`forms.py`), authentication routes, and protected portal views.
- **Added for AGR-03:** Modular data processing and visualization pipeline (`analysis/pipeline.py`, `analysis/visuals.py`), `/analytics` visual suite, and exported outputs under `outputs/` (`tables/`, `static/`, `animations/`).
- **Templates:** `templates/base.html`, `templates/home.html`, `templates/analytics.html`, `templates/login.html`, `templates/register.html`, `templates/students.html`, `templates/about.html`, and `templates/contact.html`.

## Setup and Run Locally
1. Create and activate a virtual environment, then install dependencies:
   ~~~powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ~~~
2. Run the Flask application (initializes the SQLite database automatically on first run):
   ~~~powershell
   py app.py
   ~~~
3. Open `http://127.0.0.1:5000` in your browser, register a new account via Register, and sign in via Login.

## Regenerating Analysis and Visualizations
Run the pipeline and visual generator modules from the project root with the virtual environment active:
~~~powershell
py -m analysis.pipeline
py -m analysis.visuals
~~~

## Limitations and Notes
- Observational dataset comparisons (Rice vs. Maize on filtered Loamy and Clay soils at pH 5.5-7.5) describe statistical patterns in the dataset and do not establish causal fertilizer recommendations.
- Local SQLite account databases (`instance/`) and `venv/` are excluded via `.gitignore`.
