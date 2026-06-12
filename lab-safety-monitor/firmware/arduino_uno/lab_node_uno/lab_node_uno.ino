#include <DHT.h>
#include <SoftwareSerial.h>

#define DHT_PIN 2
#define DHT_TYPE DHT11

#define MQ_PIN A0
#define ACS712_PIN A1
#define RELAY_PIN 7
#define BUZZER_PIN 8

#define ESP_RX_PIN 10
#define ESP_TX_PIN 11

#define DEVICE_VOLTAGE 12.0  // Plan A: estimated power = rated 12V x ACS712 current.
#define USE_VOLTAGE_SENSOR 0
#define VOLTAGE_PIN A2

#define TEMP_LIMIT 35.0
#define HUMIDITY_LIMIT 80.0
#define SMOKE_LIMIT 650
#define CURRENT_LIMIT 1.2

DHT dht(DHT_PIN, DHT_TYPE);
SoftwareSerial espSerial(ESP_RX_PIN, ESP_TX_PIN);

bool relayOn = true;

void setup() {
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, HIGH);
  digitalWrite(BUZZER_PIN, LOW);

  Serial.begin(9600);
  espSerial.begin(9600);
  dht.begin();
}

void loop() {
  handleCommand();

  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();
  if (isnan(temperature)) temperature = 0;
  if (isnan(humidity)) humidity = 0;

  int smoke = analogRead(MQ_PIN);
  float current = readCurrent();
  float voltage = readVoltage();
  float power = voltage * current;

  String fanStatus = evaluateFanStatus(current);
  String alarmLevel = evaluateAlarmLevel(temperature, humidity, smoke, current, fanStatus);
  bool alarm = alarmLevel != "normal";

  driveBuzzer(alarmLevel);
  digitalWrite(RELAY_PIN, relayOn ? HIGH : LOW);

  String json = "{";
  json += "\"device_id\":\"lab-node-01\",";
  json += "\"temperature\":" + String(temperature, 1) + ",";
  json += "\"humidity\":" + String(humidity, 1) + ",";
  json += "\"smoke\":" + String(smoke) + ",";
  json += "\"current\":" + String(current, 2) + ",";
  json += "\"voltage\":" + String(voltage, 1) + ",";
  json += "\"power\":" + String(power, 2) + ",";
  json += "\"relay\":" + String(relayOn ? "true" : "false") + ",";
  json += "\"alarm\":" + String(alarm ? "true" : "false") + ",";
  json += "\"alarm_level\":\"" + alarmLevel + "\",";
  json += "\"fan_status\":\"" + fanStatus + "\"";
  json += "}";

  Serial.println(json);
  espSerial.println(json);
  delay(2000);
}

float readCurrent() {
  long sum = 0;
  const int samples = 80;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(ACS712_PIN);
    delay(2);
  }
  float adc = sum / (float)samples;
  float voltage = adc * 5.0 / 1023.0;
  float current = (voltage - 2.5) / 0.185;
  if (current < 0) current = -current;
  if (current < 0.03) current = 0;
  return current;
}

float readVoltage() {
#if USE_VOLTAGE_SENSOR
  int raw = analogRead(VOLTAGE_PIN);
  float sensorVoltage = raw * 5.0 / 1023.0;
  return sensorVoltage * 5.0;
#else
  return relayOn ? DEVICE_VOLTAGE : 0.0;
#endif
}

String evaluateFanStatus(float current) {
  if (relayOn && current >= 0.05) return "running";
  if (relayOn && current < 0.05) return "abnormal_stop";
  if (!relayOn && current >= 0.05) return "unexpected_current";
  return "stopped";
}

String evaluateAlarmLevel(float temperature, float humidity, int smoke, float current, String fanStatus) {
  if (smoke > SMOKE_LIMIT || current > CURRENT_LIMIT || fanStatus == "unexpected_current") {
    return "danger";
  }
  if (temperature > TEMP_LIMIT || humidity > HUMIDITY_LIMIT || fanStatus == "abnormal_stop") {
    return "warning";
  }
  if (smoke > 520) {
    return "notice";
  }
  return "normal";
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

void handleCommand() {
  if (!espSerial.available()) return;
  String cmd = espSerial.readStringUntil('\n');
  cmd.trim();
  if (cmd == "ON") {
    relayOn = true;
  } else if (cmd == "OFF") {
    relayOn = false;
  }
}
