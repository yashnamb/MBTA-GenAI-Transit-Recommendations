# Multi-Source Alert Feed — North Station → Park Street

**Trip date:** August 11, 2025 · **Departure:** 4:12 PM · **Line:** Green Line (E/D)

This file is the second input to Stage 3 (LLM summarization). It aggregates
alerts from official and unofficial sources, mirroring the paper's Experiment 4.4
("Combining Analytics Insights with Multi-Source Alerts"). In production these
records were pulled from the MBTA `/alerts` endpoint plus lightweight web
scraping; here they are captured as a static snapshot so the demo runs offline.

---

## Official MBTA Alerts (`/alerts` endpoint)

- **Kenmore — Escalator 430** (Lobby to busway/street) unavailable due to maintenance.
  Start: 2025-08-11T08:28:00-04:00 · End: none
- **Hynes Convention Center — Escalator 315** (Kenmore & West platform to paid lobby)
  unavailable Mon Aug 11 through Fri Aug 29 due to maintenance.
  Start: 2025-08-11T03:00:00-04:00 · End: 2025-08-30T02:59:00-04:00

## Social Media Alerts

### Boston.com
- "MBTA service disruptions are here. Here's what to know." — changes will impact the
  Blue, Orange, Lowell, and Fitchburg lines this month. (August 4, 2025)

### X (Twitter)
- **Green Line:** Delays of about 15 minutes due to a disabled train near Park Street.
  Trains may stand by at stations.
- "Just saw a window pop out of a Red Line car @MBTA — just happened at Park Street
  station." (5:43 PM · Jul 12, 2019) *(historical, low relevance)*

## Event Schedules

### TD Garden (adjacent to North Station)
- WWE Friday Night SmackDown — August 15, 2025 @ 7:30 PM
- Disney Descendants / Zombies — August 25, 2025 @ 7:00 PM
- **PRESEASON: Bruins vs. Flyers — August 11, 2025 @ 5:00 PM**  *(same day as trip)*
