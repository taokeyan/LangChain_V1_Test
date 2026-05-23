# 通过 wttr.in 获取城市实时天气（免费、无需 API Key）
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from .logger import LoggerManager

logger = LoggerManager.get_logger()

# 常见英文天气描述 → 中文（wttr.in 默认返回英文）
_WEATHER_ZH = {
    "Sunny": "晴",
    "Clear": "晴",
    "Partly cloudy": "多云",
    "Cloudy": "阴",
    "Overcast": "阴",
    "Mist": "薄雾",
    "Fog": "雾",
    "Light rain": "小雨",
    "Moderate rain": "中雨",
    "Heavy rain": "大雨",
    "Light snow": "小雪",
    "Moderate snow": "中雪",
    "Heavy snow": "大雪",
    "Thunderstorm": "雷阵雨",
    "Light drizzle": "毛毛雨",
    "Patchy rain possible": "可能有雨",
    "Patchy snow possible": "可能有雪",
}


def _to_zh(desc_en: str) -> str:
    return _WEATHER_ZH.get(desc_en, desc_en)


def fetch_realtime_weather(city: str) -> str:
    """
    查询指定城市的当前实时天气，返回供 Agent 使用的中文摘要。

    Args:
        city: 城市名，支持中文（如「北京」）或英文（如「Beijing」）

    Returns:
        包含气温、体感、天气现象、湿度、风速等的字符串
    """
    city = (city or "").strip()
    if not city:
        return "错误：未提供城市名称，无法查询天气。"

    url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"
    req = urllib.request.Request(url, headers={"User-Agent": "LangChain-Quickstart/1.0"})

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        logger.error("天气 API HTTP 错误: city=%s status=%s", city, e.code)
        return f"无法查询「{city}」的天气（HTTP {e.code}），请检查城市名是否正确。"
    except urllib.error.URLError as e:
        logger.error("天气 API 网络错误: city=%s err=%s", city, e)
        return f"无法连接天气服务，请稍后重试。原因：{e.reason}"
    except (json.JSONDecodeError, KeyError, IndexError) as e:
        logger.error("天气 API 响应解析失败: city=%s err=%s", city, e)
        return f"天气服务返回异常，无法解析「{city}」的数据。"

    try:
        current = data["current_condition"][0]
        area = data.get("nearest_area", [{}])[0]
        area_name = (
            area.get("areaName", [{}])[0].get("value")
            or area.get("region", [{}])[0].get("value")
            or city
        )
    except (KeyError, IndexError, TypeError):
        return f"天气服务未返回「{city}」的有效数据，请换一个城市名重试。"

    desc_en = current.get("weatherDesc", [{}])[0].get("value", "未知")
    desc_zh = _to_zh(desc_en)
    temp_c = current.get("temp_C", "?")
    feels_c = current.get("FeelsLikeC", "?")
    humidity = current.get("humidity", "?")
    wind_kmph = current.get("windspeedKmph", "?")
    wind_dir = current.get("winddir16Point", "")
    obs_time = current.get("observation_time", "").strip()

    queried_at = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    lines = [
        f"【实时天气】{area_name}",
        f"观测时间（当地）: {obs_time or '未知'}",
        f"查询时间（本地）: {queried_at}",
        f"天气: {desc_zh}（{desc_en}）",
        f"气温: {temp_c}°C，体感: {feels_c}°C",
        f"相对湿度: {humidity}%",
        f"风速: {wind_kmph} km/h {wind_dir}".strip(),
    ]
    precip = current.get("precipMM")
    if precip and float(precip) > 0:
        lines.append(f"降水量: {precip} mm")

    result = "\n".join(lines)
    logger.info("实时天气查询成功: city=%s area=%s", city, area_name)
    return result
