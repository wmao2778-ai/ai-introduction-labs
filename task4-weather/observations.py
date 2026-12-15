"""读取规范观测或 RP5 导出。所有时间显式转成 UTC+8，不使用目标日拟合。"""
from datetime import datetime, timedelta, timezone, time
from pathlib import Path
from collections import defaultdict
import csv
import gzip
import io
import math
import numpy as np

TZ = timezone(timedelta(hours=8))


def parse_time(value):
    value = str(value).strip()
    try:
        result = datetime.fromisoformat(value)
    except ValueError:
        for fmt in ["%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"]:
            try:
                result = datetime.strptime(value, fmt)
                break
            except ValueError:
                pass
        else:
            raise ValueError(f"无法识别时间：{value}")
    return result.replace(tzinfo=TZ) if result.tzinfo is None else result.astimezone(TZ)


def number(value):
    try:
        x = float(str(value).strip().replace(",", "."))
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def read_csv(path):
    path = Path(path)
    raw = gzip.open(path, "rb").read() if path.suffix == ".gz" else path.read_bytes()
    for encoding in ["utf-8-sig", "utf-16", "cp1251"]:
        try:
            text = raw.decode(encoding)
            break
        except UnicodeError:
            continue
    else:
        raise ValueError("无法解码 CSV")
    lines = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if not lines:
        raise ValueError("观测文件为空")
    delimiter = ";" if lines[0].count(";") > lines[0].count(",") else ","
    reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter=delimiter)
    fields = [f.strip().lstrip('\ufeff') for f in reader.fieldnames]
    timestamp_key = next((f for f in fields if f == "timestamp" or "local time" in f.lower() or "当地时间" in f), fields[0])
    def choose(options):
        return next((f for f in fields if f in options), None)
    temp_key, humidity_key, dew_key = choose(["temp_c", "T"]), choose(["humidity_pct", "U"]), choose(["Td", "dewpoint_c"])
    if temp_key is None:
        raise ValueError("没有找到气温字段 T / temp_c")
    observations, skipped, derived = {}, 0, 0
    for source in reader:
        row = {k.strip().lstrip('\ufeff'): v for k, v in source.items() if k is not None}
        try:
            stamp = parse_time(row[timestamp_key])
        except ValueError:
            skipped += 1
            continue
        temp = number(row.get(temp_key))
        humidity = number(row.get(humidity_key)) if humidity_key else None
        if temp is None or not -60 <= temp <= 60:
            skipped += 1
            continue
        dew = number(row.get(dew_key)) if dew_key else None
        if humidity is None and dew is not None:
            # METAR 若仅给气温和露点，用 Magnus 公式估算湿度，来源记录 derivedHumidity。
            humidity = 100 * math.exp(17.625 * dew / (243.04 + dew) - 17.625 * temp / (243.04 + temp))
            derived += 1
        humidity = humidity if humidity is not None and 0 <= humidity <= 100 else None
        observations[stamp] = {"timestamp": stamp, "temp_c": temp, "humidity_pct": humidity}
    rows = sorted(observations.values(), key=lambda r: r["timestamp"])
    return rows, {"rows": len(rows), "skipped": skipped, "derivedHumidity": derived, "timestampColumn": timestamp_key,
                  "tempColumn": temp_key, "humidityColumn": humidity_key, "dewpointColumn": dew_key,
                  "timezone": "UTC+08:00", "duplicatePolicy": "同一时间戳保留最后一条有效观测"}


def daily_groups(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["timestamp"].date()].append(row)
    return groups


def feature_vector(groups, target_date, lookback=7):
    """只读取目标日零点之前已完成的日观测，不要求目标日任何天气输入。"""
    features, names, used = [], [], []
    for lag in range(1, lookback + 1):
        day = target_date - timedelta(days=lag)
        rows = groups.get(day, [])
        if len(rows) < 4:
            return None
        temps = [r["temp_c"] for r in rows]
        humidities = [r["humidity_pct"] for r in rows if r["humidity_pct"] is not None]
        features.extend([float(np.mean(temps)), min(temps), max(temps), float(np.mean(humidities)) if humidities else float("nan")])
        names.extend([f"d-{lag}_temp_mean", f"d-{lag}_temp_min", f"d-{lag}_temp_max", f"d-{lag}_humidity_mean"])
        used.extend(r["timestamp"] for r in rows)
    previous = groups[target_date - timedelta(days=1)]
    for hour in [8, 14, 20, 23]:
        before = [r for r in previous if (r["timestamp"].hour, r["timestamp"].minute, r["timestamp"].second) <= (hour,0,0)]
        if before:
            row = before[-1]
            features.extend([row["temp_c"], row["humidity_pct"] if row["humidity_pct"] is not None else float("nan")])
        else:
            features.extend([float("nan"), float("nan")])
        names.extend([f"previous_day_at_or_before_{hour}_temp", f"previous_day_at_or_before_{hour}_humidity"])
    doy = target_date.timetuple().tm_yday
    angle = 2 * math.pi * doy / 365.2425
    features.extend([math.sin(angle), math.cos(angle)])
    names.extend(["day_of_year_sin", "day_of_year_cos"])
    assert max(used) < datetime.combine(target_date, time(), TZ)
    return {"x": features, "names": names, "lastObservation": max(used).isoformat()}


def build_samples(rows, lookback=7):
    groups, samples = daily_groups(rows), []
    for row in rows:
        stamp = row["timestamp"]
        # 目标是当地时间 15:00 的观测，不将其他时刻或日均数值当作标签。
        if (stamp.hour, stamp.minute, stamp.second) != (15, 0, 0):
            continue
        result = feature_vector(groups, stamp.date(), lookback)
        if result is not None:
            samples.append({**result, "date": stamp.date().isoformat(), "timestamp": stamp.isoformat(),
                            "y": [row["temp_c"], row["humidity_pct"]]})
    return samples
