def actual_mission(targetAltitude,hoverTime):
    counter = 0
    print("[ INFO  ] Autonomous Mission Started")
    while not vehicle.is_armable:
        print("[ INFO  ] Waiting the vehicle to initialize")
        time.sleep(1)
        counter = counter + 1
        if(counter >= 10)
            return False
    print("[ INFO  ] Arming motors")
    vehicle.mode = VehicleMode("GUIDED")
    vehicle.armed = True

    while not vehicle.armed:
        print("[ INFO  ] Waiting for vehicle to arm")
        time.sleep(1)

    print("[ INFO  ] Taking Off")
    vehicle.simple_takeoff(targetAltitude)

    while True:
        print("[ INFO  ] Altitude: "+ str(vehicle.location.global_relative_frame.alt))
    if vehicle.location.global_relative_frame.alt>=aTargetAltitude*0.95: 
        print("[ INFO  ] Reached target altitude")
        break
    time.sleep(hoverTime)
    vehicle.mode = VehicleMode("LAND")
        
