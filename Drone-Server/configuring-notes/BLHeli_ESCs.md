# Electronic Speed Controllers

* An Electronic Speed Controllers (ESCs) is an electronic circuit that controls and regulates the speed of an electric motor. 
* Since flight controllers running at 5v or 3.3v cannot drive a motor that run on 20V and large amount of current, ESCs are used. 
* ESCs takes signal as input from flight controller and is directly connected to battery source. 
* According to the signal they provide appropriate voltage and current to the motor and controls the speed.

## BLHeli ESCs
* BLHeli ESCs are advanced ESCs running with 8-bit to 32-bit microcontrollers and can run digital signal protocol DShot.

----
## DShot Protocol
DShot is a new communication protocol between flight controller (FC) and ESC, substitute to Oneshot and Multishot. DShot stands for Digital Shot.
### Advantages of DShot
* No More ESC Calibration Required (no oscillator drift)
* More Accurate ESC Signal, and more robust against electrical noise
* Higher Resolution of 2048 Steps, compared to others of 1000 steps
* Faster Than Oneshot
* Safer, every signal – ESC can detect and reject corrupted data

----
## Configuration the BLHeli Firmware [Link](https://oscarliang.com/best-blheli-32-settings/)
1. **Music Editor**: 
    - You can add music at the startup of the ESCs and it will play that tone whenever the ESCs are powered.
2. **PWM Frequency**:
    - How often the microcontroller (MCU) in the ESC sends updates to the MOSFET. This basically means how often the ESC drives the motor.
    - High frequency can solve mid throttle oscillations, motor run smoother and tend to generate less noise.
3. **Motor Timing**:
    - Higher motor timing is less likely to have “desync” issues.
    - Increasing motor timing also increases the power of your motor at the expense of efficiency.
    - For huge motors and propeller (e.g. 10") lower timing (less than 22) can be set.
4. **ESC Protocol**:
    - DShot150 is recommended by Ardupilot because of slow PID Loop rate of AC (400Hz).
5. **Demag compensation**:
    - This setting can help reduce “desync”. Just leave the setting at default unless you have desync issues, otherwise change it to high.
    - High power builds (e.g. 6S or hexacopters) that suffer from electrical noise may benefit from setting demag to High.
6. **Rampup Power**:
    - It’s previously known as Startup Power in older BLHeli version.
    - If the motors are pushing close to the limit of your ESC’s, current spikes from punch-outs could inflict damage, reducing Rampup Power can lessen this risk.
    - Basically it limits the power that ramps up when the throttle goes to high in less amount of time. It becomes more safer and also increasing efficiency by saving the power destoryed while the motor prop is increasing the speed slowly because of physical limitation of increasing the RPM suddenly.
    - This can also save the ESCs from frying if the motor is pulling too much of current while increasing the RPM suddenly.
7. **Current Protection**:
    - Current protection limits the amperage passing through the ESC. The purpose is similar to Rampup Power, but the Current Protection setting is more specific on current limit.
    - Potentially this can be used to protect your ESC from “burning” due to current spikes, crashing and desyncs. But as long as the current rating of your ESC meets the requirement, you shouldn’t need to worry about it.
<br><br>

### Table with settings of both the drones

| Settings | Mini Drone (BLHeli32) | Large Drone |
| --- | --- | --- |
| PWM Frequency | Default 24k | Default |
| Motor Timing | Auto | Medium |
| Dshot Firmware | DShot150 | DShot150 |
| Demag Compensation | High | High |
| Ramup Power | 25% | 0.25 |
| Current Protection | Off | NA |

<br>
Everything else is set to default because it was optimal for the current builds.





