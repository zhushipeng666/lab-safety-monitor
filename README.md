# Lab Safety Monitor

## 基于 ESP32 的实验室环境与设备用电安全监测系统

一个完整的物联网（IoT）监测系统，基于 ESP32 微控制器实时采集实验室温湿度、烟雾浓度、负载电流等数据，通过 Wi-Fi 传输至 Flask 后端进行分析与存储，并由 Vue 3 + ECharts 前端看板提供可视化管理与远程控制。

> 本项目实现了一个典型的工业物联网四层架构（感知层 → 网络层 → 平台层 → 应用层），适合作为毕业设计、课程设计或 IoT 入门学习的参考实现。

---

## 系统架构

```
┌────────────────────────────────────────────────────┐
│                    应用层 (Vue 3 + ECharts)          │
│         实时看板 / 趋势分析 / 告警中心 / 远程控制     │
├────────────────────────────────────────────────────┤
│              平台层 (Flask + SQLite)                 │
│       REST API / 数据存储 / 告警规则 / 能耗统计      │
├────────────────────────────────────────────────────┤
│                网络层 (Wi-Fi / HTTP)                 │
│           JSON 数据传输 / 指令下发 / 配置同步         │
├────────────────────────────────────────────────────┤
│              感知层 (ESP32 + 传感器)                 │
│     DHT11/DHT22 · MQ-2 · ACS712 · 继电器 · 蜂鸣器   │
└────────────────────────────────────────────────────┘
```

## 功能特性

- **环境监测** — 温湿度 (DHT11/DHT22)、烟雾浓度 (MQ-2)、负载电流 (ACS712) 实时采集
- **设备控制** — 继电器远程控制风扇/设备启停，支持平台端一键操作
- **多级告警** — 四级告警体系（正常 / 注意 / 警告 / 危险），蜂鸣器本地声光提示
- **能耗统计** — 当日 / 累计用电量 (Wh/kWh) 与运行时长自动计算
- **数据看板** — 实时指标卡片、多轴趋势折线图、告警记录表、在线状态指示
- **阈值配置** — 告警阈值在线调整，即时生效，无需重新烧录固件
- **仿真模式** — 前端内置仿真数据模式，无需硬件即可体验完整功能

## 技术栈

| 层级 | 技术 |
|------|------|
| 主控芯片 | ESP32 (Arduino 框架) |
| 传感器 | DHT11/DHT22、MQ-2 烟雾传感器、ACS712 电流传感器 |
| 执行器 | 5V 继电器模组、有源蜂鸣器 |
| 后端 | Python 3 + Flask 3.x，RESTful API |
| 数据库 | SQLite |
| 前端 | Vue 3 + Vite + ECharts 6 + Lucide Icons |
| 通信 | Wi-Fi 802.11 b/g/n，HTTP JSON |

## 项目结构

```
lab-safety-monitor/                 # 旧版参考 (Arduino Uno + ESP8266 双板方案)
lab-safety-monitor-esp32/           # 当前主工程 (ESP32 单主控方案)
├── backend/                        # Flask 后端
│   ├── app.py                      # API 服务主程序
│   ├── schema.sql                  # 数据库表结构
│   ├── requirements.txt            # Python 依赖
│   └── verify_backend.py           # 接口测试脚本
├── firmware/
│   └── esp32_lab_node/
│       └── esp32_lab_node.ino      # ESP32 固件代码
├── frontend-vue/                   # Vue 3 前端
│   ├── src/
│   │   ├── App.vue                 # 主页面组件
│   │   ├── main.js                 # 应用入口
│   │   └── styles.css              # 全局样式
│   ├── package.json
│   └── vite.config.js
├── hardware/
│   └── wiring.md                   # 硬件接线说明
└── docs/
    └── esp32-plan.md               # 方案设计文档
```

## 快速开始

### 环境要求

- **Python** ≥ 3.9
- **Node.js** ≥ 18
- **Arduino IDE** (用于 ESP32 固件烧录)
- **ESP32 开发板** + 传感器模组 (硬件模式)

### 1. 启动后端

```powershell
cd lab-safety-monitor-esp32
.\setup_backend.ps1   # 首次运行：创建虚拟环境并安装依赖
.\run_backend.ps1     # 启动 Flask 服务 (端口 5000)
```

### 2. 启动前端

```powershell
cd lab-safety-monitor-esp32
.\run_frontend_vue.ps1   # 启动 Vite 开发服务器 (端口 5175)
```

访问 `http://localhost:5175` 即可打开看板。前端默认以仿真模式运行，无需硬件。

### 3. 烧录固件 (硬件模式)

1. 在 Arduino IDE 中打开 `lab-safety-monitor-esp32/firmware/esp32_lab_node/esp32_lab_node.ino`
2. 修改文件顶部的 Wi-Fi 名称、密码和服务器地址
3. 选择开发板 `ESP32 Dev Module`，烧录
4. 按 `hardware/wiring.md` 完成传感器接线

### 4. 一键启动

```powershell
cd lab-safety-monitor-esp32
.\start_all.ps1   # 同时启动后端和前端
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/upload` | ESP32 上传传感器数据 |
| GET | `/api/latest` | 获取最新传感器读数 |
| GET | `/api/history?limit=N` | 获取历史记录 |
| GET | `/api/alarms?limit=N` | 获取告警记录 |
| GET | `/api/stats` | 获取能耗统计 |
| GET | `/api/status` | 获取设备在线状态 |
| GET/POST | `/api/settings` | 读取/修改告警阈值 |
| POST | `/api/control` | 下发设备控制指令 |
| GET | `/api/command?device_id=X` | ESP32 获取待执行指令 |
| GET | `/api/health` | 系统健康检查 |

## 数据库

系统使用 SQLite 数据库，包含四张表：

- `sensor_data` — 传感器采集记录
- `alarm_records` — 告警事件记录
- `settings` — 系统配置键值对
- `device_commands` — 设备控制指令队列

数据库文件首次启动时自动创建，无需手动初始化。

## 方案演进

本项目从原始的 `Arduino Uno + ESP8266` 双板方案演进至 `ESP32` 单主控方案，主要优势：

- **架构简化** — 单 MCU 完成采集、控制、联网全部功能，减少板间通信开销
- **ADC 精度提升** — 12 位 ADC (0-3.3V) 替代 10 位 ADC (0-5V)，配合分压电路实现更高精度采样
- **扩展性强** — 支持 OLED 显示、更多 GPIO 外设
- **可靠性提升** — 减少串口通信环节，降低故障点

旧版代码保留于 `lab-safety-monitor/` 目录，可供方案对比参考。

## 适用场景

- 高校实验室、机房等场所的环境与设备安全监测
- 工业物联网 (IIoT) 教学演示与课程设计参考
- ESP32 + 传感器 入门实践项目
- 小型设备远程监控与能耗管理

## License

MIT License — 详见 [LICENSE](./LICENSE) 文件
