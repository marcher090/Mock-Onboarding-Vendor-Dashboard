# GlobalBank | Vendor Onboarding Assessment

## Open in Power BI Desktop
1. Extract the **entire** ZIP to a short local directory, for example `C:\BI\BankVendorBI`. Keep `BankVendor.Report` and `BankVendor.SemanticModel` alongside `BankVendor.pbip`.
2. Open `BankVendor.pbip` in a current Windows version of Power BI Desktop. If required, enable Power BI Project / enhanced report format support in Options. Alternatively open `BankVendor.Report/definition.pbir`.
3. Choose **Home > Refresh** to load the embedded synthetic data. There is no external file path, server or credential to configure. If the report theme is not applied, use View > Themes > Browse for themes and select `GlobalBank.theme.json`.
4. To create a conventional single-file report, choose **File > Save As > Power BI Desktop file (*.pbix)**.

## Pages
- Vendor assessment: preferred bidder, focused KPIs, ranking, throughput, funnel, matrix and backlog.
- Performance simulation: monthly throughput, open and overdue applications, SLA and monthly drill-down.
- Weighted scorecard: adjustable relative weights; pending mandatory gates exclude a vendor from preferred-bidder selection.
- Risk and compliance: due diligence and operational risk.
- Commercial analysis: fixed and variable costs, cost per resolved and activated case.
- Model assumptions: vendor inputs and calculation limitations.

## Interactivity and data
Slicers select 3 complexity levels, 1,000–40,000 monthly applications (500 steps), 70%–130% staffing (10-point steps), seasonal/flat demand, 3/6/12-month horizons and 2/3/5/7-day SLAs. Weights are selectable in 5-point steps; clearing or multi-selecting a parameter falls back to its default. Scenario and weight slicers are configured to synchronize across report pages. Select a vendor in a comparison visual to focus the overview. Clear the selection to return to the preferred eligible bidder. The full projection is retained for the overview focused KPI measures. Vendor outcomes are alternative scenarios and must not be added together.

The semantic model embeds 119,448 monthly vendor/scenario rows (3,318 demand/capacity profiles per vendor, 12 months each; four SLA thresholds are stored as columns). Power Query decompresses and imports the data; DAX evaluates the selected scenario, ratios, weighted scores, ranking and conditional formatting. It is not necessary to run Python. `ReproduceSimulation.py` is included to reproduce the underlying CSV for inspection, or as a basis for changing assumptions (changing that CSV alone does not alter the embedded model).

## Verification
`DefaultScenarioCheck.json` contains independent Python results for complex, 18,000 monthly applications, seasonal, 100% staffing, 12 months and 3-day SLA. The simulated throughput, backlog and cost values were generated from daily cohorts, not copied from the static image. All simulated rows passed conservation and capacity checks; the embedded data round-tripped through DEFLATE; all visual field references and bounds were checked. Power BI Desktop is unavailable in the authoring environment: the project has not been opened, refreshed, rendered, or DAX-tested in Desktop. The PBIP is a native project definition, not a compiled PBIX. The visuals and sync/conditional formatting are authored but require Desktop verification. No real vendor data or external benchmarks were used.

Default scenario: Meridian 215,606 resolved, 394 open, 95.85% SLA, $118.09 per resolved case; Apex 207,351 resolved, 8,649 open, 39.34% SLA; Northstar 188,354 resolved, 27,646 open, 5.31% SLA. This more severe stress result reflects the actual queue simulation, not the original illustration.

Model limitations: deterministic uniform daily arrivals, simplified route delays and common ramp; no random events, abandonment or rework; resolved-only SLA excludes overdue open cases (reported separately). All data is fictional.

Format references: Microsoft Learn, Power BI Desktop projects; Power BI Desktop project report folder; Power BI Desktop project semantic model folder.
