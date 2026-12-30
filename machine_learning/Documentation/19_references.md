# 19. Research References and Citations

Only sources actually used or inspected are listed. No invented citations.

## Data sources

1. Agricultural Marketing Information System (AMIS) Punjab, Government of the Punjab.
   Daily wholesale price list, Layyah Mandi, wheat.
   <http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId=16> (accessed 2026-12-29).
2. AMIS Punjab historical prices index. <http://www.amis.pk/HistoricalPrices.aspx>
3. AMIS Punjab agricultural statistics. <http://www.amis.pk/Agristatistics/Statistics.Aspx>
4. PakDataHub Agri API documentation. <https://pakdatahub.com/docs/api-agri>
   (accessed 2026-12-29; no key purchased).
5. Punjab Agriculture Department. <https://agripunjab.gov.pk/>
6. Pakistan Bureau of Statistics. <https://www.pbs.gov.pk/>
7. Bureau of Statistics Punjab. <https://bos.punjab.gov.pk/>
8. Open Data Pakistan. <https://opendata.com.pk/>

## Software and methods

9. scikit-learn developers. *scikit-learn: Machine Learning in Python*.
   Pedregosa et al., JMLR 12 (2011) 2825-2830. <https://scikit-learn.org>
10. Hoerl, A. E., Kennard, R. W. (1970). Ridge Regression: Biased Estimation for Nonorthogonal
    Problems. *Technometrics* 12(1), 55-67.
11. Friedman, J. H. (2001). Greedy Function Approximation: A Gradient Boosting Machine.
    *Annals of Statistics* 29(5), 1189-1232.
12. Geurts, P., Ernst, D., Wehenkel, L. (2006). Extremely Randomized Trees.
    *Machine Learning* 63, 3-42.
13. Hyndman, R. J., Athanasopoulos, G. *Forecasting: Principles and Practice* (3rd ed.).
    OTexts. <https://otexts.com/fpp3/> (used for MASE, naive baselines, forecast evaluation).
14. Seabold, S., Perktold, J. (2010). statsmodels: Econometric and statistical modeling with
    Python. *SciPy 2010*.
15. Harris, C. R. et al. (2020). Array programming with NumPy. *Nature* 585, 357-362.
16. McKinney, W. (2010). Data structures for statistical computing in Python. *SciPy 2010*.
17. FastAPI documentation. <https://fastapi.tiangolo.com/>
18. SQLite documentation, WAL mode. <https://www.sqlite.org/wal.html>
19. PyInstaller documentation. <https://pyinstaller.org/>
20. React Native documentation. <https://reactnative.dev/>

## Model candidates reviewed but not used

21. Ansari, A. F. et al. (2024). Chronos: Learning the Language of Time Series.
    arXiv:2403.07815. (Reviewed; not used - data size and CPU limits.)
22. Das, A. et al. (2023). A decoder-only foundation model for time-series forecasting (TimesFM).
    arXiv:2310.10688. (Reviewed; not used.)
23. Woo, G. et al. (2024). Unified Training of Universal Time Series Forecasting Transformers
    (Moirai). arXiv:2402.02592. (Reviewed; not used.)
24. Oreshkin, B. N. et al. (2019). N-BEATS. arXiv:1905.10437. (Reviewed; not used.)
25. Challu, C. et al. (2022). N-HiTS. arXiv:2201.12886. (Reviewed; not used.)
26. Chen, T., Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. KDD 2016.
    (Reviewed; HistGradientBoosting used instead to avoid extra dependencies.)
27. Ke, G. et al. (2017). LightGBM. NeurIPS 2017. (Reviewed; not used.)
28. Prokhorenkova, L. et al. (2018). CatBoost. NeurIPS 2018. (Reviewed; not used.)
29. Box, G. E. P., Jenkins, G. M. (1976). *Time Series Analysis: Forecasting and Control*.
    (SARIMA theory; model screened out for data reasons.)

## Note on claims

No reference is used to claim that a model achieves a certain accuracy. Accuracy statements in
this project come only from the actual test run recorded in
`Machine_Learning/Evaluation/Metrics/test_metrics.json`.
