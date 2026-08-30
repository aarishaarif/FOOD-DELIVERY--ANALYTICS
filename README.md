# Food Delivery Analytics

An interactive Streamlit dashboard built from the analysis in [hackathon-project.ipynb](hackathon-project.ipynb). The project explores what affects food-delivery time, with a focus on road traffic, delivery distance, weather, and vehicle operations.

It was created for the **Food Delivery Analytics Challenge (Hackathon Task A)** and uses Python/Pandas for all calculations. The optional AI feature only turns those calculated results into a business-friendly explanation.

## Project files

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit dashboard application |
| `hackathon-project.ipynb` | Original exploratory analysis notebook |
| `Hackathon Task-A.docx.md` | Hackathon task brief |
| `requirements.txt` | Python packages required to run the dashboard |
| `food_delivery_dataset.csv` | Dataset file — add this locally or upload it in the app |

## Dashboard features

The dashboard follows the notebook's analytical workflow and presents it in five tabs:

1. **Overview** — total deliveries, average/minimum/maximum delivery time, average distance, average speed, courier rating, and courier age.
2. **Data understanding & cleaning** — dataset shape, column names, raw data types, missing values, duplicate records, cleaning decisions, and a cleaned-data preview.
3. **Competition questions** — programmatic answers to the three required questions.
4. **Visualizations** — interactive traffic, distance, weather, and traffic-risk charts.
5. **Insights & AI** — three operational recommendations, optional Groq explanation, and filtered-data download.

Sidebar filters let you focus the analysis by traffic condition, weather condition, city, and delivery distance. Every KPI, answer, chart, and insight updates from the selected data.

## Notebook analysis reproduced in the UI

The notebook analyses the following areas, all of which are available in the Streamlit dashboard:

- Delivery-time summary statistics
- Average courier rating and age
- Average delivery distance and estimated delivery speed
- Average delivery time by road traffic density
- Delivery distance versus delivery time, including correlation and trend line
- Weather-condition and traffic-density combinations
- Delivery-time distribution and vehicle-type comparisons through interactive filters/data download

## Required competition questions

The answers are calculated with Pandas from the currently selected records; values are never hard-coded.

| Question | Dashboard method |
| --- | --- |
| Q1: Which traffic condition has the highest average delivery time? | Groups by `Road_traffic_density` and calculates mean `Time_taken (min)`. |
| Q2: How does distance affect delivery time? | Calculates the Pearson correlation between `distance_km` and `Time_taken (min)`, with a scatter plot and trend line. |
| Q3: Which weather + traffic combination has the highest average delivery time? | Groups by `Weather_conditions` and `Road_traffic_density`, then finds the highest mean delivery time. |

## Data cleaning

The original notebook drops identifier columns, fills courier age/rating with the median, converts dates/times, and investigates numeric outliers. The Streamlit dashboard keeps the uploaded records available for inspection and applies these reproducible analysis-safe cleaning steps:

- trims whitespace from text fields and converts blank/text `NaN` entries to missing values;
- removes exact duplicate records;
- converts courier age, rating, and distance to numbers and fills their missing values with the median;
- extracts numeric minutes from `Time_taken (min)` and removes records without a valid delivery-time target;
- converts `Order_Date` to a datetime field when it exists.

This preserves the columns needed for the dashboard filters and required questions while making the calculations reliable.

## Installation and run

1. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Start Streamlit:

   ```bash
   streamlit run app.py
   ```

3. Upload `food_delivery_dataset.csv` in the sidebar. Alternatively, place that file in the same folder as `app.py`; it will load automatically.

## Dataset requirements

The expected dataset is the food-delivery CSV used in the notebook. For all dashboard features, it should include at least:

```text
Time_taken (min), distance_km, Road_traffic_density,
Weather_conditions, Delivery_person_Age,
Delivery_person_Ratings, City
```

The application displays a clear message if the required delivery-time column is missing.

## Optional AI-generated explanation

The AI button uses Groq to explain the three results already calculated by Pandas. It does not perform the analysis or train a model.

Set the API key outside the source code before starting the app:

```bash
export GROQ_API_KEY="your_key_here"

```streamlit run app.py

You may instead store it locally in `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "your_key_here"
```

Do not commit API keys or `.streamlit/secrets.toml` to version control.

## Technology used

- Python
- Pandas and NumPy for cleaning and analysis
- Plotly for interactive charts
- Streamlit for the web interface
- Groq API for the optional business explanation
