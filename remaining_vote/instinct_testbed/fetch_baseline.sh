#!/bin/sh
# Step: Round 7: pre-election county baseline. Status: data.  Index: SCRIPTS.md
# Public 2024 county presidential results (no key), used as the Tier 1 pre-election baseline.
# Source: https://github.com/tonmcg/US_County_Level_Election_Results_08-24
mkdir -p probe2/baseline
curl -sf -o probe2/baseline/pres2024_county.csv \
  https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master/2024_US_County_Level_Presidential_Results.csv
