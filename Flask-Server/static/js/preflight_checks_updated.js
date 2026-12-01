
var latitude = '';
var longitude = '';
var no_of_drones = 2
var current_drone = 0

var incoming_data;
var socket = io()

$(document).ready(function() {
    socket = io.connect('https://'+document.domain+':'+location.port+'/preflight_checks');
    buildSidebar(no_of_drones)

  console.log("in preflight checks")
  socket.on("data",function(msg) {
    console.log("msg : ",msg)

    flags = [1,1]

      console.log("current_drone in checks", current_drone)

    msg = msg.data[current_drone]

    document.getElementById('drone_dynamic').innerHTML=`Drone ${current_drone + 1}`
        
    if(msg.fc_connection === "success"){
        document.getElementById("fc_connection_s").style.display = "block";
        document.getElementById("fc_connection_f").style.display = "none";
        document.getElementById("fc_connection").innerHTML = "Connected";
        
    } else{
        document.getElementById("fc_connection_s").style.display = "none";
        document.getElementById("fc_connection_f").style.display = "block";
        document.getElementById("fc_connection").innerHTML = "Disconnected";
        flags[current_drone] = 0
    }

    if(msg.accelerometer === "success" && msg.fc_connection === "success"){
        document.getElementById("accelerometer_s").style.display = "block";
        document.getElementById("accelerometer_f").style.display = "none";
        document.getElementById("accelerometer").innerHTML = "Calibrated";
        
    } else{
        document.getElementById("accelerometer_s").style.display = "none";
        document.getElementById("accelerometer_f").style.display = "block";
        document.getElementById("accelerometer").innerHTML = "Not Calibrated";
        flags[current_drone] = 0

    }

    if(msg.barometer === "success" && msg.fc_connection === "success" ) {
        document.getElementById("barometer_s").style.display = "block";
        document.getElementById("barometer_f").style.display = "none";
        document.getElementById("barometer").innerHTML = "Calibrated";
        
    } else{
        document.getElementById("barometer_s").style.display = "none";
        document.getElementById("barometer_f").style.display = "block";
        document.getElementById("barometer").innerHTML = "Not Calibrated";
        flags[current_drone] = 0

    }
    
    if(msg.compass === "success" && msg.fc_connection === "success") {
        document.getElementById("compass_s").style.display = "block";
        document.getElementById("compass_f").style.display = "none";
        document.getElementById("compass").innerHTML = "Calibrated";
        
    } else{
        document.getElementById("compass_s").style.display = "none";
        document.getElementById("compass_f").style.display = "block";
        document.getElementById("compass").innerHTML = "Not Calibrated";
        flags[current_drone] = 0

    }

    if(msg.gps_status === "no lock" ){
        document.getElementById("gps_status_s").style.display = "none";
        document.getElementById("gps_status_f").style.display = "block";
        document.getElementById("gps_status").innerHTML = "No Lock Acquired";
        flags[current_drone] = 0

    } else if(msg.gps_status === "2d lock") {
        document.getElementById("gps_status_s").style.display = "none";
        document.getElementById("gps_status_f").style.display = "block";
        document.getElementById("gps_status").innerHTML = "2D Lock Acquired But 3D Required";
        flags[current_drone] = 0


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
        flags[current_drone] = 0
    }
    

    if(msg.ekf_status === "success" && msg.fc_connection === "success" ) {
        document.getElementById("ekf_status_s").style.display = "block";
        document.getElementById("ekf_status_f").style.display = "none";
        document.getElementById("ekf_status").innerHTML = "OK";
        
    } else{
        document.getElementById("ekf_status_s").style.display = "none";
        document.getElementById("ekf_status_f").style.display = "block";
        document.getElementById("ekf_status").innerHTML = "Failed";
        flags[current_drone] = 0

    }
    
    if(msg.battery_level === "success" && msg.fc_connection === "success") {
        document.getElementById("battery_level_s").style.display = "block";
        document.getElementById("battery_level_f").style.display = "none";
        document.getElementById("battery_level").innerHTML = "Battery Above 80%";
        
    } else{
        document.getElementById("battery_level_s").style.display = "none";
        document.getElementById("battery_level_f").style.display = "block";
        document.getElementById("battery_level").innerHTML = "Battery Below 80%";
        flags[current_drone] = 0

    }

    if(msg.system_status === "STANDBY" && msg.fc_connection === "success") {
        document.getElementById("system_status_s").style.display = "block";
        document.getElementById("system_status_f").style.display = "none";
        document.getElementById("system_status").innerHTML = "STANDBY";
        
    } else{
        document.getElementById("system_status_s").style.display = "none";
        document.getElementById("system_status_f").style.display = "block";
        document.getElementById("system_status").innerHTML = msg.system_status;
        flags[current_drone] = 0

    }

    if(msg.is_armable === "success" && msg.fc_connection === "success"){
        document.getElementById("is_armable_s").style.display = "block";
        document.getElementById("is_armable_f").style.display = "none";
        document.getElementById("is_armable").innerHTML = "Ready to ARM";
        
    } else{
        document.getElementById("is_armable_s").style.display = "none";
        document.getElementById("is_armable").style.display = "block";
        document.getElementById("is_armable").innerHTML = "Failed";
        flags[current_drone] = 0
    }
    
    if(msg.heart_beat === "success" && msg.fc_connection === "success"){
        document.getElementById("heart_beat_s").style.display = "block";
        document.getElementById("heart_beat_f").style.display = "none";
        document.getElementById("heart_beat").innerHTML = "Received";
        
    } else{
        document.getElementById("heart_beat_s").style.display = "none";
        document.getElementById("heart_beat_f").style.display = "block";
        document.getElementById("heart_beat").innerHTML = "Failed";
        flags[current_drone] = 0

    }
    

    // if(flags[0] == 1) {
    //     // document.getElementById(`correct0`).style.display= 'block'
    //     document.getElementById(`loading0`).style.display = 'none'
    // } else {
    //     // document.getElementById(`correct0`).style.display= 'none'
    //     document.getElementById(`loading0`).style.display = 'block'
    // }

    // if(flags[1] == 1) {
    //     // document.getElementById(`correct1`).style.display= 'block'
    //     document.getElementById(`loading1`).style.display = 'none'
    // } else {
    //     // document.getElementById(`correct1`).style.display= 'none'
    //     document.getElementById(`loading1`).style.display = 'block'

    // }


    console.log("flags", flags)
    if(flags[0] == 1 && flags[1] == 1) {
        document.getElementById("button").style.display = 'block'
    } else {
        document.getElementById("button").style.display = 'none'
    }

  });


  function buildSidebar(no_of_drones) {
    for(i=0;i < no_of_drones;i++) {
      var anchor_tag = document.getElementById('drone_display')
      var drone =document.createElement('div')
      drone.id=`drone${i+1}`
      drone.setAttribute("onclick", `change_current_drone(${i})`);
      var drone_no =document.createElement('h5')
      drone_no.id = `id-${i}`
      drone_no_text = document.createTextNode( `Drone ${i+1}` )
    //   var drone_no =document.createElement('h5')
    //   drone_no.id = `id-${i}`
    //   drone_no_text = document.createTextNode( `Drone ${i+1}` )
      // drone_no.onclick = "preflight_checks(i)";
      drone_no.appendChild(drone_no_text)
      var loading =document.createElement('div')
      loading.classList.add('spinner-border', 'text-danger')
      loading.id=`loading${i}`
      var icons =document.createElement('div')
      icons.id=`preflight_checks${i}`
    //   var correct =document.createElement('i')
    //   correct.classList.add('fas' ,'fa-check' ,'fa-lg')
    //   correct.id=`correct${i}`
    //   correct.style.display = "none";
    //   var incorrect =document.createElement('i')
    //   incorrect.classList.add('far' ,'fa-times-circle' ,'fa-lg')
    //   incorrect.id = `incorrect${i}`
    //   icons.appendChild(correct)
    //   icons.appendChild(incorrect)
      drone.appendChild(drone_no)
      drone.appendChild(loading)
      drone.appendChild(icons)
  
      anchor_tag.appendChild(drone)
    }
  }

});

function change_current_drone(drone_id) {
    current_drone = parseInt(drone_id)
    console.log("current drone changed : ",current_drone)
}

$(window).unload(function () {
    socket.disconnect()
});



