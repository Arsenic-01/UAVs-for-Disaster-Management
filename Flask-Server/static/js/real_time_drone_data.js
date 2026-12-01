
var latitude = '';
var longitude = '';
var selectedDroneId = '0';

// $(document).ready(function() {
var url = 'https://'+document.domain+':'+location.port+'/api/drone_parameters'
var req = new XMLHttpRequest();
window.setInterval(function() {
    // make a GET request to parse the GeoJSON at the url
    req.open('GET', url, true);
    req.onload = function() {
        if (this.status >= 200 && this.status < 400) {
            var json = JSON.parse(this.response);
            console.log("drone data : ",json)
            msg = json
            // console.log("drone id : ", selectedDroneId)
            if(selectedDroneId == '0') {
                document.getElementById("battery").innerHTML = msg[0].battery;
                document.getElementById("gps_location").innerHTML = msg[0].latitude+ ", " + msg[0].longitude;
                document.getElementById("altitude").innerHTML = msg[0].altitude;
                document.getElementById("compass_heading").innerHTML = msg[0].compass_heading;
                document.getElementById("companion_status").innerHTML = msg[0].companion_status;
                document.getElementById("drone_connection_status").innerHTML = msg[0].drone_connection_status;
                document.getElementById("selectedDroneName").innerHTML = 'Selected Drone: 1'
                console.log("In drone 1")
            } else {
                document.getElementById("battery").innerHTML = msg[1].battery;
                document.getElementById("gps_location").innerHTML = msg[1].latitude+ ", " + msg[1].longitude;
                document.getElementById("altitude").innerHTML = msg[1].altitude;
                document.getElementById("compass_heading").innerHTML = msg[1].compass_heading;
                document.getElementById("companion_status").innerHTML = msg[1].companion_status;
                document.getElementById("drone_connection_status").innerHTML = msg[1].drone_connection_status;
                document.getElementById("selectedDroneName").innerHTML = 'Selected Drone: 2'
                console.log("In drone 2")
    
            }
        }
    };
    req.send();
}, 3000);

    // var socket = io.connect('http://'+document.domain+':'+location.port+'/drone_parameters');
    // socket.on("data",function(msg) {
    //     console.log("In real time drone data")
    //     console.log("Selected drone : ", selectedDroneId)
    //     latitude = msg.latitude;
    //     longitude = msg.longitude;

    //     if(selectedDroneId == '0') {
    //         document.getElementById("battery").innerHTML = msg[0].battery;
    //         document.getElementById("gps_location").innerHTML = msg[0].latitude+ ", " + msg[0].longitude;
    //         document.getElementById("altitude").innerHTML = msg[0].altitude;
    //         document.getElementById("compass_heading").innerHTML = msg[0].compass_heading;
    //         document.getElementById("companion_status").innerHTML = msg[0].companion_status;
    //         document.getElementById("drone_connection_status").innerHTML = msg[0].drone_connection_status;
    //         document.getElementById("selectedDroneName").innerHTML = 'Selected Drone: 1'
    //         console.log("In drone 1")    
    //     } else {
    //         document.getElementById("battery").innerHTML = msg[1].battery;
    //         document.getElementById("gps_location").innerHTML = msg[1].latitude+ ", " + msg[1].longitude;
    //         document.getElementById("altitude").innerHTML = msg[1].altitude;
    //         document.getElementById("compass_heading").innerHTML = msg[1].compass_heading;
    //         document.getElementById("companion_status").innerHTML = msg[1].companion_status;
    //         document.getElementById("drone_connection_status").innerHTML = msg[1].drone_connection_status;
    //         document.getElementById("selectedDroneName").innerHTML = 'Selected Drone: 2'
    //         console.log("In drone 2")

    //     }
    // });
// });

function changeDroneId(drone_id) {
    selectedDroneId = drone_id;
    videoWindow = document.getElementById(`drone${selectedDroneId}`)
    if(drone_id == 0) {
        document.getElementById('drone1').style.display = "block";
        document.getElementById('drone2').style.display = "none";
    } else {
        document.getElementById('drone1').style.display = "none";
        document.getElementById('drone2').style.display = "block";
    }
}
