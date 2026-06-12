# 工业互联网课程设计工程总览

当前主线方案已经确定为 `ESP32` 单主控方案，建议后续开发、联调、报告撰写和答辩演示都以 [lab-safety-monitor-esp32](E:\工业互联网课程设计\lab-safety-monitor-esp32) 为准。

## 目录说明

- `lab-safety-monitor-esp32/`
  - 当前使用的主工程。
  - 包含 `ESP32` 固件、`Flask + SQLite` 后端、`Vue + ECharts` 前端和硬件接线说明。
- `lab-safety-monitor/`
  - 旧版参考工程。
  - 采用 `Arduino Uno + ESP8266` 双板方案，可作为方案对比，不建议继续作为主线维护。
- `实验室环境与设备用电安全监测系统完整方案.md/.pdf`
  - 课程设计方案材料，可作为报告正文参考。
- `实验室安全监测前端.html`
  - 早期静态前端原型。
- `04_工业互联网与展示项目/`
  - 过程记录与辅助材料。

## 推荐工作方式

1. 只把 `lab-safety-monitor-esp32/` 当作可运行主工程。
2. `lab-safety-monitor/` 仅保留作“方案演进对比”素材。
3. 课程报告中建议强调：
   - 为什么从 `Arduino Uno + ESP8266` 迁移到 `ESP32`
   - `ESP32` 单板集成采集、控制、联网的优势
   - `Flask + SQLite + Vue` 构成的平台侧闭环

## ESP32 工程快速入口

- 工程根目录： [lab-safety-monitor-esp32](E:\工业互联网课程设计\lab-safety-monitor-esp32)
- 主说明： [README.md](E:\工业互联网课程设计\lab-safety-monitor-esp32\README.md)
- 固件： [esp32_lab_node.ino](E:\工业互联网课程设计\lab-safety-monitor-esp32\firmware\esp32_lab_node\esp32_lab_node.ino)
- 接线说明： [wiring.md](E:\工业互联网课程设计\lab-safety-monitor-esp32\hardware\wiring.md)
- 方案说明： [esp32-plan.md](E:\工业互联网课程设计\lab-safety-monitor-esp32\docs\esp32-plan.md)

## 运行顺序

1. 进入 `lab-safety-monitor-esp32`
2. 执行 `.\setup_backend.ps1`
3. 执行 `.\run_backend.ps1`
4. 执行 `.\run_frontend_vue.ps1`
5. 在 Arduino IDE 中打开 `esp32_lab_node.ino`，填好 WiFi 和后端地址后烧录到 `ESP32`

## 交付建议

- 演示时优先展示 `ESP32` 单主控架构图、接线图和前端实时看板。
- 报告中把双板方案写成“原始设计 / 备选方案”，把 `ESP32` 写成“最终实现方案”。
- 若暂时未接好 `ACS712`，也可以先展示温湿度、烟雾、继电器控制和平台联动，后续再补电流校准。
