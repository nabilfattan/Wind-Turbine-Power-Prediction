# Wind Turbine Power Prediction

**[Open live demo ↗](https://wind-turbine-power-prediction.vercel.app/)** · [Model results](#model-results) · [Research](research/README.md) · [Local setup](#run-locally) · [Reproduce the model](#reproduce-the-model)

How much power could a **3.6 MW turbine** produce at a given wind speed? Change the wind direction or month and see the estimated output, its share of rated power and the full power curve.

[![Open the prediction dashboard showing an east wind at 10 m/s and a May estimate of 2,234.55 kW](docs/screenshots/prediction.png)](https://wind-turbine-power-prediction.vercel.app/)

## Explore a prediction

The [dashboard](https://wind-turbine-power-prediction.vercel.app/) opens in Indonesian. Keep the wind at **10 m/s from the east (90°)**. Change **Bulan** from **Mei** to **Desember**, then select **Prediksi daya**.

| Month | Estimated output | Share of rated power |
| --- | ---: | ---: |
| May | 2,234.55 kW | 62.07% |
| December | 2,432.95 kW | 67.58% |

The **198.40 kW** difference reflects seasonal patterns the model learned from one year of observations. It does not establish that changing the month causes higher output.

The 3D turbine responds as you adjust speed (0–25 m/s) and direction (0–360°). Submit to update both the prediction and curve. **Fokus 8–12 m/s** zooms into the steep part of the curve. Open **Evaluasi Model** to see where the estimates deviate most from measured power.

## Model results

A random forest trained on 2018 turbine SCADA records estimates potential output under normal operating conditions. On **6,594 held-out observations** that passed the operating-condition filters, the mean absolute error was **62.16 kW**. Error was higher in the 8–12 m/s range, where power changes rapidly with wind speed.

| Test group | Observations | MAE (kW) | RMSE (kW) | R² |
| --- | ---: | ---: | ---: | ---: |
| Normal-operation subset | 6,594 | 62.16 | 98.05 | 0.9949 |
| Normal operation, 8 ≤ speed < 12 m/s | 1,796 | 110.14 | 146.24 | 0.9343 |
| Full test set, including excluded observations | 6,866 | 110.07 | 310.80 | 0.9481 |

MAE measures the average absolute error. RMSE gives more weight to large errors. R² measures how much of the variation in measured power the model explains.

**Why does the full-set RMSE rise to 310.80 kW?** The filters use measured power to identify unusually low output for a given wind speed. The 272 excluded observations account for 90.44% of the full test set’s squared error. The three dashboard inputs alone cannot identify downtime, maintenance or curtailment. Interpret the estimate as potential power under normal operation.

![Model evaluation tab with measured versus predicted power and residuals by wind speed](docs/screenshots/evaluation.png)

In **Evaluasi Model**, switch between the filtered test set and the 8–12 m/s subset. A point above zero in the residual plot means the model underestimated output. The dashboard uses **measured − predicted**. The research CSVs use the opposite sign for prediction error. MAE and RMSE are unchanged by that choice.

[Full evaluation](research/05-testing/README.md) · [Filter comparison](research/05-testing/results/comparison.csv) · [Impact of filtering](docs/figures/dampak-filter.png)

## How the model was selected

[Wind Turbine Scada Dataset](https://www.kaggle.com/datasets/berkerisen/wind-turbine-scada-dataset) by Berk Erisen (Kaggle, version 3) contains 50,530 records from a [10-minute sampling schedule](research/01-exploration/README.md) with 2,030 missing intervals. The target is LV active power in kW. The theoretical power curve serves as a visual reference. Speed enters the model directly, while direction and month each become a sine–cosine pair, giving **five features**.

Within each month, days 12–15 were reserved for validation and days 17–20 for testing. Days 11, 16 and 21 separated the blocks. The remaining days supplied training data. Filtering thresholds were learned from training data. The final split contained 30,348 training, 6,188 validation and 6,594 test observations.

| Model | Validation RMSE (kW) |
| --- | ---: |
| Linear regression | 384.91 |
| Polynomial regression, degree 11 | 104.85 |
| Decision tree | 100.97 |
| **Random forest** | **94.06** |

A search across 96 random forest configurations reduced validation RMSE by **6.84%** relative to the best decision tree. The selected forest uses 200 trees, a minimum of 10 samples per leaf and 80% of features per split. All splits cover the same year. Performance on a different turbine or a future year remains unverified.

<details>
<summary>View the original research figures</summary>

![Measured power compared with the theoretical power curve](docs/figures/kurva-teoretis.png)

![Validation MAE, RMSE and R² for the four models](docs/figures/perbandingan-model.png)

![Measured and predicted power across wind speeds on the test set](docs/figures/kurva-uji.png)

</details>

## How the demo works

React and TypeScript send the three inputs to a Python function on Vercel. The function evaluates the exported forest on a grid of 251 wind speeds. One response supplies both the selected estimate and the ECharts curve. Three.js renders the turbine in the browser. The evaluation tab loads saved test predictions on demand.

## Run locally

Use Node.js 20.19+ on the 20.x line or 22.12+, npm and Python 3.10+. The prediction API uses the Python standard library. Commands below use Windows PowerShell.

```powershell
git clone https://github.com/nabilfattan/Wind-Turbine-Power-Prediction.git
Set-Location Wind-Turbine-Power-Prediction
npm.cmd ci
```

**The API needs a model file that Git excludes.** If you already have the exported forest, place it at `api/model/forest-5f.gz`. Otherwise, [download the source data](research/data/README.md), [train and export the model](#reproduce-the-model), then return here. You can check the saved evaluation metrics without either file using `python research/verify.py`.

Open two terminals at the repository root.

| Terminal | Command | Expected result |
| --- | --- | --- |
| 1 | `python api/predict.py` | API listening on 127.0.0.1 port 8765 |
| 2 | `npm.cmd run dev` | Vite prints the local URL, usually [localhost:5173](http://localhost:5173) |

Vite forwards prediction requests to Python. Restart the API after replacing the model to clear cached curves.

<details>
<summary>Test the prediction API directly</summary>

```powershell
$body = @{ kecepatan = 10; arah = 90; bulan = 5 } | ConvertTo-Json
$result = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8765/api/predict' -ContentType 'application/json' -Body $body
$result | Select-Object daya, persen, indeks
$result.kurva.Count
```

Expect approximately 2,234.55 kW in `daya`, 62.07 in `persen` and index 100 in `indeks`. The 251 entries in `kurva` cover 0–25 m/s at 0.1 m/s intervals for the requested direction and month.

</details>

## Reproduce the model

Skip this section if you already have the exported 5F model. The commands below train the selected random forest configuration and export it for the API.

Place the original [T1.csv data](research/data/README.md) at `research/data/T1.csv`. Use Python 3.12 and the [pinned research dependencies](research/requirements.txt) in a fresh research workspace. The export script refuses to overwrite an existing API model.

```powershell
py -3.12 -m venv research/.venv
$py = ".\research\.venv\Scripts\python.exe"
& $py -m pip install -r research/requirements.txt
$env:MPLBACKEND = "Agg"
& $py research/run.py tahap5b
& $py research/verify.py
& $py research/run.py tahap6
```

After the model is saved, type `q` at the speed prompt. Export the trusted local model for the Python API.

```powershell
New-Item -ItemType Directory -Force api/model | Out-Null
& $py tools/ekspor_5f.py research/.local/model/ristie_rf_5f.joblib api/model/forest-5f.gz
```

For the complete experiment sequence, including the 96-configuration search and error analysis, see the [research guide](research/README.md) and [reproduction notes](research/REPRODUKSI.md) in Indonesian.

## Tests and build

```powershell
python -m unittest discover -s tests -p test_api_5f.py -v
python research/run.py
python research/verify.py
python research/05-testing/rekap_5f.py
npm.cmd run lint
npm.cmd run build
git diff --check
git diff --cached --check
git status --short
```

The API tests require the exported forest. With no arguments, `research/run.py` lists the research scripts. The research checks read the dashboard’s saved predictions. If local 5B results exist, verification also compares all 6,594 rows. Compare the output of `rekap_5f.py` with the [saved metrics by wind speed](research/05-testing/metrik_5f.csv).

After building, run `python tools/audit_6g.py` to check bundle sizes, evaluation metrics and repository layout. Review the changes for sensitive content separately.

<details>
<summary>Browser tests and curve verification</summary>

Keep the API running. After building, start the preview in a second terminal.

```powershell
npm.cmd run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

In a third terminal, run the browser checks against the [local preview](http://127.0.0.1:4173/). The first three commands set up the test environment once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests/e2e_6h.py
```

The tests cover desktop and two mobile sizes, including recovery from simulated HTTP 503 errors. Set `$env:RISTIE_URL` if using another local preview URL. Check camera controls, animation, fullscreen and compass keyboard navigation separately with motion enabled.

If you have the 12 archived preview tables, run `python tools/cek_kurva.py "path-to-backup"` to compare 1,084,320 points. Keep the backup outside the repository.

</details>

## Project structure

| Location | Responsibility |
| --- | --- |
| [src/App.tsx](src/App.tsx) and [src/angin](src/angin/) | React and TypeScript interface, input validation and API requests |
| [src/turbin3d](src/turbin3d/) | Three.js turbine, wind animation and camera controls |
| [src/grafik](src/grafik/) | ECharts power curve, evaluation plots and test data |
| [api/predict.py](api/predict.py) | Python inference and curve caching |
| [research](research/README.md) | Data analysis, preprocessing, training, evaluation and export |
| [docs/figures](docs/figures/) and [docs/screenshots](docs/screenshots/) | Selected research figures and dashboard screenshots |
| [tests](tests/) and [tools](tools/) | Browser and API tests, model conversion and verification |

## Data use and deployment

Kaggle lists the dataset license as **Unknown**. The repository includes 6,594 evaluation rows with measured power, speed, month and model predictions. Browsers receive those rows when visitors open the evaluation tab. Redistribution rights for these records remain unconfirmed. See [dataset provenance and checksum](research/data/README.md).

The [live demo](https://wind-turbine-power-prediction.vercel.app/) serves `POST /api/predict` through a Vercel Python Function. The server uses a separate model file. The frontend build excludes the model and raw training file.
