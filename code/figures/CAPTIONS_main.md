# Figure captions, main text

Captions as in the manuscript draft of 20 December 2026. Under each caption is the script in this repository that
makes the figure and the file name it saves. The numbers quoted in a caption come from that script or from the
analysis script named with it.

Figure 1. Calvert City, within-monitor Spearman's ρ with the measured level on the same 282 monitor-days (141 dates, 2023 to 2025). (a) The ORI and HYSPLIT for vinyl chloride, EDC, benzene, 1,3-butadiene, and total VOC. Chemicals made at the complex are left of the dashed line and chemicals with many sources are right of it. (b) The same comparison for vinyl chloride and benzene, with hours downwind and the ORI plus hours downwind added. Whiskers are 95% CIs from resampling dates. Differences between scores were tested on the same resampled dates (Table S2), so two scores can differ even when their whiskers overlap. In (a), the 95% CI of the difference between the ORI and HYSPLIT excluded zero for every pollutant except total VOC. These comparisons were chosen after the individual results were known and are not adjusted for multiple comparisons.

Script: `code/poster_figures/fig8_which_model_for_which_pollutant.py`, which saves `Fig5_which_model_for_which_pollutant`. The whiskers are read from `all_dates_refit_score_ci.json`, written by `code/analysis/score_ci_all_dates_refit.py`.

Figure 2. The public HYSPLIT plume model for the Calvert City complex, shown for February 15, 2025. It uses 3 km HRRR weather and EPA TRI emissions for each facility.

Script: `code/poster_figures/poster_screenshot.py`, which turns a screenshot of the public plume site into `Fig6_modeled_plume_transport`.
