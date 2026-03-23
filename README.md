# Welcome Camera

A Raspberry Pi facial recognition system that identifies family members at the front door and greets them with personalized spoken messages — including time, weather, and calendar events.

## Requirements

- Raspberry Pi (tested on Pi 4/5)
- USB webcam
- Speaker (Bluetooth or wired)
- Python 3.10+

## Setup

```bash
git clone https://github.com/kplunkett05/welcome-camera.git
cd welcome-camera
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Download face recognition models

```bash
mkdir -p data/models
cd data/models
curl -L -o shape_predictor_68_face_landmarks.dat.bz2 http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2
curl -L -o dlib_face_recognition_resnet_model_v1.dat.bz2 http://dlib.net/files/dlib_face_recognition_resnet_model_v1.dat.bz2
bunzip2 *.bz2
cd ../..
```

### Install espeak-ng (for text-to-speech)

```bash
sudo apt install espeak-ng
```

## Configuration

Edit `family_config.yaml` with your family members. Each person needs a `display_name` and `weather_location` (lat,lon — Google "my city coordinates"):

```yaml
family:
  kevin:
    display_name: "Kevin"
    weather_location: "37.77,-122.42"
    calendar_url: ""  # optional: private ICS URL from Google/Apple/Outlook
```

## Enroll Faces

```bash
python enroll.py --name kevin --count 10
```

Sit in front of the camera and move your head slightly between captures. Repeat for each family member.

## Run

```bash
python main.py
```

## Run on Boot (systemd)

```bash
sudo nano /etc/systemd/system/welcome-camera.service
```

```ini
[Unit]
Description=Welcome Camera
After=network.target bluetooth.target

[Service]
Type=simple
User=admin
WorkingDirectory=/home/admin/welcome-camera
ExecStart=/home/admin/welcome-camera/venv/bin/python main.py
Restart=on-failure
RestartSec=10
Environment=XDG_RUNTIME_DIR=/run/user/1000

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable welcome-camera
sudo systemctl start welcome-camera
```

## Useful Commands

```bash
sudo systemctl status welcome-camera   # check status
journalctl -u welcome-camera -f        # view logs
sudo systemctl restart welcome-camera   # restart after changes
python enroll.py --rebuild              # rebuild encodings from existing images
```
