# Lab Safety Monitor ESP32

这是“基于物联网的实验室环境与设备用电安全监测系统”的 `ESP32` 主工程，也是当前推荐继续开发和课程答辩使用的版本。

## 为什么选 ESP32

相比旧版 `Arduino Uno + ESP8266` 双板方案，`ESP32` 更适合作为最终实现：

- 单板完成采集、控制、联网，结构更清晰
- 自带 WiFi，省去串口转发链路
- 减少 5V/3.3V 串口互联带来的不稳定因素
- 更容易在报告中表述为“边缘采集节点”

## 系统架构

```text
DHT / MQ / ACS712 / Relay / Buzzer / OLED / 12V Fan
                  |
                ESP32
                  |
             WiFi + HTTP
                  |
         Flask Backend + SQLite
                  |
         Vue Dashboard + Control
```

## 当前实现能力

- 温湿度采集：`DHT11 / DHT22`
- 烟雾模拟量采集：`MQ`
- 电流采集：`ACS712`
- 风扇启停控制：`Relay`
- 本地声光提示：`Buzzer`
- 数据上传：`POST /api/upload`
- 指令回读：`GET /api/command`
- 平台看板：历史趋势、报警记录、能耗估算、阈值设置

## 目录说明

```text
lab-safety-monitor-esp32/
  firmware/
    esp32_lab_node/
      esp32_lab_node.ino
  backend/
    app.py
    schema.sql
    requirements.txt
    verify_backend.py
  frontend-vue/
    src/
    package.json
  hardware/
    wiring.md
  docs/
    esp32-plan.md
  setup_backend.ps1
  run_backend.ps1
  run_frontend_vue.ps1
  verify_all.ps1
```

## 快速启动

### 1. 启动后端

```powershell
.\setup_backend.ps1
.\run_backend.ps1
```

后端默认地址：

```text
http://127.0.0.1:5000
```

### 2. 启动前端

```powershell
.\run_frontend_vue.ps1
```

前端默认地址：

```text
http://127.0.0.1:5175/
```

### 3. 烧录 ESP32 固件

打开 [esp32_lab_node.ino](E:\工业互联网课程设计\lab-safety-monitor-esp32\firmware\esp32_lab_node\esp32_lab_node.ino)，先替换下面 3 个占位项：

- `YOUR_WIFI_SSID`
- `YOUR_WIFI_PASSWORD`
- `YOUR_SERVER_IP`

例如后端运行在电脑 `192.168.1.100`，则固件中的 `BACKEND_BASE_URL` 可写成：

```cpp
#define BACKEND_BASE_URL "http://192.168.1.100:5000"
```

## 默认阈值说明

当前 `ESP32` 主工程按 `12-bit ADC` 采样范围设计，默认烟雾阈值已按 `ESP32` 调整：

- `smoke_warning = 1500`
- `smoke_danger = 2200`

如果你后面做过实测标定，可以直接在前端设置页修改并保存到后端数据库。

## 硬件注意事项

- `ESP32 ADC` 只能接收 `0-3.3V`
- `MQ` 和 `ACS712` 若用 `5V` 供电，其模拟输出进入 `ESP32` 前必须分压
- 继电器模块若对 `3.3V` 触发不稳定，建议换 `3.3V` 兼容模块或加驱动
- `ACS712` 零点和灵敏度需要根据实物做一次校准

详细见 [hardware/wiring.md](E:\工业互联网课程设计\lab-safety-monitor-esp32\hardware\wiring.md)。

## 和旧方案的关系

[lab-safety-monitor](E:\工业互联网课程设计\lab-safety-monitor) 保留为旧版参考工程，用于说明方案演进过程；后续联调、修 bug、准备答辩，建议都只围绕本目录进行。
