# 10. Explainable AI Guide (English and Urdu)

Code: `Machine_Learning/Explainable_AI/explain.py`.
Run: menu option 13 or `.venv\Scripts\python.exe Machine_Learning\Explainable_AI\explain.py`.

Outputs:
- `Reports/Models/explanation_latest.json` - full machine-readable explanation.
- `Reports/Models/explanation_latest.md` - readable English and Urdu text.
- API: `GET /api/v1/forecast/explanation`.

## How explanations are made

| Selected model | Method |
|---|---|
| Ridge | Exact linear contribution: coefficient x standardised feature value x current price. |
| HistGradientBoosting / ExtraTrees | Permutation importance on the validation rows (effect on MAE), multiplied by the standardised deviation of the latest feature row, and scaled to PKR by the current price. This is an approximate local attribution, not SHAP. |
| Naive / median ratio baseline | The explanation lists the latest price, recent momentum and data freshness. |

No paid generative AI service is used. Text is generated from the computed numbers with fixed
English and Urdu templates. Nothing is invented.

The explanation clearly separates:
1. **Historical facts** - actual observed prices, dates, momentum.
2. **Model feature contributions** - numbers produced by the attribution method.
3. **Possible explanations** - plain-language reading of those contributions.
4. **Unverified causal claims** - never made. Correlation is not causation.

## English template (actual output)

"Main factors that pushed the 7-day forecast up: ... Main factors that pulled the 7-day forecast
down: ... These are model feature contributions, not proven causes. Policy decisions, weather
shocks or supply changes can move prices in ways the model has not seen."

## Urdu template

The Urdu text is written in the same structure in simple Urdu. Labels for all 26 features exist
in both languages (for example `roll_ret_mean_5` = "average change over last 5 reports" /
"آخری 5 رپورٹس کی اوسط تبدیلی").

## Important honesty rules

- If the forecast is stable, the text says stable. It does not invent a reason.
- If a feature is not in the top contributions, it is not mentioned.
- Predicted prices are never described as facts.
- The uncertainty section states that intervals use validation residual standard deviation and
  do not include policy shocks, strikes or floods.
- Quarantined data are never used in an explanation.

## Example questions the explanation can answer

- Why is the 7-day forecast higher than the latest price?
- Which recent changes influenced the model most?
- How uncertain is the forecast near day 30?
- Is the latest price fresh? (See the STALE_DATA warning.)
