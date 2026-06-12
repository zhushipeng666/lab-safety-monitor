# Lab Safety Monitor 工程框架

本工程用于“基于物联网的实验室环境与设备用电安全监测系统”课程设计。

## 当前实际器件

根据文件夹中的器件图片，当前可用器件为：

- Arduino Uno R3
- ESP8266 NodeMCU
- DHT 四针温湿度传感器，按图片默认为 DHT11
- MQ 系列烟雾/气体传感器模块
- ACS712 5A 电流检测模块
- 1 路 5V 继电器模块
- 有源蜂鸣器模块，高电平触发
- 面包板电源模块
- 12V 风扇，作为被监测实验设备负载

当前缺少：

- DC 0-25V 电压检测模块

因此当前工程先实现：

- 温湿度采集
- 烟雾浓度采集
- 电流采集
- 继电器控制
- 蜂鸣器报警
- ESP8266 WiFi 上传
- Flask 后端接收与存储
- Web 前端展示

当前固定采用方案 A：使用 12V 风扇额定电压与 ACS712 测得电流进行功率估算，即 `power = 12.0 * current`。A2 当前不接线，仅作为后续真实电压采集预留接口。

## 工程目录

```text
lab-safety-monitor/
  README.md
  firmware/
    arduino_uno/
      lab_node_uno.ino
    esp8266/
      wifi_uploader_esp8266/
        wifi_uploader_esp8266.ino
  backend/
    app.py
    requirements.txt
    schema.sql
  frontend/
    index.html
  frontend-vue/
    src/
    package.json
  hardware/
    wiring.md
    arduino_uno_rev3_schematic.pdf
  docs/
    engineering-plan.md
```

## 最小运行链路

1. Arduino Uno 读取传感器。
2. Arduino Uno 通过 D10/D11 软件串口把 JSON 发给 ESP8266。
3. ESP8266 连接 WiFi，并 HTTP POST 到后端 `/api/upload`。
4. Flask 后端写入 SQLite 数据库。
5. 前端访问 `/api/latest` 和 `/api/history` 展示实时数据和曲线。
6. 继电器控制 12V 风扇启停，ACS712 监测风扇运行电流。

## 前端版本

- `frontend/index.html`：无依赖静态版，适合兜底演示。
- `frontend-vue/`：Vue 3 + ECharts 框架版，适合正式展示。

启动框架版前端：

```powershell
.\run_frontend_vue.ps1
```

访问：

```text
http://127.0.0.1:5174/
```

## 当前引脚分配

| 功能 | 模块 | Arduino 引脚 |
|---|---|---|
| 温湿度 | DHT11/DHT22 | D2 |
| 烟雾 | MQ AO | A0 |
| 电流 | ACS712 OUT | A1 |
| 电压 | 固定 12V 额定值 | 不接线 |
| 继电器 | Relay IN | D7 |
| 蜂鸣器 | Buzzer I/O | D8 |
| ESP8266 TX | Arduino RX | D10 |
| ESP8266 RX | Arduino TX | D11，需分压 |

## 安全约束

- 不接 220V 市电。
- 使用 12V 小风扇或小电机模拟设备负载。
- Arduino TX 到 ESP8266 RX 必须经过电阻分压或电平转换。
- 所有模块必须共地。
