set -e
python3 run.py write > write.log 2>&1
caffeinate -i python3 run.py read > read.log 2>> read.err
echo done; find out/degraded -name '*.json' | wc -l
