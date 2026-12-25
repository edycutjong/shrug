#!/bin/sh
# in container: /p = project (read-only), /s = spike scripts, /out = results. $1 = name, $2 = N, $3 = tests path
cd /p; export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/p:/s REC_OUT=/out/$1.jsonl; rm -f $REC_OUT
REC_LABEL=default python -m pytest -q --timeout ${T:-5} -p no:cacheprovider -p recp $3 2>&1 | tail -1
for i in $(seq 1 $2); do REC_LABEL=$i python -m pytest -q --timeout ${T:-5} -p no:cacheprovider -p recp --random-order-bucket=module --random-order-seed=$i $3 2>&1 | tail -1 > /out/$1.last; done
wc -l $REC_OUT
