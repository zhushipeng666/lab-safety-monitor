# Project: 04_工业互联网与展示项目

## Project Background
这个目录不是单一代码仓库，而是“工业互联网课程设计”中与展示页、仪表盘、课题选择、方案说明相关的资料索引目录。

当前已明确采用的课程设计课题是：
`基于物联网的实验室环境与设备用电安全监测系统`

`04_工业互联网与展示项目` 目录本身主要保存会话归档和分类说明；实际代码、文档和前端产物位于工作区其他目录。

## Workspace Map
- 索引目录：`E:\工业互联网课程设计\04_工业互联网与展示项目`
- 课程设计主工作区：`E:\工业互联网课程设计`
- Arduino Uno + ESP8266 双板方案：`E:\工业互联网课程设计\lab-safety-monitor`
- ESP32 单主控方案：`E:\工业互联网课程设计\lab-safety-monitor-esp32`
- 静态展示页产物：`E:\工业互联网课程设计\实验室安全监测前端.html`
- 方案文档：`E:\工业互联网课程设计\实验室环境与设备用电安全监测系统完整方案.md`

## Tech Stack
- Course Topic: 物联网/工业互联网课程设计
- Backend: Python, Flask 3.0.3
- Database: SQLite
- Frontend A: 原生 HTML 静态页
- Frontend B: Vue 3 + Vite + ECharts + lucide-vue-next
- Firmware Option A: Arduino Uno + ESP8266 NodeMCU
- Firmware Option B: ESP32 单板
- Communication: WiFi + HTTP

## Common Commands
双板方案目录：`E:\工业互联网课程设计\lab-safety-monitor`

```powershell
.\setup_backend.ps1
.\run_backend.ps1
.\run_frontend_vue.ps1
.\verify_all.ps1
```

ESP32 方案目录：`E:\工业互联网课程设计\lab-safety-monitor-esp32`

```powershell
.\setup_backend.ps1
.\run_backend.ps1
.\run_frontend_vue.ps1
.\verify_all.ps1
```

前端访问地址：
- 双板方案 Vue 前端：`http://127.0.0.1:5174/`
- ESP32 方案 Vue 前端：`http://127.0.0.1:5175/`

## Project Architecture
### Directory Structure
```text
04_工业互联网与展示项目/
  AGENTS.md
  分类说明.md
  *.jsonl                       # 相关历史会话归档

lab-safety-monitor/
  backend/                      # Flask + SQLite 后端
  firmware/arduino_uno/         # Arduino Uno 采集固件
  firmware/esp8266/             # ESP8266 WiFi 上传固件
  frontend/                     # 静态 HTML 演示页
  frontend-vue/                 # Vue 3 展示前端
  hardware/                     # 接线与硬件资料
  docs/                         # 工程说明

lab-safety-monitor-esp32/
  backend/                      # Flask + SQLite 后端
  firmware/esp32_lab_node/      # ESP32 单主控固件
  frontend-vue/                 # Vue 3 展示前端
  hardware/                     # 接线说明
  docs/                         # ESP32 方案说明
```

### Entry Points
- 双板方案后端入口：`lab-safety-monitor/backend/app.py`
- 双板方案静态前端：`lab-safety-monitor/frontend/index.html`
- 双板方案 Vue 前端：`lab-safety-monitor/frontend-vue`
- 双板方案 Arduino 固件：`lab-safety-monitor/firmware/arduino_uno/lab_node_uno.ino`
- 双板方案 ESP8266 固件：`lab-safety-monitor/firmware/esp8266/wifi_uploader_esp8266/wifi_uploader_esp8266.ino`
- ESP32 方案后端入口：`lab-safety-monitor-esp32/backend/app.py`
- ESP32 方案固件：`lab-safety-monitor-esp32/firmware/esp32_lab_node/esp32_lab_node.ino`

### Data Flow
双板方案：
1. Arduino Uno 读取 DHT、MQ、ACS712 等传感器。
2. Arduino Uno 通过软件串口把 JSON 发送给 ESP8266。
3. ESP8266 连接 WiFi 后通过 HTTP 上传到 Flask 后端。
4. Flask 写入 SQLite。
5. 前端从 `/api/latest` 和 `/api/history` 拉取数据显示看板。

ESP32 方案：
1. ESP32 直接采集温湿度、烟雾、电流等数据。
2. ESP32 控制继电器和蜂鸣器，并通过 WiFi 上传后端。
3. Flask + SQLite 存储数据，Vue 前端展示。

## Hardware Notes
- 已选课题：实验室环境与设备用电安全监测系统
- 已讨论过的通信器件：ESP8266 NodeMCU 可用于 WiFi 上传
- 双板方案当前可用器件：
  Arduino Uno R3、ESP8266 NodeMCU、DHT11/DHT22、MQ 烟雾传感器、ACS712 5A、1 路 5V 继电器、有源蜂鸣器、面包板电源模块、12V 风扇
- 当前缺少器件：
  DC 0-25V 电压检测模块
- 当前实际工程采用的简化策略：
  先以 12V 风扇作为被监测负载，使用 `power = 12.0 * current` 估算功率；电压采集口预留但暂未实际接线
- 安全约束：
  不接 220V 市电，使用 12V 风扇或小电机模拟实验室设备负载

## Code Style & Conventions
- 该工作区是课程设计混合型项目，包含文档、静态页面、Flask 后端、单片机固件和 Vue 前端。
- 优先保留现有双方案结构，不要把 Arduino+ESP8266 与 ESP32 两条实现线混写成一套。
- 课程设计展示优先保证“可演示、可解释、可写进报告”，其次再追求工程扩展性。
- 若继续补全硬件实现，优先沿当前安全前提推进：低压直流负载、WiFi 上传、网页端展示。

## Key Decisions & Notes
- `04_工业互联网与展示项目` 是资料索引目录，不是唯一实现目录。
- 已从多个历史会话中确认，课程设计最终偏向“实验室环境与设备用电安全监测系统”。
- 工作区中至少已有两条实现路径：
  `lab-safety-monitor` 为 Arduino Uno + ESP8266 双板方案；
  `lab-safety-monitor-esp32` 为 ESP32 单主控方案。
- 双板方案 README 已明确当前没有真实电压检测模块，因此功率由 12V 额定值与电流估算得出。
- 根目录现成产物包括静态前端页面和完整方案文档，后续写报告或做展示时应优先复用。

## User Requirements
- 读取并建立该项目的持久记忆。
- 扫描 `04_工业互联网与展示项目` 结构并初始化一份 `AGENTS.md`。

## Session Log
### 2026-06-09 Session Summary
- 扫描了 `04_工业互联网与展示项目` 目录，确认其主要内容是会话归档与分类说明，而不是常规代码仓库。
- 读取 `分类说明.md` 并校正 UTF-8 编码，提取出该目录与工业互联网课程设计展示相关的定位。
- 从历史 `.jsonl` 会话中提炼出已选课题、候选方向、WiFi 采用 ESP8266、实验室安全监测的硬件思路等关键信息。
- 进一步定位到两个实际工程目录：`lab-safety-monitor` 和 `lab-safety-monitor-esp32`。
- 读取两个工程的 README、依赖与目录结构，整理出技术栈、启动命令、架构链路和当前硬件约束。
- 在本目录初始化了 `AGENTS.md`，作为后续继续推进课程设计的项目记忆入口。
