# 已启用拓展功能说明

## 1. 风扇运行状态判断

系统根据继电器状态和 ACS712 电流判断 12V 风扇状态。

| 状态 | 判断条件 | 前端显示 |
|---|---|---|
| running | 继电器开启，电流 >= 低电流阈值 | 正常运行 |
| stopped | 继电器关闭，电流接近 0 | 停止 |
| abnormal_stop | 继电器开启，电流接近 0 | 异常停机 |
| unexpected_current | 继电器关闭，仍检测到电流 | 异常带电 |

对应接口：

```text
GET /api/latest
GET /api/status
```

## 2. 估算功率与能耗统计

当前采用方案 A：

```text
估算功率 = 12V 风扇额定电压 x ACS712 电流
估算能耗 = 估算功率 x 运行时间
```

后端按相邻采样点时间差累计能耗，并限制单个间隔最大 10 秒，避免长时间离线造成虚假能耗。

对应接口：

```text
GET /api/stats
```

返回内容包括：

- 今日运行时长
- 今日估算能耗
- 累计估算能耗

## 3. 多级报警

报警等级分为：

| 等级 | 触发情况 |
|---|---|
| notice | 烟雾值升高但未达到危险阈值 |
| warning | 温度/湿度超限、风扇异常停机 |
| danger | 烟雾危险、过流、继电器关闭但仍有电流 |

Arduino 蜂鸣器策略：

| 等级 | 蜂鸣器表现 |
|---|---|
| notice | 短响一次 |
| warning | 连续短响 |
| danger | 长响 |

后端保存报警记录：

```text
GET /api/alarms
```

## 4. 远程控制风扇

前端点击开启/关闭设备后，接口模式下调用：

```text
POST /api/control
```

ESP8266 定时拉取指令：

```text
GET /api/command?device_id=lab-node-01
```

ESP8266 将 `ON` 或 `OFF` 通过串口发给 Arduino，Arduino 控制 D7 继电器。

## 5. 阈值可配置

前端已增加报警阈值配置面板，支持配置：

- 温度上限
- 湿度上限
- 烟雾提醒阈值
- 烟雾危险阈值
- 低电流阈值
- 过流阈值

对应接口：

```text
GET /api/settings
POST /api/settings
```

数据保存到 SQLite 的 `settings` 表。

## 6. 历史数据查询

前端趋势曲线读取最近 30 条历史数据。

对应接口：

```text
GET /api/history?limit=30
```

## 7. 在线状态判断

后端根据最新数据上传时间判断设备在线状态。

默认规则：

```text
超过 10 秒没有收到数据 -> 设备离线
```

对应接口：

```text
GET /api/status
```

## 8. 验证命令

```powershell
cd E:\工业互联网课程设计\lab-safety-monitor
.\verify_all.ps1
```

预期结果：

```text
backend verification passed
verification finished
```

