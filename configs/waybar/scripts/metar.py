#!/usr/bin/env python3
import json
import re
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

STATION = "ZSOF"  # 合肥新桥机场
CACHE_FILE = Path.home() / ".cache" / "waybar_metar_zsof.txt"


def fetch_metar():
    urls = [
        f"https://tgftp.nws.noaa.gov/data/observations/metar/stations/{STATION}.TXT",
        f"https://aviationweather.gov/api/data/metar?ids={STATION}&format=raw",
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Waybar-METAR)"}

    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                text = resp.read().decode("utf-8", errors="ignore")
                m = re.search(rf"\b{STATION}\s+\d{{6}}Z[^\r\n]*", text)
                if m:
                    raw = m.group(0).strip()
                    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
                    CACHE_FILE.write_text(raw, encoding="utf-8")
                    return raw, False
        except Exception:
            continue

    if CACHE_FILE.exists():
        return CACHE_FILE.read_text(encoding="utf-8").strip(), True
    return None, True


def cvt_temp(x):
    return -int(x[1:]) if x.startswith("M") else int(x)


def parse_metar(raw):
    tokens = raw.split()
    now = datetime.now(timezone.utc)

    obs_utc = "未知"
    obs_local = "未知"

    for t in tokens:
        m = re.fullmatch(r"(\d{2})(\d{2})(\d{2})Z", t)
        if m:
            day, hour, minute = map(int, m.groups())
            dt = now.replace(day=day, hour=hour, minute=minute,
                             second=0, microsecond=0)
            if dt > now + timedelta(days=1):
                if dt.month == 1:
                    dt = dt.replace(year=dt.year - 1, month=12)
                else:
                    dt = dt.replace(month=dt.month - 1)
            obs_utc = dt.strftime("%H:%M UTC")
            obs_local = (dt + timedelta(hours=8)).strftime("%H:%M 北京时间")
            break

    temp = dew = None
    for t in tokens:
        m = re.fullmatch(r"(M?\d{2})/(M?\d{2})", t)
        if m:
            temp = cvt_temp(m.group(1))
            dew = cvt_temp(m.group(2))
            break

    wind_desc = "静风"
    for t in tokens:
        m = re.fullmatch(r"(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(MPS|KT)", t)
        if m:
            d, s, g, u = m.groups()
            s_val = int(s)
            s_ms = s_val * 0.514444 if u == "KT" else s_val
            if d == "VRB":
                d_text = "风向不定"
            else:
                deg = int(d)
                dirs = ["北", "东北", "东", "东南", "南", "西南", "西", "西北", "北"]
                d_text = dirs[round(deg / 45) % 8] + "风"
            gust = f" 阵风 {g}{u}" if g else ""
            wind_desc = f"{d_text} {deg if d != 'VRB' else ''}° {s_val}{u} (约 {s_ms:.1f} m/s){gust}"
            break

    qnh = None
    for t in tokens:
        m = re.fullmatch(r"Q(\d{4})", t)
        if m:
            qnh = int(m.group(1))
            break

    if "CAVOK" in tokens:
        weather_desc = "CAVOK（能见度≥10km，无重要天气）"
        icon = "󰖙"
        css_class = "clear"
    else:
        joined = " ".join(tokens)
        if re.search(r"\b(SN|SG)\b", joined):
            weather_desc, icon, css_class = "降雪", "󰼶", "snow"
        elif re.search(r"\b(TS|TSRA)\b", joined):
            weather_desc, icon, css_class = "雷暴", "󰙾", "storm"
        elif re.search(r"\b(RA|DZ|SHRA)\b", joined):
            weather_desc, icon, css_class = "降雨", "󰖗", "rain"
        elif re.search(r"\b(FG|BR|HZ)\b", joined):
            weather_desc, icon, css_class = "雾/霾", "󰖑", "fog"
        elif re.search(r"\b(OVC|BKN)\d{3}", joined):
            weather_desc, icon, css_class = "阴天/多云", "󰖐", "cloudy"
        elif re.search(r"\b(SCT|FEW)\d{3}", joined):
            weather_desc, icon, css_class = "少云/疏云", "󰖕", "partly"
        else:
            weather_desc, icon, css_class = "晴/无明显天气", "󰖙", "clear"

    temp_str = f"{temp}°C" if temp is not None else "--"
    dew_str = f"{dew}°C" if dew is not None else "--"
    qnh_str = f"Q{qnh} ({qnh} hPa)" if qnh else "未知"

    tooltip_lines = [
        f"✈ 合肥新桥机场 ({STATION})",
        f"温度: {temp_str}   露点: {dew_str}",
        f"天气: {weather_desc}",
        f"风: {wind_desc}",
        f"气压: {qnh_str}",
        f"观测时间: {obs_local} ({obs_utc})",
        f"原始 METAR: {raw}",
    ]

    return {
        "text": f"{icon} {temp_str}",
        "tooltip": "\n".join(tooltip_lines),
        "class": css_class,
        "alt": css_class,
    }


def main():
    raw, from_cache = fetch_metar()
    if not raw:
        print(json.dumps({
            "text": "󰖐 METAR 离线",
            "tooltip": "无法获取 ZSOF METAR 数据，请检查网络或代理。",
            "class": "offline",
        }, ensure_ascii=False))
        return

    data = parse_metar(raw)
    if from_cache:
        data["tooltip"] += "\n⚠ 当前显示的是本地缓存数据"
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
