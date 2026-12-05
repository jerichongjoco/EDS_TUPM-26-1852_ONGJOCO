from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "sensor_crop_dataset.csv"
TABLE_DIR = BASE_DIR / "outputs" / "tables"


def safe_ratio(num: pd.Series, den: pd.Series) -> pd.Series:
    return np.where(den.abs() > 1e-9, num / den, np.nan)


def run_pipeline() -> dict:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA_PATH)
    df.columns = [c.strip() for c in df.columns]

    # Unique filter: Loamy or Clay soil within pH 5.5 - 7.5
    filtered = df[
        df["Soil_Type"].isin(["Loamy", "Clay"])
        & df["pH_Value"].between(5.5, 7.5, inclusive="both")
    ].copy()

    # Clean numeric columns & compute NPK synergy ratios
    for col in ["Nitrogen", "Phosphorus", "Potassium", "pH_Value", "Temperature", "Humidity", "Rainfall"]:
        filtered[col] = pd.to_numeric(filtered[col], errors="coerce")

    filtered = filtered.dropna(subset=["Nitrogen", "Phosphorus", "Potassium", "Crop"]).copy()
    filtered["N_to_P"] = safe_ratio(filtered["Nitrogen"], filtered["Phosphorus"])
    filtered["N_to_K"] = safe_ratio(filtered["Nitrogen"], filtered["Potassium"])
    filtered["P_to_K"] = safe_ratio(filtered["Phosphorus"], filtered["Potassium"])
    filtered["NPK_sum"] = filtered["Nitrogen"] + filtered["Phosphorus"] + filtered["Potassium"]

    # Two comparison groups: Rice vs. Maize
    group_a = "Rice"
    group_b = "Maize"
    comp_df = filtered[filtered["Crop"].isin([group_a, group_b])].copy()

    summary = (
        comp_df.groupby("Crop")[["Nitrogen", "Phosphorus", "Potassium", "N_to_P", "N_to_K", "P_to_K", "NPK_sum"]]
        .agg(["count", "mean", "std", "median"])
    )
    summary.to_csv(TABLE_DIR / "npk_synergy_rice_vs_maize.csv")
    filtered.head(500).to_csv(TABLE_DIR / "filtered_sample.csv", index=False)

    return {
        "raw_rows": len(df),
        "filtered_rows": len(filtered),
        "comparison_rows": len(comp_df),
        "group_counts": comp_df["Crop"].value_counts().to_dict(),
    }


if __name__ == "__main__":
    stats = run_pipeline()
    print("Pipeline complete:", stats)
