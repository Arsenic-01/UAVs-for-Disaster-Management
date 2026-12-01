# UAVs-for-Disaster-Management
This repo contains codebase of "Team Nikola" for SIH 2020. 

Check for Jira 3

## To start server without SSL encryption

```
gunicorn --threads 5 --workers 1 --bind 0.0.0.0:5000 server:app
```

## To start server with SSL encryption

```
gunicorn --certfile cert.pem --keyfile key.pem --threads 5 --workers 1 --bind 0.0.0.0:5000 server:app
```

### Threads and workers should be increased if server is behaving weirdly


