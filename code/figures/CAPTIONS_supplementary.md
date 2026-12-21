# Supplementary figure and table captions

Captions as in the manuscript draft of 20 December 2026. Under each caption is the script in this repository that
makes the figure or table and the file name it saves. The numbers quoted in a caption come from that script or from the
analysis script named with it.

Figure S1. Calvert City Study area. (a) The 32 census tracts in Marshall (white), McCracken (light blue), and Livingston (blue) counties covered by the public forecast. The box marks the area shown in (b). (b) The five facilities modeled in HYSPLIT (black squares) and the EPA air monitors. Johnson-Riley Road and Calvert City Elementary are the two community monitors (blue circles), LWD is inside the complex (gray circle), and hollow circles are the earlier monitors (sampled 2011 to 2019). The 2011 to 2022 test used Atmos Energy, Lazy Daz, and Bloodworth along with the earlier years at the two community monitors, and TVA Substation was set aside as an in-plant monitor.

Script: `code/poster_figures/fig7_study_area.py`, which saves `Fig1_study_area_map`.

Figure S2. Mean daily Smell MyCity reports in Pittsburgh by each of the eight weather variables tested, on 3,078 days from January 1, 2018 to June 5, 2026. For each panel the days were sorted by that variable and split into 20 groups with the same number of days (fewer for rainfall, where many days share the value zero), and each point is one group.

Script: `code/figures/fig2_weather_drivers.py`, which saves `FigS1_weather_drivers_8panel`.

Figure S3. Mean daily Smell MyCity reports in Louisville by each of the eight weather variables tested, on 2,654 days from March 1, 2019 to June 5, 2026. Drawn as in Figure S2.

Script: `code/figures/fig2b_weather_drivers_louisville.py`, which saves `FigS_weather_drivers_8panel_louisville`.

Figure S4. Training Report. Mean Smell MyCity reports per zip code day (white bars) and the percent of zip code days that were odor events (blue line), by tenth of the out-of-sample ORI, in (a) Pittsburgh (329,346 zip code days, 12.7% odor events overall) and (b) Louisville (95,544 zip code days, 5.4% overall).

Script: `code/poster_figures/fig2_calibration_deciles.py`, which saves `Fig3_calibration_in_training_city`.

Figure S5. Mean measured total VOC, vinyl chloride, and benzene on lower-risk (white) and higher-risk (blue) forecast days at the two community monitors, on 141 sampling dates in 2023 to 2025 (282 monitor-days). Days are split at each monitor's own median ORI, and the bars pool the two monitors. At Elementary alone the ratios were 1.1 for total VOC, 2.8 for vinyl chloride, and 1.4 for benzene, and at Johnson-Riley alone they were 1.5, 2.9, and 1.4. The pooled differences all had p < 0.001 (dates shuffled jointly across the two monitors).

Script: `code/poster_figures/fig3_transfer_to_calvert.py`, which saves `Fig4_transfer_to_Calvert_City`.

