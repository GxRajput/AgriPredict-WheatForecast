# Forecast Explanation (latest verified data)

Generated: 2026-12-29T17:09:58+05:00
Model version: v1.0.0
Latest observation: 2026-10-27 at PKR 4800.0 per 40 kg

## English
Main factors that pushed the 7-day forecast up: season (month) cycle 1 (month_sin=-0.866, about +62.68 PKR/40kg); wheat harvest season flag (is_rabi_harvest=0.0, about +23.4 PKR/40kg); 10-report momentum (momentum_10=-0.0244, about +14.86 PKR/40kg). Main factors that pulled the 7-day forecast down: season (day) cycle 1 (doy_sin=-0.9012, about -11.09 PKR/40kg). These are model feature contributions, not proven causes. Policy decisions, weather shocks or supply changes can move prices in ways the model has not seen.

## اردو
جن عوامل نے 7 دن کی پیش گوئی کو اوپر دھکیلا: مہینے کا موسمی چکر 1، گندم کٹائی کا موسم، 10 رپورٹس کی رفتار۔ جن عوامل نے 7 دن کی پیش گوئی کو نیچے دھکیلا: سال کے دن کا موسمی چکر 1۔ یہ ماڈل کے فیچرز کا حصہ ہیں، نہ کہ ثابت شدہ وجوہات۔ حکومتی فیصلے، موسم کی خرابی یا سپلائی میں تبدیلی قیمت کو ماڈل کی سمجھ سے ہٹ کر بھی ہلا سکتی ہے۔

## Method
- English and Urdu texts are built from actual feature contributions on the latest observation row.
- Ridge: exact linear contributions. Tree models: approximate contribution (permutation importance x standardized deviation).
- For baseline models, the explanation lists recent price momentum and freshness.