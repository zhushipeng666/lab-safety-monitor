# ESP32 单主控课程设计方案

## 1. 方案定位

本项目将原先的 `Arduino Uno + ESP8266` 双板结构合并为 `ESP32` 单主控结构，由 `ESP32` 统一负责：

- 传感器采集
- 继电器控制
- 蜂鸣器报警
- WiFi 联网
- 数据上传与控制指令回读

这更符合工业互联网中“边缘采集节点”的课程表达方式。

## 2. 四层架构

```mermaid
flowchart LR
  A["感知层<br/>DHT / MQ / ACS712 / Relay / Buzzer / 12V Fan"] --> B["边缘节点层<br/>ESP32 + WiFi + HTTP"]
  B --> C["平台层<br/>Flask Backend + SQLite"]
  C --> D["应用层<br/>Vue Dashboard + ECharts"]
  D --> C
  C --> B
  B --> A
```

## 3. 数据闭环

```text
传感器 -> ESP32 -> POST /api/upload -> Flask -> SQLite -> Vue 前端
Vue 前端 -> POST /api/control -> Flask -> GET /api/command -> ESP32 -> 继电器
```

## 4. 引脚分配

| 功能 | 模块 | ESP32 引脚 | 说明 |
|---|---|---|---|
| 温度/湿度 | DHT | GPIO 4 | 温湿度采集 |
| 烟雾 | MQ AO | GPIO 34 | 模拟量输入，需分压 |
| 电流 | ACS712 OUT | GPIO 35 | 模拟量输入，需分压 |
| 继电器 | Relay IN | GPIO 26 | 风扇开关控制 |
| 蜂鸣器 | Buzzer I/O | GPIO 27 | 本地报警 |

## 5. 软件复用关系

`ESP32` 方案复用了平台侧大部分能力：

- 后端：`Flask`
- 数据库：`SQLite`
- 前端：`Vue + ECharts`
- 接口：
  - `/api/upload`
  - `/api/latest`
  - `/api/history`
  - `/api/alarms`
  - `/api/stats`
  - `/api/settings`
  - `/api/control`
  - `/api/command`

## 6. 为什么它更适合做最终实现

- 单板即可完成采集和联网，结构更简单
- 不再依赖串口转发，故障点更少
- 更容易说明“边缘节点 + 平台 + 看板”的工业互联网结构
- 更适合后续扩展 `MQTT`、`WebSocket`、多节点等能力

## 7. 现阶段要重点注意的地方

- `ESP32 ADC` 输入上限是 `3.3V`，`MQ` 和 `ACS712` 进入前必须分压
- 继电器模块要确认是否支持 `3.3V` 触发
- `ACS712` 需要做零点校准，否则电流值会漂
- 默认烟雾阈值要按 `ESP32 12-bit ADC` 重新设置，而不是沿用 `Arduino 10-bit ADC`

## 8. 报告撰写建议

课程报告中建议把本方案写成“最终实现方案”，把旧版双板方案写成“前期设计 / 备选方案 / 方案优化前版本”。这样逻辑会更完整：

1. 先提出实验室环境与设备用电安全监测需求
2. 给出双板初始思路
3. 分析双板方案的复杂度和局限
4. 引出 `ESP32` 单主控优化方案
5. 展示最终的软件硬件实现和系统联调结果