Figure S6. The ORI and the days with a Smell MyCity odor report at the most-reported location near Calvert City, June 6 to October 15, 2026. The location filed 29 of the 36 odor reports (rated 2 or higher) in this period, one on each of 29 days. Twelve of those days (41%) and 33 of the 103 other days (32%) were over the alert line (Fisher's exact test, p = 0.38).

Script: `code/analysis/local_reports_vs_ori_figure.py`, with the counts and the test from `code/analysis/local_reports_vs_ori.py`. The reports are pulled by `code/analysis/pull_local_reports.py`.

Figure S7. The share of monitor-days that were high total VOC days (at or above that monitor's 75th percentile) below and above each monitor's median ORI (a) and median HYSPLIT prediction (b), on the same 282 monitor-days (141 dates, 2023 to 2025). ORI: 15% vs 36%. HYSPLIT: 15% vs 36%. Both p < 0.001 (Cochran-Mantel-Haenszel test stratified by monitor). For total VOC the HYSPLIT prediction is the sum of the seven modeled chemicals.

Script: `code/poster_figures/fig4_both_models.py`, which saves `FigA1_both_models_same_monitor_days`.

Figure S8. The same comparison as Figure S7 for vinyl chloride (a, b) and benzene (c, d). High vinyl chloride days must also be detections. Because many samples share the same value, 28% of vinyl chloride and 37% of benzene monitor-days counted as high days. Vinyl chloride: ORI 13% vs 44%, HYSPLIT 8% vs 49%, both p < 0.001. Benzene: ORI 24% vs 51% (p < 0.001), HYSPLIT 31% vs 44% (p = 0.03).

Script: `code/poster_figures/fig4_both_models.py`, which saves `FigA2_both_models_vinyl_chloride_and_benzene`.

Figure S9. Measured against HYSPLIT-predicted daily concentrations of vinyl chloride (a, b) and benzene (c, d) at Calvert City Elementary (a, c) and Johnson-Riley Road (b, d), on the 141 sampling dates (282 monitor-days). Both axes are logarithmic and cover the same range, so the solid line marks where the prediction equals the measurement, and points below it are predicted too high. Dotted lines mark a factor of 10 either side. Non-detects are plotted at half the smallest detected value in that panel. Predictions below 0.01 µg/m³ are plotted at 0.01 as left-pointing triangles. Spearman's ρ for vinyl chloride was 0.49 at Elementary and 0.68 at Johnson-Riley, and for benzene 0.27 and 0.30. The ρ values use the measured and predicted values, not the plotted positions. Measured values are converted from ppbC to µg/m³.

Script: `code/figures/calvert_figures.py` (its S2 block), which saves `FigS2_hysplit_predicted_vs_measured`.

## Tables

Table S1. Results for the earlier version of the ORI. Within-monitor Spearman's ρ with measured concentrations, averaged over monitors, for the earlier version of the ORI (fit in July 2026 on weather data that mixed sources and units, and used on the public forecast until November 2026). P values are from a joint date permutation. The results in the paper use the 2026 refit, which showed no detectable difference from this version (vinyl chloride -0.02, 95% CI -0.08 to 0.03; benzene -0.05, 95% CI -0.12 to 0.02). On the same 282 monitor-days the earlier version differed from HYSPLIT by -0.14 (95% CI -0.26 to -0.03) for vinyl chloride and 0.21 (95% CI 0.06 to 0.36) for benzene.

Scripts: `code/analysis/score_all_dates.py`, `code/analysis/rerun_standard_source.py`, `code/analysis/run_extended.py` and `code/analysis/score_nov2026_c.py` (with `code/analysis/older_monitors/`).

Table S2. Differences between the scores in Figure 1 on the same 282 monitor-days (141 dates, 2023 to 2025). Values are the difference in within-monitor Spearman's ρ, the first score minus the second, with bootstrap 95% CI from resampled dates. For the ORI minus HYSPLIT, the differences for the other pollutants in Figure 1a were -0.21 (-0.34 to -0.08) for EDC, 0.16 (0.04 to 0.29) for 1,3-butadiene, and 0.04 (-0.08 to 0.16) for total VOC. The model fit to the Calvert City monitors scored 0.67 for vinyl chloride and 0.56 for benzene. These comparisons were chosen after the individual results were known and are not adjusted for multiple comparisons.

Scripts: `code/analysis/score_all_dates_refit.py` and `code/analysis/paper_review_checks.py`. `code/analysis/table_s2_unrounded.py` repeats the differences without rounding.

Table S3. The ORI compared with stagnation and inversion measures at the two community monitors (141 dates, 282 monitor-days, 2023 to 2025). Values are within-monitor Spearman's ρ. Differences are the ORI minus the measure, with bootstrap 95% CI from resampled dates. These comparisons were chosen after the main results were known and are not adjusted for multiple comparisons.

Script: `code/analysis/paper_review_checks.py`. `code/analysis/table_s3_unrounded.py` repeats it without rounding.
