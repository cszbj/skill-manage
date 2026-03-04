---
author: lucifer
description: 获取指定城市的当前天气信息，包括天气状态、温度、湿度和风速。
license: Proprietary
name: weather
timeout: 30
version: 1.0.0
---

# 获取指定城市的当前天气信息，包括天气状态、温度、湿度和风速。

# Weather Skill

**Name:** Weather  
**Description:** 获取指定城市的当前天气信息，包括天气状态、温度、湿度和风速。  
**Category:** Utility / Information  

---

## Inputs

| Name | Type | Description | Required |
|------|------|-------------|----------|
| city | string | 查询天气的城市名称，例如 "北京"、"上海" | yes |

---

## Outputs

| Name | Type | Description |
|------|------|-------------|
| text | string | 用于直接回复用户的天气描述文本 |
| weather | string | 天气状态，如 "晴"、"多云"、"雨" |
| temperature | number | 当前温度，单位摄氏度 |
| humidity | number | 当前湿度百分比 |
| wind_speed | number | 当前风速，单位 m/s |

---

## Usage Examples

**Example 1**  
**User Input:** 请告诉我北京的天气  
**Bot Response:** 北京目前多云，温度 18°C，湿度 60%，风速 3.2 m/s  

**Example 2**  
**User Input:** 查询上海天气  
**Bot Response:** 上海今天晴，温度 25°C，湿度 55%，风速 2.5 m/s  

---

## Notes

- 建议使用 OpenWeatherMap 或其他天气 API 提供数据。  
- 如果未提供城市名称，Bot 应提示用户输入城市。  
- 可扩展功能：未来可增加天气预报、空气质量或降水概率信息。