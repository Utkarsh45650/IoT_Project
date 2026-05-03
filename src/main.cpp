#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_MLX90614.h>
#include "MAX30105.h"
#include "spo2_algorithm.h"

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_ADDR 0x3C

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);
MAX30105 particleSensor;
Adafruit_MLX90614 mlx = Adafruit_MLX90614();

static const int32_t kBufferLength = 100;
static const uint32_t kFingerDetectThreshold = 50000;
uint32_t irBuffer[kBufferLength];
uint32_t redBuffer[kBufferLength];

int32_t spo2 = 0;
int8_t validSPO2 = 0;
int32_t heartRate = 0;
int8_t validHeartRate = 0;

int32_t filteredHeartRate = 0;
int32_t filteredSPO2 = 0;
bool hasStableVitals = false;
float filteredTempC = NAN;

static const uint8_t kMinStableFrames = 2;
uint8_t stableFrameCount = 0;
float hrEma = -1.0f;
float spo2Ema = -1.0f;
float tempEma = NAN;

bool fingerWasPresent = false;
unsigned long lastNoFingerMsgMs = 0;
bool measurementEnabled = false;
unsigned long lastOffMsgMs = 0;
bool justTurnedOn = false;
unsigned long onMessageStartMs = 0;

void resetVitalsState();
void showPlaceFingerMessage();
void calculateVitals();
void updateFilteredVitals();
void printAndDisplayVitals();
void captureFreshBuffer();
uint32_t computeAverageIR();
bool isFingerDetected(uint32_t irValue);
float readObjectTemperatureC();
float updateFilteredTemperature(float currentTempC);

void showMeasurementOffMessage() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("MAX30102 Readings");
  display.println();
  display.println("Measurement OFF");
  display.println("Press ON in web app");
  display.display();

  const unsigned long nowMs = millis();
  if (nowMs - lastOffMsgMs > 1200) {
    Serial.println("MEASUREMENT: OFF");
    lastOffMsgMs = nowMs;
  }
}

void showMeasurementOnMessage() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("MAX30102 Readings");
  display.println();
  display.println("Measurement ON");
  display.println("Preparing sensor...");
  display.display();
}

void showRetakeMessage() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("MAX30102 Readings");
  display.println();
  display.println("Taking new reading");
  display.println("Discarding old data");
  display.display();
}

void handleSerialCommand() {
  if (!Serial.available()) {
    return;
  }

  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  cmd.toUpperCase();

  if (cmd.length() == 0) {
    return;
  }

  if (cmd == "PING") {
    Serial.println("PONG");
    return;
  }

  if (cmd == "ON" || cmd == "START" || cmd == "SENSOR_ON") {
    measurementEnabled = true;
    resetVitalsState();
    fingerWasPresent = false;
    justTurnedOn = true;
    onMessageStartMs = millis();
    showMeasurementOnMessage();
    Serial.println("MEASUREMENT: ON");
    return;
  }

  if (cmd == "OFF" || cmd == "STOP" || cmd == "SENSOR_OFF") {
    measurementEnabled = false;
    resetVitalsState();
    fingerWasPresent = false;
    justTurnedOn = false;
    Serial.println("MEASUREMENT: OFF");
    return;
  }

  if (cmd == "RETAKE" || cmd == "TAKE_ANOTHER" || cmd == "NEW_READING") {
    measurementEnabled = true;
    resetVitalsState();
    fingerWasPresent = false;
    justTurnedOn = false;
    showRetakeMessage();
    Serial.println("MEASUREMENT: RETAKE");
    return;
  }

  if (cmd == "STATUS") {
    if (!fingerWasPresent) {
      Serial.println("STATUS: WAITING_FOR_FINGER");
      return;
    }

    if (hasStableVitals) {
      Serial.print("STATUS: STABLE, HR=");
      Serial.print(filteredHeartRate);
      Serial.print(", SPO2=");
      Serial.println(filteredSPO2);
    } else {
      Serial.println("STATUS: CALCULATING");
    }
    return;
  }

  if (cmd == "HELP") {
    Serial.println("COMMANDS: HELP, PING, STATUS, ON, OFF, RETAKE");
    return;
  }

  Serial.print("UNKNOWN_CMD: ");
  Serial.println(cmd);
}

