const int ENA = 9, IN1 = 7, IN2 = 6;
const int encoderA = 2, encoderB = 3;
const float CPR = 1007.7, Kp = 1.9317, Ki = 4.6041;
const int encoderSign = 1;
const unsigned long Ts = 20;
volatile long pulseCount = 0;
volatile unsigned long edgeCount = 0;
float targetRPM = 0, rpm = 0, integral = 0, previousError = 0;
int motorDirection = 0;
unsigned long lastTime, lastPrint, lastPulseTime;
String input = "";

void encoderISR() {
  pulseCount += digitalRead(encoderB) == HIGH ? encoderSign : -encoderSign;
  edgeCount++;
}

void setDirection(int direction) {
  analogWrite(ENA, 0);
  digitalWrite(IN1, direction > 0 ? HIGH : LOW);
  digitalWrite(IN2, direction < 0 ? HIGH : LOW);
  motorDirection = direction;
}

void resetPI() {
  integral = 0;
  previousError = 0;
}

void setup() {
  Serial.begin(115200);
  pinMode(ENA, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(encoderA, INPUT_PULLUP);
  pinMode(encoderB, INPUT_PULLUP);
  setDirection(0);
  attachInterrupt(digitalPinToInterrupt(encoderA), encoderISR, RISING);
  lastTime = lastPrint = lastPulseTime = millis();
  Serial.println("Cift yonlu PI kontrol sistemi hazir.");
  Serial.println("-110 ile +110 arasinda RPM giriniz.");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (input.length() > 0) {
        targetRPM = constrain(input.toFloat(), -110.0, 110.0);
        resetPI();
        Serial.print("Yeni referans: ");
        Serial.println(targetRPM);
        input = "";
      }
    } else if ((c >= '0' && c <= '9') || c == '.' || c == '-') {
      input += c;
    }
  }
  unsigned long now = millis();
  if (now - lastTime < Ts) return;
  unsigned long elapsed = now - lastTime;
  lastTime = now;
  noInterrupts();
  long pulses = pulseCount;
  unsigned long edges = edgeCount;
  pulseCount = 0;
  edgeCount = 0;
  interrupts();
  rpm = pulses * 60000.0 / (CPR * elapsed);
  if (edges > 0) lastPulseTime = now;
  int desiredDirection = (targetRPM > 0) - (targetRPM < 0);
  int pwm = 0;
  if (desiredDirection == 0) {
    setDirection(0);
    resetPI();
  } else if (desiredDirection != motorDirection) {
    analogWrite(ENA, 0);
    resetPI();
    if (now - lastPulseTime >= 300) {
      setDirection(desiredDirection);
      lastPulseTime = now;
    }
  } else {
    float error = abs(targetRPM) - motorDirection * rpm;
    float dt = elapsed / 1000.0;
    float newIntegral = integral + Ki * dt / 2.0 * (error + previousError);
    float u = Kp * error + newIntegral;
    if ((u >= 0 && u <= 255) || (u > 255 && error < 0) || (u < 0 && error > 0)) {
      integral = newIntegral;
    }
    pwm = constrain(Kp * error + integral, 0.0, 255.0);
    previousError = error;
    if (now - lastPulseTime > 1000) {
      targetRPM = 0;
      pwm = 0;
      setDirection(0);
      resetPI();
      Serial.println("HATA: Motor veya enkoder kontrol edilmeli.");
    }
  }
  analogWrite(ENA, pwm);
  if (now - lastPrint >= 200) {
    lastPrint = now;
    Serial.print("Reference:"); Serial.print(targetRPM, 2);
    Serial.print("\tMeasured:"); Serial.print(rpm, 2);
    Serial.print("\tPWM:"); Serial.println(pwm);
  }
}
