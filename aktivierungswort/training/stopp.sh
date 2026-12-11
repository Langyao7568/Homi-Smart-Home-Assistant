#!/usr/bin/env bash
# Stoppt das Nachtraining v2 auf PC 2 (Umzug nach PC 1). Loescht nichts.
for p in $(pgrep -f 'nachtlauf.sh|trainieren.sh|model_train_eval'); do
  [ "$p" != "$$" ] && [ "$p" != "$PPID" ] && kill "$p" 2>/dev/null
done
sleep 6
for p in $(pgrep -f 'model_train_eval'); do kill -9 "$p" 2>/dev/null; done
sleep 2
echo "--- noch laufend:"; ps -eo pid,etime,rss,args --sort=-rss | grep -v -E 'ps -eo|grep|stopp.sh' | head -12
echo "=== $(date '+%F %T') v2 auf PC 2 gestoppt (Umzug nach PC 1) ===" >> /root/hey_homi/status.txt
tail -n 4 /root/hey_homi/status.txt
grep -a -o 'Step #[0-9]*' /root/hey_homi/lauf2.log | tail -1
du -sh /root/hey_homi; du -sh /root/hey_homi/* 2>/dev/null | sort -h | tail -12; df -h / | tail -1
