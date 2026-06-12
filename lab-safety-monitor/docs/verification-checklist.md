# 配置与验证清单

## 1. 后端环境验证

运行：

```powershell
cd E:\工业互联网课程设计\lab-safety-monitor
.\setup_backend.ps1
.\verify_all.ps1
```

预期结果：

```text
backend verification passed
verification finished
```

## 2. 后端服务启动验证

运行：

```powershell
.\run_backend.ps1
```

浏览器访问：

```text
http://127.0.0.1:5000/api/health
http://127.0.0.1:5000/api/latest
```

`/api/health` 应返回 `ok: true`。

## 3. 前端验证

打开：

```text
E:\工业互联网课程设计\lab-safety-monitor\frontend\index.html
```

验证项：

- 默认模拟数据会每 2 秒变化。
- 点击“模拟报警”后报警记录增加。
- 点击“关闭设备”后风扇图标停止。
- 启动后端后，把接口地址设为 `http://127.0.0.1:5000/api/latest`，切换到接口模式。

## 4. Arduino 配置验证

打开：

```text
firmware\arduino_uno\lab_node_uno\lab_node_uno.ino
```

确认：

- DHT 接 D2。
- MQ AO 接 A0。
- ACS712 OUT 接 A1。
- 继电器 IN 接 D7。
- 蜂鸣器 I/O 接 D8。
- ESP8266 TX 接 Arduino D10。
- Arduino D11 经分压接 ESP8266 RX。

当前 DHT 类型默认是：

```cpp
#define DHT_TYPE DHT11
```

如果实际是 DHT22，需要改为：

```cpp
#define DHT_TYPE DHT22
```

## 5. ESP8266 配置验证

打开：

```text
firmware\esp8266\wifi_uploader_esp8266\wifi_uploader_esp8266.ino
```

必须替换：

```cpp
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* UPLOAD_URL = "http://10.134.59.204:5000/api/upload";
const char* COMMAND_URL = "http://10.134.59.204:5000/api/command?device_id=lab-node-01";
```

其中 `10.134.59.204` 是当前电脑 WLAN IP。如果换网络，需要改成运行后端电脑的新局域网 IP。

## 6. 硬件上电验证顺序

1. 只接 Arduino + DHT，确认串口输出温湿度。
2. 接 MQ AO 到 A0，确认 smoke 数值变化。
3. 接 ACS712 OUT 到 A1，确认风扇启动后 current 上升。
4. 接继电器 D7，确认可控制 12V 风扇启停。
5. 接蜂鸣器 D8，确认报警时发声。
6. 接 ESP8266 串口，确认后端收到数据。

## 7. 当前未完成的真实硬件项

- 缺少电压检测模块，电压字段当前用 12.0V 估算。
- 未接线前无法验证真实传感器读数。
- 未替换 ESP8266 WiFi 和服务器地址前，无法进行真实上传。
