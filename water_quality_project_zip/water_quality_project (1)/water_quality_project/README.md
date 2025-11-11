# AI-Based Water Quality & Supply Analysis — Starter Project

This is a starter scaffold for a full project combining:
- Data preprocessing
- Statistical analysis (mean, variance, std, correlation)
- Smart Water Safety Index (WSI) + ML classifier (RandomForest)
- Correlation heatmap
- Simple forecasting stub
- Flask-based dashboard with download/report generation

## How to run (local)
1. Create virtualenv and install requirements:
   ```
   python -m venv venv
   source venv/bin/activate    # Linux/macOS
   venv\Scripts\activate     # Windows
   pip install -r requirements.txt
   ```

2. Run the Flask app:
   ```
   python app.py
   ```

3. Open http://127.0.0.1:5000/ in your browser.

## Notes
- The project contains a synthetic dataset (`data/sample_water_quality.csv`) for demo.
- Scripts:
  - `scripts/preprocess.py` : preprocessing + basic stats
  - `scripts/train_model.py` : trains RandomForest on synthetic data and saves a model
  - `scripts/generate_report.py` : creates Excel report and PNG visualizations
- This is a starter framework — extend it with real data, geospatial maps, time-series forecasting, and real-time ingestion for production.

