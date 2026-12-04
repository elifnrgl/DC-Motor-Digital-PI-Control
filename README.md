# DC Motor Digital PI Control

Embedded closed-loop speed control of an encoder-equipped DC gearmotor using Arduino Nano, L298N, MATLAB and a Python serial interface.

## Features

- 20 ms (50 Hz) digital PI control loop with trapezoidal integration and anti-windup.
- Interrupt-based encoder speed estimation with A/B direction detection.
- Signed speed commands, forward/reverse drive and a zero-PWM pause before reversing.
- Live signed speed and PWM visualization over USB serial.
- Experimental plant identification and ZOH/Tustin discretization in MATLAB.

## Hardware

JGB37-520 12 V nominal 110 RPM gearmotor, Arduino Nano, L298N H-bridge and separate 12 V motor supply.

| Signal | Arduino pin |
|---|---|
| ENA (PWM) | D9 |
| IN1 | D7 |
| IN2 | D6 |
| Encoder A | D2 |
| Encoder B | D3 |

Use a common logic ground, remove the ENA jumper for PWM control, and supply the encoder at its specified logic voltage. Never connect 12 V to Arduino logic or encoder power. Check wiring with power off. Secure the motor and keep hands clear of the rotating shaft.

## Model and controller

The encoder was calibrated with three 10-turn measurements (10088, 10148, 9995 pulses), giving 1007.7 counts per output revolution for the A-rising-edge counting method.

The experimental first-order PWM-to-RPM model identified near PWM 150 is

$$G(s)=\frac{0.4706}{0.5s+1}.$$

With 20 ms sampling and a zero-order hold,

$$G(z)\approx\frac{0.01845}{z-0.9608}.$$

The PI gains are $K_p=1.9317$ and $K_i=4.6041$, discretized using the Tustin method:

$$C(z)=\frac{1.977741z-1.885659}{z-1}.$$

The ideal linear simulation at 50 RPM gave approximately 0.98 s rise time, 1.52 s settling time and 0.37% overshoot. These are simulation metrics, not reverse-direction experimental results. Forward tests were conducted at 30, 50 and 70 RPM. The corrected open-loop maximum measured in the original setup was about 86 RPM; the command range ±110 RPM does not guarantee these speeds are physically achievable. Reverse-direction performance requires separate characterization.

## Run

1. Upload `arduino/Motor_PI_Control/Motor_PI_Control.ino` to Arduino Nano. The sketch reproduces the bidirectional controller shared during development. Verify encoder polarity at low speed: if measured speed has the opposite sign, stop the motor and change `encoderSign` to `-1`.
2. Close Arduino Serial Monitor and any other serial application.
3. In a terminal in this repository, install dependencies and launch:

```bash
python -m pip install -r python/requirements.txt
python python/motor_gui.py
```

4. Select the detected COM port, click **Connect**, wait for telemetry, then enter `30`, `-30` or `0`. The stop button sends zero. The plot shows signed RPM and PWM magnitude.

The GUI uses 115200 baud, newline-terminated signed numeric commands and parses `Reference:...\tMeasured:...\tPWM:...` telemetry. It is newly prepared and has not yet been validated on the physical motor. A loss of communication may leave the last motor command active in the current firmware; disconnecting USB is not an emergency stop. Use a physical motor power cutoff if communication is lost. Use low speeds for initial testing.

## Reproduce the experiments

The original serial logs are in `data/raw/`. The CSV files in `data/processed/` contain the last completed valid run per experiment, selected by device timestamp resets and reference profile. The fixed-reference records cover 0.02–14 s; the variable-reference record covers 0.02–45 s. Speed is unmodified in the CSVs; the moving mean is applied only offline.

| Reference (RPM) | Mean speed (RPM) | Absolute steady-state error (RPM) | Raw RMSE (RPM) | Filtered overshoot (%) |
|---:|---:|---:|---:|---:|
| 30 | 30.038 | 0.038 | 1.466 | 1.22 |
| 50 | 50.074 | 0.074 | 1.950 | 10.74 |
| 70 | 70.199 | 0.199 | 2.205 | 1.23 |

Steady-state metrics use raw samples from 10 s to just before 12 s. Overshoot uses a centered five-sample moving average during the active reference interval. These results describe the original forward-only experiments, not the subsequent bidirectional extension.

![50 RPM experimental comparison](results/test50.png)

![Variable reference experimental comparison](results/test_variable.png)

Additional plots: [30 RPM](results/test30.png), [70 RPM](results/test70.png).

MATLAB scripts (Control System Toolbox required for transfer-function analysis):

| Script | Purpose |
|---|---|
| `Motor_Physical_Model.m` | Estimate equivalent motor parameters from datasheet and measured time constant |
| `Open_Loop_Analysis.m` | Plot calibrated PWM-speed characteristic |
| `PI_Design.m` | ZOH plant, Tustin PI, closed-loop poles and ideal simulations |
| `Experimental_Analysis.m` | Plot all recorded experiments, compare with simulation and compute metrics |

The MATLAB scripts were reconstructed from the project report; the numerical steady-state metrics were independently cross-checked against the raw logs. The ideal simulation excludes PWM saturation, friction nonlinearities and reversal interlocks.

## Author

Academic group project: Elif Nur Gül, Yusuf Balta, Eyühan Doğru and Enes Taş (Electrical and Electronics Engineering). This repository contains the project analysis and subsequent bidirectional control and GUI extension.