void showBootMessage(const char *line1, const char *line2 = nullptr) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("ESP32 Health Monitor");
  display.println();
  display.println(line1);
  if (line2 != nullptr) {
    display.println(line2);
  }
  display.display();
}

void printAndDisplayVitals() {
  const float objectTempC = readObjectTemperatureC();
  filteredTempC = updateFilteredTemperature(objectTempC);

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("MAX30102 Readings");
  display.println();

  Serial.print("Heart Rate: ");
  if (hasStableVitals) {
    Serial.print(filteredHeartRate);
    Serial.print(" bpm");
    display.print("HR: ");
    display.print(filteredHeartRate);
    display.println(" bpm");
  } else {
    Serial.print("Calculating");
    display.println("HR: Calculating");
  }

  Serial.print(" | SpO2: ");
  if (hasStableVitals) {
    Serial.print(filteredSPO2);
    Serial.print(" %");
    display.print("SpO2: ");
    display.print(filteredSPO2);
    display.println(" %");
  } else {
    Serial.print("Calculating");
    display.println("SpO2: Calculating");
  }

  Serial.print(" | Temp: ");
  if (!isnan(filteredTempC)) {
    Serial.print(filteredTempC, 1);
    Serial.println(" C");
    display.print("Temp: ");
    display.print(filteredTempC, 1);
    display.println(" C");
  } else {
    Serial.println("Calculating");
    display.println("Temp: Calculating");
  }

  display.println();
  display.println("Keep finger steady");
  display.display();
}

void showPlaceFingerMessage() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("MAX30102 Readings");
  display.println();
  display.println("Place finger on");
  display.println("sensor to start");
  display.display();

  const unsigned long nowMs = millis();
  if (nowMs - lastNoFingerMsgMs > 1000) {
    Serial.println("Place finger on sensor...");
    lastNoFingerMsgMs = nowMs;
  }
}

void readSampleAt(int32_t index) {
  while (!particleSensor.available()) {
    particleSensor.check();
    delay(1);
  }

  redBuffer[index] = particleSensor.getRed();
  irBuffer[index] = particleSensor.getIR();
  particleSensor.nextSample();
}

void calculateVitals() {
  maxim_heart_rate_and_oxygen_saturation(
      irBuffer,
      kBufferLength,
      redBuffer,
      &spo2,
      &validSPO2,
      &heartRate,
      &validHeartRate);
}

uint32_t computeAverageIR() {
  uint64_t sumIR = 0;
  for (int32_t i = 0; i < kBufferLength; i++) {
    sumIR += irBuffer[i];
  }
  return static_cast<uint32_t>(sumIR / kBufferLength);
}

void resetVitalsState() {
  hasStableVitals = false;
  stableFrameCount = 0;
  hrEma = -1.0f;
  spo2Ema = -1.0f;
  tempEma = NAN;
  filteredTempC = NAN;
}

float readObjectTemperatureC() {
  const float tempC = mlx.readObjectTempC();
  // Basic plausibility clamp for skin/body measurements.
  if (isnan(tempC) || tempC < 20.0f || tempC > 45.0f) {
    return NAN;
  }
  return tempC;
}

float updateFilteredTemperature(float currentTempC) {
  if (isnan(currentTempC)) {
    return tempEma;
  }

  if (isnan(tempEma)) {
    tempEma = currentTempC;
    return tempEma;
  }

  const float alpha = 0.25f;
  tempEma = (1.0f - alpha) * tempEma + alpha * currentTempC;
  return tempEma;
}

bool areReadingsPlausible(int32_t hr, int32_t s) {
  const bool hrInRange = (hr >= 45 && hr <= 180);
  const bool spo2InRange = (s >= 80 && s <= 100);
  return hrInRange && spo2InRange;
}

