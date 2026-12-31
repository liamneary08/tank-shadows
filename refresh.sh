#!/bin/bash
# Refresh everything. Stops at the first failure, so half-finished data never reaches the app.
cd "$(dirname "$0")"; set -o pipefail
[ -f "$HOME/.ccr/ca-bundle.crt" ] && export CURL_CA_BUNDLE=$HOME/.ccr/ca-bundle.crt GDAL_CURL_CA_BUNDLE=$HOME/.ccr/ca-bundle.crt REQUESTS_CA_BUNDLE=$HOME/.ccr/ca-bundle.crt
export GDAL_HTTP_TIMEOUT=60 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
rm -f refresh.status; python3 store.py unpack || exit 1
S="cushing whiting woodriver houston baytown texascity portarthur corpus stjames midland rotterdam fujairah"
for f in 00_official.py 02_images.py 02b_more_images.py 10_radar_images.py "03_measure.py $S" 11_radar_measure.py 04_model.py 05_export.py 06_gasoline.py 07_heat.py 13_radar_test.py 14_radar_sites.py 15_agreement.py 09_app_data.py 21_claim_test.py  19_archive.py 22_watch.py 23_gas.py 24_weekly.py; do
  n=${f%% *}; python3 $f > "log_$n.txt" 2>&1 || { echo "FAILED $n" | tee refresh.status; tail -5 "log_$n.txt"; exit 1; }; echo "ok $n $(date +%H:%M)"
done
python3 store.py pack || exit 1; echo DONE > refresh.status; cat log_22_watch.py.txt 
