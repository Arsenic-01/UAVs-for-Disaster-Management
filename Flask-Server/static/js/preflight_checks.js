
var latitude = '';
var longitude = '';
$(document).ready(function() {
    // TODO - 
    var socket = io.connect('https://'+document.domain+':'+location.port+'/preflight_checks',{ query: "drone_id=2" });
    console.log("IN js");

    // $("#1").delay("slow").fadeIn();
    //     $("#2").delay("fast").fadeIn();
    //     $("#3").delay(800).fadeIn();
    //     $("#4").delay(2000).fadeIn();
    //     $("#5").delay(4000).fadeIn();

    socket.on("data",function(msg) {
        console.log("in");
        console.log("fc connection",msg.fc_connection);
        console.log("accelerometer : ",msg.accelerometer);
        console.log("barometer :",msg.barometer );
        console.log("compass : ",msg.compass);
        console.log("gps_status : ",msg.gps_status);
        console.log("gps_visible_sat :",msg.gps_visible_sat);
        console.log("ekf_status : ",msg.ekf_status);
        console.log("battery_level : ",msg.battery_level);
        console.log("system_status : ",msg.system_status);
        console.log("is_armable : ",msg.is_armable);
        console.log("heart_beat : ",msg.heart_beat);

        
        var flag = 1;
        if(msg.fc_connection === "success"){
            document.getElementById("fc_connection_s").style.display = "block";
            document.getElementById("fc_connection_f").style.display = "none";
            document.getElementById("fc_connection").innerHTML = "Connected";
        } else{
            document.getElementById("fc_connection_s").style.display = "none";
            document.getElementById("fc_connection_f").style.display = "block";
            document.getElementById("fc_connection").innerHTML = "Disconnected";
            flag = 0;
        }

        if(msg.accelerometer === "success" && msg.fc_connection === "success"){
            document.getElementById("accelerometer_s").style.display = "block";
            document.getElementById("accelerometer_f").style.display = "none";
            document.getElementById("accelerometer").innerHTML = "Calibrated";
        } else{
            document.getElementById("accelerometer_s").style.display = "none";
            document.getElementById("accelerometer_f").style.display = "block";
            flag = 0;
        }

        if(msg.barometer === "success" && msg.fc_connection === "success" ) {
            document.getElementById("barometer_s").style.display = "block";
            document.getElementById("barometer_f").style.display = "none";
            document.getElementById("barometer").innerHTML = "Calibrated";
        } else{
            document.getElementById("barometer_s").style.display = "none";
            document.getElementById("barometer_f").style.display = "block";
            flag = 0;
        }
        
        if(msg.compass === "success" && msg.fc_connection === "success") {
            document.getElementById("compass_s").style.display = "block";
            document.getElementById("compass_f").style.display = "none";
            document.getElementById("compass").innerHTML = "Calibrated";
        } else{
            document.getElementById("compass_s").style.display = "none";
            document.getElementById("compass_f").style.display = "block";
            flag = 0;
        }

        if(msg.gps_status === "no lock" ){
            document.getElementById("gps_status_s").style.display = "none";
            document.getElementById("gps_status_f").style.display = "block";
            document.getElementById("gps_status").innerHTML = "No Lock Acquired";
            flag = 0;
        } else if(msg.gps_status === "2d lock") {
            document.getElementById("gps_status_s").style.display = "none";
            document.getElementById("gps_status_f").style.display = "block";
            document.getElementById("gps_status").innerHTML = "2D Lock Acquired But 3D Required";
            flag = 0;
        } else if(msg.gps_status === "3d lock") {
            document.getElementById("gps_status_s").style.display = "block";
            document.getElementById("gps_status_f").style.display = "none";
            document.getElementById("gps_status").innerHTML = "3D Lock Acquired";
        }

        if(msg.fc_connection === "success"){
            document.getElementById("gps_visible_sat_s").style.display = "block";
            document.getElementById("gps_visible_sat_f").style.display = "none";
            document.getElementById("gps_visible_sat").innerHTML = msg.gps_visible_sat;
        }else {
            document.getElementById("gps_visible_sat_s").style.display = "none";
            document.getElementById("gps_visible_sat_f").style.display = "block";
            document.getElementById("gps_visible_sat").innerHTML = "Not Available";
            flag = 0;


        }
        

        if(msg.ekf_status === "success" && msg.fc_connection === "success" ) {
            document.getElementById("ekf_status_s").style.display = "block";
            document.getElementById("ekf_status_f").style.display = "none";
            document.getElementById("ekf_status").innerHTML = "OK";
        } else{
            document.getElementById("ekf_status_s").style.display = "none";
            document.getElementById("ekf_status_f").style.display = "block";
            document.getElementById("ekf_status").innerHTML = "Failed";
            flag = 0;
        }
        
        if(msg.battery_level === "success" && msg.fc_connection === "success") {
            document.getElementById("battery_level_s").style.display = "block";
            document.getElementById("battery_level_f").style.display = "none";
            document.getElementById("battery_level").innerHTML = "Battery Above 80%";
        } else{
            document.getElementById("battery_level_s").style.display = "none";
            document.getElementById("battery_level_f").style.display = "block";
            document.getElementById("battery_level").innerHTML = "Battery Below 80%";
            flag = 0;
        }

        if(msg.system_status === "STANDBY" && msg.fc_connection === "success") {
            document.getElementById("system_status_s").style.display = "block";
            document.getElementById("system_status_f").style.display = "none";
            document.getElementById("system_status").innerHTML = "STANDBY";
        } else{
            document.getElementById("system_status_s").style.display = "none";
            document.getElementById("system_status_f").style.display = "block";
            document.getElementById("system_status").innerHTML = msg.system_status;
            flag = 0;
        }

        if(msg.is_armable === "success" && msg.fc_connection === "success"){
            document.getElementById("is_armable_s").style.display = "block";
            document.getElementById("is_armable_f").style.display = "none";
            document.getElementById("is_armable").innerHTML = "Ready to ARM";
        } else{
            document.getElementById("is_armable_s").style.display = "none";
            document.getElementById("is_armable").style.display = "block";
            document.getElementById("is_armable").innerHTML = "Failed";
            flag = 0;
        }
        
        if(msg.heart_beat === "success" && msg.fc_connection === "success"){
            document.getElementById("heart_beat_s").style.display = "block";
            document.getElementById("heart_beat_f").style.display = "none";
            document.getElementById("heart_beat").innerHTML = "Received";
        } else{
            document.getElementById("heart_beat_s").style.display = "none";
            document.getElementById("heart_beat_f").style.display = "block";
            document.getElementById("heart_beat").innerHTML = "Failed";
            flag = 0;
        }
        
        
        
        
        if(flag == 0){
            document.getElementById("button").style.display = 'none';

        }else {
            document.getElementById("button").style.display = 'block';
        }
        
        
        // document.getElementById("system_status").innerHTML = msg.system_status;
       
        

    });

    // socket.on("drone_connection_status",function(msg) {
    //     console.log("HELLO");
    //     console.log("Drone connection status : ",msg.drone_connection_status);
        
    // });
});

