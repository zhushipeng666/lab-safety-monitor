#include <ESP8266HTTPClient.h>
#include <ESP8266WiFi.h>
#include <WiFiClient.h>

const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* UPLOAD_URL = "http://10.134.59.204:5000/api/upload";
const char* COMMAND_URL = "http://10.134.59.204:5000/api/command?device_id=lab-node-01";

unsigned long lastCommandCheck = 0;

void setup() {
  Serial.begin(9600);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
  }
}

void loop() {
  if (Serial.available()) {
    String payload = Serial.readStringUntil('\n');
    payload.trim();
    if (payload.length() > 5) {
      postJson(payload);
    }
  }

  if (millis() - lastCommandCheck > 2000) {
    lastCommandCheck = millis();
    String command = fetchCommand();
    if (command == "ON" || command == "OFF") {
      Serial.println(command);
    }
  }
}

void postJson(const String& payload) {
  if (WiFi.status() != WL_CONNECTED) return;

  WiFiClient client;
  HTTPClient http;
  http.begin(client, UPLOAD_URL);
  http.addHeader("Content-Type", "application/json");
  http.POST(payload);
  http.end();
}

String fetchCommand() {
  if (WiFi.status() != WL_CONNECTED) return "NONE";

  WiFiClient client;
  HTTPClient http;
  http.begin(client, COMMAND_URL);
  int code = http.GET();
  String body = code > 0 ? http.getString() : "";
  http.end();

  if (body.indexOf("ON") >= 0) return "ON";
  if (body.indexOf("OFF") >= 0) return "OFF";
  return "NONE";
}
