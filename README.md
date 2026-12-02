# Beijing PM2.5 Air Quality Dashboard (2013–2017)

**Live Dashboard:** https://beijing-pm25-dashboard.streamlit.app/

Interactive analytics and 6-month projection dashboard built for **CCS4600 Data Mining** at Universiti Putra Malaysia (UPM).

**Authors:** Muhammad Irfan Danish bin Mohd Shamsuri & Ahmad Syukri bin Abd Rahman

## Overview
Built for an environmental health officer at the Beijing Municipal Ecology and Environment Bureau, this dashboard explores 414,781 cleaned hourly air-quality readings across 12 Beijing monitoring stations (8 urban, 4 suburban) from March 2013 to February 2017, measured against China's GB 3095-2012 Grade II daily PM2.5 limit (`75 µg/m³`).

### What's Inside
- **What happened (2013–2017):** Interactive station group & custom station filters, date-range slider, daily AQI stripe strip (HJ 633-2012 bands), monthly trend line, urban vs. suburban ranking bar chart, month × hour heatmap, and 16-direction wind rose.
- **What to expect (projection):** City-wide 6-month Holt-Winters projection (March–August 2017) with an 80% simulated uncertainty band, held-out 10-month test comparison against seasonal naive baseline (`MAE 11.9 µg/m³`, `MAPE 11.9%`), projection table, and three data-backed recommendations.
- **Notebook (`CCS4600_PA_Notebook.ipynb`):** Full end-to-end KDD pipeline covering data understanding, cleaning, transformation, filtering, PCA, descriptive analytics, k-means station-day clustering, and Holt-Winters forecasting.

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Data Source
Chen, S. (2017). *Beijing Multi-Site Air Quality* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5RK5G (CC BY 4.0).

To keep the repository lightweight for Streamlit Community Cloud, `data/model/hourly_dashboard.csv.gz` stores the 8 cleaned columns used by `app.py` (2.7 MB compressed vs. 57 MB raw CSV). Running `CCS4600_PA_Notebook.ipynb` on the full UCI dataset rebuilds `data/clean/beijing_cleaned.csv`, which `app.py` will automatically prefer if present.
