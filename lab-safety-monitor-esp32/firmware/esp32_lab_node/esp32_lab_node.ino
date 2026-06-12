#include <DHT.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define WIFI_SSID "woyebuzhidao"
#define WIFI_PASSWORD "zh20050127"
#define BACKEND_BASE_URL "http://192.168.43.4:5000"

#define DEVICE_ID "lab-node-01"
#define UPLOAD_URL BACKEND_BASE_URL "/api/upload"
#define COMMAND_URL BACKEND_BASE_URL "/api/command?device_id=" DEVICE_ID
#define SETTINGS_URL BACKEND_BASE_URL "/api/settings"

#define DHT_PIN 4
#define DHT_TYPE DHT11

#define MQ_PIN 34
#define ACS712_PIN 35
#define RELAY_PIN 26
#define BUZZER_PIN 27

#define OLED_ENABLED true
#define OLED_SDA_PIN 21
#define OLED_SCL_PIN 22
#define OLED_WIDTH 128
#define OLED_HEIGHT 64
#define OLED_RESET -1
#define OLED_ADDRESS 0x3C

#define DEVICE_VOLTAGE 12.0
#define RELAY_ACTIVE_LOW false

#define DEFAULT_TEMP_LIMIT 35.0
#define DEFAULT_HUMIDITY_LIMIT 80.0
#define DEFAULT_SMOKE_NOTICE_LIMIT 1500.0
#define DEFAULT_SMOKE_DANGER_LIMIT 2200.0
#define DEFAULT_CURRENT_LOW_LIMIT 0.05
#define DEFAULT_CURRENT_HIGH_LIMIT 1.2

// Full hardware mode: ACS712, relay, fan, MQ, DHT, and buzzer are connected.
#define POWER_MONITOR_ENABLED true

// For a 5.1k(top)-5.1k(bottom) divider, ESP32 sees 1/2 of ACS712 OUT.
#define ADC_REF 3.3
#define ADC_MAX 4095.0
#define DIVIDER_RATIO 2.0
#define ACS712_ZERO_FALLBACK 2.5
#define ACS712_SENSITIVITY 0.185
#define ACS712_DEADBAND_CURRENT 0.08
#define MQ_SAMPLE_COUNT 6
#define TEMP_FILTER_ALPHA 0.70
#define HUMIDITY_FILTER_ALPHA 0.70
#define SMOKE_FILTER_ALPHA 0.85

DHT dht(DHT_PIN, DHT_TYPE);
Adafruit_SSD1306 oled(OLED_WIDTH, OLED_HEIGHT, &Wire, OLED_RESET);

bool relayOn = true;
bool oledReady = false;
bool temperatureFilterReady = false;
bool humidityFilterReady = false;
bool smokeFilterReady = false;
float filteredTemperature = 0.0;
float filteredHumidity = 0.0;
float filteredSmoke = 0.0;
float currentZeroVoltage = ACS712_ZERO_FALLBACK;
float temperatureLimit = DEFAULT_TEMP_LIMIT;
float humidityLimit = DEFAULT_HUMIDITY_LIMIT;
float smokeNoticeLimit = DEFAULT_SMOKE_NOTICE_LIMIT;
float smokeDangerLimit = DEFAULT_SMOKE_DANGER_LIMIT;
float currentLowLimit = DEFAULT_CURRENT_LOW_LIMIT;
float currentHighLimit = DEFAULT_CURRENT_HIGH_LIMIT;
unsigned long lastUpload = 0;
unsigned long lastCommandCheck = 0;
unsigned long lastSettingsSync = 0;

void setup() {
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  analogReadResolution(12);
  analogSetPinAttenuation(MQ_PIN, ADC_11db);
  analogSetPinAttenuation(ACS712_PIN, ADC_11db);
  Serial.begin(115200);
  dht.begin();
  writeRelay(false);
  delay(300);
  calibrateCurrentZero();
  writeRelay(relayOn);
  initOled();
  showOledBoot("WiFi connecting");

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("WiFi connected: ");
  Serial.println(WiFi.localIP());
  showOledBoot(WiFi.localIP().toString());
  fetchSettings();
}

void loop() {
  if (millis() - lastUpload >= 2000) {
    lastUpload = millis();
    uploadSample();
  }

  if (millis() - lastCommandCheck >= 2000) {
    lastCommandCheck = millis();
    fetchCommand();
  }

  if (millis() - lastSettingsSync >= 10000) {
    lastSettingsSync = millis();
    fetchSettings();
  }
}

