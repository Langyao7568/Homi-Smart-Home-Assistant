#!/usr/bin/env bash
cd /root/hey_homi
tail -n 3 status.txt
ps -eo etime,pcpu,rss,args | grep model_train_eval | grep -v grep | head -1 | cut -c1-90
grep -a -o 'Step #[0-9]*: rate[^,]*, accuracy [0-9.]*%, recall [0-9.]*%' lauf_pc1.log | tail -1
grep -a -E 'Cutoff|Error|Traceback|Killed' lauf_pc1.log | tail -6
free -g | sed -n 2p