void updateFilteredVitals() {
  const bool algoValid = (validHeartRate == 1 && validSPO2 == 1);
  if (!algoValid || !areReadingsPlausible(heartRate, spo2)) {
    if (stableFrameCount > 0) {
      stableFrameCount--;
    }
    if (stableFrameCount == 0) {
      hasStableVitals = false;
    }
    return;
  }

  int32_t candidateHR = heartRate;
  int32_t candidateSPO2 = spo2;

  // Reject one-frame spikes by limiting jump size against filtered trend.
  if (hrEma > 0.0f) {
    const int32_t emaHR = static_cast<int32_t>(hrEma + 0.5f);
    if (abs(candidateHR - emaHR) > 18) {
      candidateHR = emaHR;
    }
  }

  if (spo2Ema > 0.0f) {
    const int32_t emaSPO2 = static_cast<int32_t>(spo2Ema + 0.5f);
    if (abs(candidateSPO2 - emaSPO2) > 4) {
      candidateSPO2 = emaSPO2;
    }
  }

  if (hrEma < 0.0f) {
    hrEma = static_cast<float>(candidateHR);
    spo2Ema = static_cast<float>(candidateSPO2);
  } else {
    const float alpha = 0.25f;
    hrEma = (1.0f - alpha) * hrEma + alpha * static_cast<float>(candidateHR);
    spo2Ema = (1.0f - alpha) * spo2Ema + alpha * static_cast<float>(candidateSPO2);
  }

  if (stableFrameCount < kMinStableFrames) {
    stableFrameCount++;
  }

  if (stableFrameCount >= kMinStableFrames) {
    hasStableVitals = true;
    filteredHeartRate = static_cast<int32_t>(hrEma + 0.5f);
    filteredSPO2 = static_cast<int32_t>(spo2Ema + 0.5f);
  }
}

uint32_t readIRSampleOnly() {
  while (!particleSensor.available()) {
    particleSensor.check();
    delay(1);
  }

  const uint32_t irValue = particleSensor.getIR();
  particleSensor.nextSample();
  return irValue;
}

bool isFingerDetected(uint32_t irValue) {
  return irValue > kFingerDetectThreshold;
}

void captureFreshBuffer() {
  for (int32_t i = 0; i < kBufferLength; i++) {
    readSampleAt(i);
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(500);

  Wire.begin();

  if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
    Serial.println("OLED not found. Check wiring/address.");
    while (true) {
      delay(1000);
    }
  }

  showBootMessage("Initializing sensor...");

  if (!particleSensor.begin(Wire, I2C_SPEED_FAST)) {
    Serial.println("MAX30102 not found. Check wiring.");
    showBootMessage("MAX30102 not found", "Check wiring");
    while (true) {
      delay(1000);
    }
  }

  if (!mlx.begin()) {
    Serial.println("GY-906 (MLX90614) not found. Check wiring.");
    showBootMessage("GY-906 not found", "Check wiring");
    while (true) {
      delay(1000);
    }
  }

  const uint8_t ledBrightness = 60;
  const uint8_t sampleAverage = 8;
  const uint8_t ledMode = 2;
  const uint16_t sampleRate = 200;
  const uint16_t pulseWidth = 411;
  const uint16_t adcRange = 4096;

  particleSensor.setup(
      ledBrightness,
      sampleAverage,
      ledMode,
      sampleRate,
      pulseWidth,
      adcRange);

  showMeasurementOffMessage();
}

void loop() {
  handleSerialCommand();

  if (!measurementEnabled) {
    showMeasurementOffMessage();
    delay(40);
    return;
  }

  if (justTurnedOn) {
    showMeasurementOnMessage();
    if (millis() - onMessageStartMs < 20) {
      delay(20);
      return;
    }
    justTurnedOn = false;
  }

  if (!fingerWasPresent) {
    // Fast check first so UI can move to "Place finger" immediately.
    if (!isFingerDetected(readIRSampleOnly())) {
      showPlaceFingerMessage();
      return;
    }

    captureFreshBuffer();
    if (!isFingerDetected(computeAverageIR())) {
      showPlaceFingerMessage();
      return;
    }

    fingerWasPresent = true;
    calculateVitals();
    updateFilteredVitals();
    printAndDisplayVitals();
    return;
  }

  for (int32_t i = 25; i < kBufferLength; i++) {
    redBuffer[i - 25] = redBuffer[i];
    irBuffer[i - 25] = irBuffer[i];
  }

  for (int32_t i = 75; i < kBufferLength; i++) {
    readSampleAt(i);
  }

  const bool fingerPresentNow = isFingerDetected(computeAverageIR());

  if (!fingerPresentNow) {
    if (fingerWasPresent) {
      resetVitalsState();
    }
    fingerWasPresent = false;
    showPlaceFingerMessage();
    return;
  }

  fingerWasPresent = true;

  calculateVitals();
  updateFilteredVitals();
  printAndDisplayVitals();
}