# Fact ledger

The only source of claims for every resume, cover letter and form answer in this repo. If a claim isn't here,
it doesn't go on a resume: ask the candidate, then record the answer here with the date. The fact-checker agent
compares every resume against this file, and only this file.

Each fact has:
- **Claim:** what happened, in plain words.
- **Evidence:** where it can be checked (a commit, a report, a manager, a test log). "Candidate says" is fine; say so.
- **OK to write:** wording already agreed. Copy it.
- **Never write:** the tempting inflation, and why it's wrong.
- **Interview prep:** what an interviewer will probe, and the answer.

This is the ledger behind the example resume in main.tex (Arnab Majumder's, with private details blocked out).
Names of the employer, its products and partners, and teammates are left out here too: "the company", "a
teammate". It's honest about its own gaps: a few claims on the example resume are still open (see the end), and
the fact-checker should flag them. Replace this file with your own.

---

## Education
- BASc in Engineering Science, Major in Robotics Engineering, University of Toronto, expected Apr 2028.
- GPA: never on the resume, by choice.
- Coursework names (calendar-verified): Control Systems, Introduction to Robotics, Mathematics for Robotics,
  Dynamics, Embedded Systems, Electronics for Robotics.

## The company: Controls & Embedded Systems Engineer (Full-Time), Mar 2025 – Nov 2026, Toronto, ON
Title and dates are fixed: identical on every resume. One role, never split into intern + full-time.

### Brake controller control loop
- **Claim:** wrote the 100 Hz control loop of a safety-critical trailer brake controller. First written in MISRA C
  on ESP-IDF (ESP32-C6), later migrated to Rust. The product is in a closed customer beta in 4 countries.
- **Evidence:** company repository (the C version predates the Rust history); beta per the company.
- **OK to write:** "Wrote the 100 Hz control loop of a safety-critical trailer brake controller in MISRA C, later
  migrated to Rust, now in a customer beta in 4 countries."
- **Never write:** "Architected" (the pacing, executor and reboot-on-failure design are teammates'); "production" or
  "shipped" (it's a closed beta); the beta's unit count (left off by choice); "for the brake actuator" (no
  actuator-level loop is his).
- **Interview prep:** MISRA was checked with Parasoft C/C++test. Don't name specific rules or a deviation process
  unless the candidate recalls them.

### Deterministic FreeRTOS task
- **Claim:** moved the loop from async tasks to a deterministic FreeRTOS task with safety-gated outputs; BLE
  commands reach it without blocking. About 3 ms typical, about 9 ms worst case, paced to a 10 ms period.
- **OK to write:** "Moved the loop from async tasks to a deterministic FreeRTOS task with safety-gated outputs and
  non-blocking BLE commands: about 3 ms typical and 9 ms worst case per 10 ms cycle."
- **Never write:** "high-priority task" (it runs at a mid-range priority); that he built the async executor or the
  ADC pacing (teammates' code).
- **Interview prep:** the task blocks on the next ADC frame (10 ms). An overrun returns a "lagged" error that the
  profiler counts and logs. 9 ms is the largest observed, not a formal WCET analysis.

### Sway controller and damping result
- **Claim:** designed the trailer sway controller, which is patent-pending (candidate, Dec 2026). In ISO 9815-style steer-impulse tests at 70–140 km/h it averaged
  damping ratio ζ = 0.80 over 20 runs; the top competitor's product got 0.55 in the same tests (0.80 / 0.55 = 1.45,
  so "45% more damping").
- **OK to write:** "Designed a patent-pending trailer sway controller with 45% more damping than the top competitor's product
  (ζ 0.80 vs 0.55) in ISO 9815-style steering-impulse tests at 70–140 km/h."
- **Never write:** "patented" or "granted" (it's pending); "ISO 9815" without "-style" (the runs didn't follow the
  purchased standard exactly);
  "suspension" (same second-order math, different system).
- **Interview prep:** ζ comes from fitting a decaying sinusoid to each yaw-rate decay. At ζ = 0.80 the counter-swing
  is about 1.5% of the first peak, so the fit uses the whole decay rather than peak-to-peak log decrement.

### Sway detector
- **Claim:** the sway detector reached 100% recall at 98% precision over 100+ logged events. Oscillation, energy
  and frequency-band checks must agree, and an asymmetric hysteresis latch engages after about 80 ms of sustained
  sway. Thresholds tuned in full-scale testing.
- **OK to write:** "Built the sway detector at 100% recall and 98% precision over 100+ events: oscillation, energy
  and frequency checks must agree, and a hysteresis latch engages after 80 ms of sway."
- **Never write:** recall and precision attached to the *controller* (they measure the detector); "5 checks".
- **Interview prep:** ground truth came from an offline labeler the candidate wrote: it marks sway when a logged
  event has more than 2 distinct oscillation peaks or a positive fitted growth rate. The detector decides in real
  time from its own checks.

### Runaway root cause
- **Claim:** without compensation the loop always ran away to 100% braking. The candidate traced it to the trailer's
  own braking feeding back into the IMU signal the controller reads, and designed compensation that held it stable
  through a full real-world stop from about 150 km/h (27 s), and indefinitely in simulation.
- **OK to write:** "Root-caused a runaway to 100% braking as self-excitation (the trailer's braking feeding back
  into the IMU signal the controller reads) and designed compensation that held it stable from 150 km/h to a full
  stop."
- **Interview prep:** one real-world stop. Be ready for "isn't that just feedback?": explain the unintended path and
  why tuning alone didn't fix it. A controls reviewer may prefer "positive feedback" to "self-excitation".

### Vehicle interface
- **Claim:** wrote the processing that reads any tow vehicle's lamp circuits through the 7/12-pin trailer plug and
  tells braking from hazards and turn signals (thresholds with hysteresis, a blink-rate calibration, tests for
  PWM-regulated truck lighting). No vehicle bus is needed: power and lights only.
- **OK to write:** "Wrote the vehicle interface that reads any tow vehicle's lamp circuits through the 7/12-pin
  plug, telling braking from hazards and turn signals, including PWM-regulated truck lights."
- **Never write:** that he wrote the ADC driver underneath (teammates' code); that he specified the requirements
  (not recorded); "body controls".

### State estimation and GPS parser
- **Claim:** wrote an EKF in embedded Rust with TRIAD calibration for IMUs mounted at any angle, plus a position
  EKF fed by a UART NMEA GPS parser he wrote from scratch, used for fleet tracking.
- **OK to write:** "Wrote the state estimation in embedded Rust: an Extended Kalman Filter (EKF) with TRIAD
  calibration for IMUs mounted at any angle, and a position EKF on a from-scratch GPS parser for fleet tracking."

### Mass estimator
- **Claim:** stacked model: a PyTorch network takes XGBoost's prediction plus sensor features and makes the final
  estimate; 2.3% MAPE for the combined model. The estimate sets the brake gain automatically.
- **OK to write:** "Built a stacked XGBoost + PyTorch mass estimator (2.3% MAPE) that sets the brake gain
  automatically from signal-processed vehicle sensor data."

### BMI270 bring-up
- **Claim:** brought up the BMI270 IMU with an SPI driver he wrote in Rust.
- **OK to write:** "Brought up the BMI270 IMU with a custom SPI driver in embedded Rust."
- **Never write:** "C++" for this driver (it was Rust only).

### Simulation
- **Claim:** dual-track multibody car-trailer simulation in C++ and Rust (Python front end), driven by logged speed
  and brake commands. R² = 0.93 between predicted and measured braking longitudinal acceleration over 8,000 km of
  logged test-rig data. It linked the shipped sway controller software-in-the-loop.
- **Never write:** that the R² covers lateral or sway behaviour (it's the braking number only).
- **Note:** the SIL demo needs updating after a controller API change. Until it's fixed, say it "ran" the
  controller in the loop, not "runs".

### MPC prototype
- **Claim:** prototyped a nonlinear MPC for sway braking; it settled 2.3× faster than the shipped controller in a
  simulated double lane change. The resume says 2.2× (conservative).
- **Never write:** any MPC result without "in simulation".

### Unit tests and HIL
- **Claim:** wrote 171 of the control loop's 185 unit tests (requirements/equivalence-class, boundary-value,
  fault-injection) and reran most hardware-testable scenarios on the team's HIL rig.
- **OK to write:** "Wrote 170+ unit tests (requirements-based, boundary-value, fault-injection) for the control loop
  and reran most hardware-testable ones on the team's hardware-in-the-loop (HIL) rig."
- **Never write:** that he built the HIL rig (a teammate's); "ISO 26262"; CI on this code (there is none).

### Vehicle testing
- **Claim:** planned and ran full-scale vehicle testing in Australia, tuning and verifying the controller across
  8 configurations on 2 vehicles, and documented the results. Also flown to Texas for vehicle testing.

### Test telemetry
- **Claim:** co-built with a teammate: about 60% of the server and web UI, all of the ESP-NOW receiver and the
  offline analysis tools. 100 Hz; about 500 hours of use (the candidate's estimate).
- **Never write:** that he built it alone.
- **Interview prep:** 8,000 km over ~500 h is ~16 km/h on average: the hours include bench and low-speed testing.

### Battery-powered BLE product (in development, not yet public)
- **Claim:** did all of the electronics and firmware: scoping, electrical architecture, part selection, a
  chip-down ESP32-C3 KiCad schematic and PCB (DFM, design for cost), and board bring-up. Now in a customer beta.
  Firmware first in C, then Arduino C++, then Rust: BLE GATT service, low-power IMU modes, software shutdown,
  calibration in flash. Battery life 8–12 months at a stated daily use.
- **Never write:** "carrier board" or "module" (it's chip-down); the beta's size or the production plan (private).
- **Interview prep:** have the daily-use assumption behind 8–12 months ready; explain the Arduino step between C
  and Rust.

### BLE over-the-air updates
- **Claim:** wrote fault-tolerant BLE OTA in Rust: an 8 KB ring buffer between the BLE callback and the flash task,
  cumulative acks, a nack on a gap, keepalive re-acks, a CRC check of the image. Pushed releases with the AWS CLI.
- **Never write:** that he built the update backend, or EC2, S3 or Lambda; throughput figures (design numbers,
  not measurements).

## UofT Aerospace Team, Unmanned Aircraft Systems: Systems Integration Engineer (Sep 2023 – Mar 2025)
- **Turret:** 2-axis antenna-tracking turret (360° yaw, 180° pitch) that aims ahead of the drone on a path
  extrapolated from PX4 telemetry. Link-loss returns to base fell from 4+ per hour to about 1 every 2 hours (8×).
  ESP32 firmware in C++ on micro-ROS: inverse kinematics of the pan-tilt, quaternion-based PID, servo encoder
  feedback; simulated in Gazebo. Never claim motor drive or FOC (bought servo drivers), or IMU fusion.
- **PX4–ROS:** the drone's PX4–ROS bridge over MAVROS on a Jetson, with GPS/IMU localization, tested in PX4 SIL
  (Gazebo) and in flight. Not his: PX4 parameter and failsafe configuration.
- **4G video:** ground-station video went from 4 to 24 FPS in flight tests.

## ESROP Global Research Intern, University of Toronto & KMUTT IC2 Lab (May 2024 – Aug 2024)
- **Claim:** adaptive EKF for quaternion IMU pose that scales the accelerometer noise covariance with measured
  acceleration (trusting the gyro more in hard maneuvers). Compared with a standard EKF in MATLAB/Simulink and in
  3 maneuvering tests he designed: 32% less drift over a 10-minute dead-reckoning window on a mobile robot.
- **Never write:** "paper" or "publication" (it was a lab tutorial, never published); PID work.

## FIRST Robotics Competition: Team Captain, then Mentor (Nov 2021 – Jun 2025)
- **Claim:** captain Nov 2021 – Apr 2023, mentor to Jun 2025. First competition win and finals in 8 years; 25-place
  provincial gain (2022 to 2023). Chose motors and gear reductions; designed and verified the electrical system;
  tuned position, velocity and acceleration-based PID on the motor controllers; set up the elevator's travel limits
  and homing. Mentored new members in CAD and electrical design.
- **Never write:** torque control, force control or FOC; a percentage for member engagement (none recorded).

## Projects
- **Thrust-Vector-Controlled Rocket (Sep 2024 – present, 3-person team):** designed the body and gimbal in
  Onshape; 3-DOF Simulink model (Aerospace Blockset; its 3DOF blocks are planar). Wrote the PID attitude
  controller and defined the UKF's state; a teammate wrote the filter's predict/update steps. Bench hot-fire:
  oscillations decayed but hadn't settled by burnout. Never write "wrote the UKF" or "stabilized the rocket".
- **Deep-Learning Visual Odometry (Jan – Apr 2025, 4-person course team):** built the ROS-bag training pipeline in
  PyTorch (20 Hz frames synced to 100 Hz motion capture, 12,000 sequences); compared TSFormer-VO with DeepVO. Both
  drifted; never claim accuracy, and never call it SLAM.
- **Pet-Detection Camera (Nov – Dec 2024, solo):** Raspberry Pi 4 on ROS, GStreamer and Tailscale to a remote GPU
  running YOLO; detects the cat about 97% of the time. Be ready to say how 97% was measured. No feeding.
- **Independent Content Creator (Apr 2025 – present):** details kept private in this public example.

## Skills backed by the facts above
Rust, C, C++, Python, MATLAB; MPC (simulation), PID, EKF/UKF, sensor fusion, TRIAD calibration, vehicle dynamics,
multibody simulation, linear systems analysis (coursework); Embedded Rust, Embedded C, MISRA C, FreeRTOS, ESP-IDF,
ESP32 (C3, C6), SPI, UART, I2C (light), CAN (used, not architected), BLE (GATT), ESP-NOW, OTA updates; ROS, ROS 2,
micro-ROS, PX4, MAVROS, Gazebo, Simulink, SIL and HIL testing, Jetson, Raspberry Pi; KiCad, DFM, board bring-up,
oscilloscope, multimeter, Onshape, Git, Linux, code reviews, CI/CD (set up outside the company: ask where before a bullet);
NumPy, Pandas, SciPy, XGBoost, PyTorch, SQLite, FastAPI.
Not backed: chassis control, logic analyzer, ARM/Cortex-M/STM32, multicore, bare-metal, inverse dynamics,
ISO 26262, HARA, FMEA.

## Open questions (on the example resume, not yet recorded: the fact-checker should flag these)
- **"debugging the sensor's startup failures on the bench"** (BMI270): what failed and what fixed it isn't recorded.
- How many of the 100+ sway events were real-road sway, and how many competitor runs gave ζ = 0.55?
- A measured accuracy for the IMU EKF (never invent one).
- The rocket's measured decay rate in hot-fire.
- The candidate's part in the 4G video change, and how FPS was measured.