void uploadSample() {
  float rawTemperature = dht.readTemperature();
  float rawHumidity = dht.readHumidity();
  float temperature = filterSensorValue(rawTemperature, filteredTemperature, temperatureFilterReady, TEMP_FILTER_ALPHA);
  float humidity = filterSensorValue(rawHumidity, filteredHumidity, humidityFilterReady, HUMIDITY_FILTER_ALPHA);

  int rawSmoke = readSmokeAdc();
  int smoke = (int)(filterSensorValue(rawSmoke, filteredSmoke, smokeFilterReady, SMOKE_FILTER_ALPHA) + 0.5);
  float rawCurrent = POWER_MONITOR_ENABLED ? readCurrent() : 0.0;
  float current = rawCurrent;
  int safetySmoke = rawSmoke > smoke ? rawSmoke : smoke;
  float safetyCurrent = rawCurrent > current ? rawCurrent : current;
  bool reportedRelay = relayOn;
  float voltage = reportedRelay ? DEVICE_VOLTAGE : 0.0;
  float power = POWER_MONITOR_ENABLED ? voltage * current : 0.0;

  String fanStatus = POWER_MONITOR_ENABLED
    ? evaluateFanStatus(current)
    : (reportedRelay ? "not_connected" : "stopped");
  String safetyFanStatus = POWER_MONITOR_ENABLED
    ? evaluateFanStatus(safetyCurrent)
    : fanStatus;

  if (shouldCutPower(safetySmoke, safetyCurrent, safetyFanStatus)) {
    if (relayOn) {
      Serial.println("safety cutoff: relay OFF");
    }
    relayOn = false;
    writeRelay(false);
    reportedRelay = false;
    voltage = 0.0;
    power = 0.0;
    fanStatus = POWER_MONITOR_ENABLED ? evaluateFanStatus(current) : "stopped";
  }

  String alarmLevel = evaluateAlarmLevel(temperature, humidity, safetySmoke, safetyCurrent, safetyFanStatus);
  bool alarm = alarmLevel != "normal";

  writeRelay(relayOn);
  driveBuzzer(alarmLevel);
  updateOled(temperature, humidity, smoke, current, reportedRelay, alarmLevel, fanStatus);

  String payload = "{";
  payload += "\"device_id\":\"" DEVICE_ID "\",";
  payload += "\"temperature\":" + String(temperature, 1) + ",";
  payload += "\"humidity\":" + String(humidity, 1) + ",";
  payload += "\"smoke\":" + String(smoke) + ",";
  payload += "\"current\":" + String(current, 2) + ",";
  payload += "\"voltage\":" + String(voltage, 1) + ",";
  payload += "\"power\":" + String(power, 2) + ",";
  payload += "\"relay\":" + String(reportedRelay ? "true" : "false") + ",";
  payload += "\"alarm\":" + String(alarm ? "true" : "false") + ",";
  payload += "\"alarm_level\":\"" + alarmLevel + "\",";
  payload += "\"fan_status\":\"" + fanStatus + "\"";
  payload += "}";

  Serial.println(payload);
  postJson(payload);
}

int readSmokeAdc() {
  long sum = 0;
  for (int i = 0; i < MQ_SAMPLE_COUNT; i++) {
    sum += analogRead(MQ_PIN);
    delay(2);
  }
  return sum / MQ_SAMPLE_COUNT;
}

float filterSensorValue(float value, float& filtered, bool& ready, float alpha) {
  if (isnan(value)) {
    return ready ? filtered : 0.0;
  }

  if (!ready) {
    filtered = value;
    ready = true;
    return filtered;
  }

  filtered = alpha * value + (1.0 - alpha) * filtered;
  return filtered;
}

float readCurrent() {
  float moduleVoltage = readAcs712Voltage();
  float current = (moduleVoltage - currentZeroVoltage) / ACS712_SENSITIVITY;
  if (current < 0) current = -current;
  if (current < ACS712_DEADBAND_CURRENT) current = 0;
  return current;
}

float readAcs712Voltage() {
  long sum = 0;
  const int samples = 80;
  for (int i = 0; i < samples; i++) {
    sum += analogReadMilliVolts(ACS712_PIN);
    delay(2);
  }

  float dividedVoltage = (sum / (float)samples) / 1000.0;
  return dividedVoltage * DIVIDER_RATIO;
}

void calibrateCurrentZero() {
  currentZeroVoltage = readAcs712Voltage();
  if (currentZeroVoltage < 0.5 || currentZeroVoltage > 4.5) {
    currentZeroVoltage = ACS712_ZERO_FALLBACK;
  }
  Serial.print("ACS712 zero voltage: ");
  Serial.println(currentZeroVoltage, 3);
}

String evaluateFanStatus(float current) {
  if (relayOn && current >= currentLowLimit) return "running";
  if (relayOn && current < currentLowLimit) return "abnormal_stop";
  if (!relayOn && current >= currentLowLimit) return "unexpected_current";
  return "stopped";
}

bool shouldCutPower(int smoke, float current, const String& fanStatus) {
  if (smoke > smokeDangerLimit) return true;
  if (!POWER_MONITOR_ENABLED) return false;
  if (current > currentHighLimit) return true;
  if (fanStatus == "unexpected_current") return true;
  return false;
}

