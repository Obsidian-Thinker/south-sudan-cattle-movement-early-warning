# Special Events and Calendar Features

The calendar is a context layer, not a list of causes. It records dates that
could change cattle movement, resource competition, political activity,
mobility, reporting coverage, or security posture. The model must estimate
their effects from the data rather than assigning a hand-written risk bonus.

The tracked calendar is [data/special_events_2021_2026.csv](../data/special_events_2021_2026.csv).
It includes:

- South Sudan national commemorations and holidays: SPLA Day, Independence
  Day, Martyrs' Day, Veterans' Day, Christmas, Labour Day, and others.
- Ramadan, Eid al-Fitr, Day of Arafah, and Eid al-Adha for 2021–2026.
- The 2024 planned election date marked as postponed and the announced 2026
  planned election date marked as uncertain.
- Seasonal cattle-migration windows, including the broad dry-season window and
  more specific Jonglei and Warrap–Western Bahr el Ghazal windows.

The national dates are documented by South Sudan's Ministry of Information,
Communication, Technology and Postal Services. Its page lists SPLA Day on 16
May, Independence Day on 9 July, Martyrs' Day on 30 July, and Veterans' Day on
18 August. Islamic dates are provisional because observance can vary with local
moon-sighting; the source and confidence are stored per row.

## Expected mechanisms to test

| Calendar feature | Plausible pathway | Test design |
|---|---|---|
| Dry-season cattle migration | Water and pasture scarcity may move herds toward shared resources, increasing convergence and route competition | Interact the window with Landsat water, CHIRPS rainfall, forage, and Admin 1 conflict counts |
| Jonglei / Warrap–Western Bahr el Ghazal migration | Movement routes are geographically specific rather than national | Compare only matching Admin 1 units; do not apply the same effect everywhere |
| Ramadan | Changes in working hours, travel, markets, gatherings, reporting, and aid access | Estimate a calendar effect while controlling for month and rainfall; do not assume direction |
| Eid al-Fitr | Post-Ramadan travel, family gatherings, markets, and reporting may change | Use a short event window and test event count and fatality outcomes separately |
| Eid al-Adha | Livestock sacrifice and market activity may affect cattle-related mobility and interactions | Test interaction with cattle suitability and local conflict history; avoid treating all South Sudan as equally affected |
| Independence, SPLA, Martyrs', Veterans' Days | Politically salient gatherings and security posture may affect mobility, reporting, or local tensions | Use ±7-day windows and compare against matched non-event weeks |
| Planned elections | Registration, campaigning, political disputes, and security posture may change before the nominal date | Use a ±90-day lead window and a shorter post-date window; keep `status` and uncertainty visible |

## How the features are generated

```bash
python3 scripts/build_special_events_calendar.py

python3 scripts/add_special_event_features.py \
  --labels data/private/acled_south_sudan_admin1_weekly_2025.csv \
  --output data/private/acled_south_sudan_admin1_weekly_2025_with_calendar.csv
```

The feature builder uses a default ±7-day window for point events and a
separate ±90-day/30-day window for planned election milestones. Seasonal rows
already contain date ranges. Geographic rows are applied only to matching
Admin 1 units; national rows apply nationally.

The ACLED preparation step creates a complete Admin 1 × Saturday-week panel,
including zero-event weeks. Without those explicit zeros, every retained row
would be an event-positive row and holiday comparisons would be invalid.

## Initial descriptive check

Using the current aggregate release and the 2021–2024 panel:

- Dry-season migration windows had a political-violence event in about 75.9%
  of Admin 1/week rows versus 72.7% outside the window.
- Ramadan rows were about 73.2% positive versus 74.4% outside the window.
- Eid al-Adha rows were about 69.2% positive versus 74.5% outside the window.
- The planned-election window was about 69.3% positive versus 74.6% outside.

These are unadjusted descriptive comparisons, not causal effects. They are
confounded by season, geography, reporting coverage, and the fact that the
calendar windows overlap. The 2025 holdout gives a useful stress test: for
example, Eid al-Adha was more intense than its non-Eid baseline in 2025, unlike
the historical aggregate. That instability is exactly why the calendar stays
out of the EWI until it survives the pre-registered holdout evaluation.

## Evaluation rule

The calendar features should first be evaluated in an ablation:

1. Satellite/environmental baseline.
2. Baseline plus lagged aggregate conflict history.
3. Baseline plus migration-season features.
4. Baseline plus religious/national calendar features.
5. Full candidate model, only if the additions improve the 2025 holdout.

Use 2021–2024 for development, 2025 as the untouched holdout, and 2026 as
current monitoring/partial evaluation. The calendar must be coded using only
information that was known by each historical analysis date. A later article
that explains a past holiday or election cannot be used as if it were a
real-time forecast input.

## Sources

- [South Sudan national holidays](https://mictps.gov.ss/national-holidays/)
- [UNMISS on seasonal cattle migration](https://unmiss.unmissions.org/en/node/23566)
- [IOM Jonglei cattle migration outlook](https://dtm.iom.int/sites/g/files/tmzbdl1461/files/maps/DTM%20SSD%20Jonglei%20Cattle%20Migration%20Map_0.pdf)
- [Islamic calendar for South Sudan 2026](https://www.islamiccal.com/en/gregorian-calendar/south_sudan/2026/)
- [Associated Press report on the planned 2026 election date](https://apnews.com/article/south-sudan-election-3a72362c73baaae7843ea3fad86f03d)
