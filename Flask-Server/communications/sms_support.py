from initialize import *

# google_map link = http://maps.google.com/?q=20.013333547449108,73.82106683373763&t=k

def send_sms(latitude, longitude, no_of_people, search_radius):

    if config.sms_alerts == True:

    # numberOfPeople = 10
    # latitude = 20.013195841536323
    # longitude = 73.82014080562627

        map_web_link = "http://maps.google.com/?q="+str(latitude)+","+str(longitude)+"&t=k"
        android_map_link = "geo:"+str(latitude)+","+str(longitude)+"?z=2"

        for number in config.SMS_TO:
            twilio_client.messages.create(
                to =number,
                from_= config.SMS_NUMBER,
                body = "RESCUE ALERT !!!\nEstimated " + str(no_of_people) + " people spotted at location \nlatitude : " + str(latitude) + " \nlongitude : " + str(longitude) + "\nWithin search radius of " + str(search_radius) + "m\nSee of Google maps : \n" + map_web_link
            )