void writeRelay(bool on) {
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, on ? LOW : HIGH);
  } else {
    digitalWrite(RELAY_PIN, on ? HIGH : LOW);
  }
}

String evaluateAlarmLevel(float temperature, float humidity, int smoke, float current, String fanStatus) {
  if (smoke > smokeDangerLimit) {
    return "danger";
  }
  if (POWER_MONITOR_ENABLED && (current > currentHighLimit || fanStatus == "unexpected_current")) {
    return "danger";
  }
  if (temperature > temperatureLimit || humidity > humidityLimit) {
    return "warning";
  }
  if (POWER_MONITOR_ENABLED && fanStatus == "abnormal_stop") {
    return "warning";
  }
  if (smoke > smokeNoticeLimit) {
    return "notice";
  }
  return "normal";
}

float extractSettingValue(String body, const char* key, float fallback) {
  String quotedKey = "\"" + String(key) + "\"";
  int keyIndex = body.indexOf(quotedKey);
  if (keyIndex < 0) return fallback;

  int colonIndex = body.indexOf(':', keyIndex);
  if (colonIndex < 0) return fallback;

  int start = colonIndex + 1;
  while (start < body.length() && (body[start] == ' ' || body[start] == '"')) {
    start++;
  }

  int end = start;
  while (end < body.length()) {
    char c = body[end];
    bool isNumberChar = (c >= '0' && c <= '9') || c == '.' || c == '-' || c == 'e' || c == 'E';
    if (!isNumberChar) break;
    end++;
  }

  if (end <= start) return fallback;
  return body.substring(start, end).toFloat();
}

void initOled() {
  if (!OLED_ENABLED) return;

  Wire.begin(OLED_SDA_PIN, OLED_SCL_PIN);
  oledReady = oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS);
  if (!oledReady) {
    Serial.println("OLED init failed");
    return;
  }

  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);
  oled.display();
}

void showOledBoot(String line) {
  if (!oledReady) return;

  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.println("Lab Safety Node");
  oled.println("----------------");
  oled.println(line);
  oled.display();
}

void updateOled(float temperature, float humidity, int smoke, float current, bool reportedRelay, String alarmLevel, String fanStatus) {
  if (!oledReady) return;

  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.print("T:");
  oled.print(temperature, 1);
  oled.print("C H:");
  oled.print(humidity, 0);
  oled.println("%");

  oled.print("MQ:");
  oled.print(smoke);
  oled.print(" I:");
  oled.print(current, 2);
  oled.println("A");

  oled.print("Relay:");
  oled.print(reportedRelay ? "ON " : "OFF");
  oled.print(" ");
  oled.println(fanStatus);

  oled.print("Alarm:");
  oled.println(alarmLevel);

  oled.print("IP:");
  oled.println(WiFi.localIP());
  oled.display();
}

void fetchSettings() {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(SETTINGS_URL);
  int code = http.GET();
  if (code > 0) {
    String body = http.getString();
    temperatureLimit = extractSettingValue(body, "temperature_limit", temperatureLimit);
    humidityLimit = extractSettingValue(body, "humidity_limit", humidityLimit);
    smokeNoticeLimit = extractSettingValue(body, "smoke_warning", smokeNoticeLimit);
    smokeDangerLimit = extractSettingValue(body, "smoke_danger", smokeDangerLimit);
    currentLowLimit = extractSettingValue(body, "current_low", currentLowLimit);
    currentHighLimit = extractSettingValue(body, "current_high", currentHighLimit);
    Serial.println("settings synced");
  }
  http.end();
}

void driveBuzzer(String alarmLevel) {
  if (alarmLevel == "danger") {
    digitalWrite(BUZZER_PIN, HIGH);
    return;
  }
  if (alarmLevel == "warning") {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(120);
    digitalWrite(BUZZER_PIN, LOW);
    delay(120);
    digitalWrite(BUZZER_PIN, HIGH);
    delay(120);
    digitalWrite(BUZZER_PIN, LOW);
    return;
  }
  if (alarmLevel == "notice") {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(80);
    digitalWrite(BUZZER_PIN, LOW);
    return;
  }
  digitalWrite(BUZZER_PIN, LOW);
}

void postJson(String payload) {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(UPLOAD_URL);
  http.addHeader("Content-Type", "application/json");
  int code = http.POST(payload);
  Serial.print("upload code: ");
  Serial.println(code);
  http.end();
}

void fetchCommand() {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(COMMAND_URL);
  int code = http.GET();
  if (code > 0) {
    String body = http.getString();
    if (body.indexOf("\"OFF\"") >= 0) {
      relayOn = false;
      Serial.println("command: OFF");
    } else if (body.indexOf("\"ON\"") >= 0) {
      relayOn = true;
      Serial.println("command: ON");
    }
  }
  http.end();
}
