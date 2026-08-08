#!/bin/bash
# 每分钟监测一次 Claude API 网络连通性，结果打印到控制台

while true; do
    ts=$(date '+%Y-%m-%d %H:%M:%S')
    echo "===== $ts ====="

    echo "[curl]"
    curl -sI https://api.anthropic.com/v1/messages | head -n 1

    echo "[ping]"
    ping -c 3 api.anthropic.com | tail -n 2

    echo ""
    sleep 60
done