from initialize import *




def send_call(latitude, longitude, no_of_people, search_radius):

    if config.call_alerts == True:

    # no_of_peoplenumberOfPeople = 10
    # latitude = 20.013195841536323
    # longitude = 73.82014080562627

        for number in config.SMS_TO:
            s = "<Response><Say>RESCUE ALERT : Estimated " + str(no_of_people) + " people spotted at location latitude : " + str(latitude) + " and longitude : " + str(longitude) + "and in search radius of "+ str(search_radius) +"meters. Also sms is send</Say></Response>"
            call = twilio_client.calls.create(
                twiml= s,
                to= number,
                from_= config.SMS_NUMBER
            )