#!/bin/bash

MODE_FILE="$HOME/.cache/waybar-weather-mode"
mkdir -p "$(dirname "$MODE_FILE")"

# 如果状态文件不存在，说明是这次会话第一次调用，随机选一个
if [ ! -f "$MODE_FILE" ]; then
    if [ $((RANDOM % 2)) -eq 0 ]; then
        echo "wttr" > "$MODE_FILE"
    else
        echo "metar" > "$MODE_FILE"
    fi
fi

MODE=$(cat "$MODE_FILE")

case "$MODE" in
    wttr)
        exec "$HOME/.config/waybar/scripts/weather.sh"
        ;;
    metar)
        exec "$HOME/.config/waybar/scripts/metar.py"
        ;;
    *)
        # 兜底
        exec "$HOME/.config/waybar/scripts/weather.sh"
        ;;
esac
