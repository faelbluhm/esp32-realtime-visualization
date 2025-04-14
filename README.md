# ESP32 Real-time Signal Visualization

A system for real-time visualization of signals from an ESP32 microcontroller using a Python backend and interactive web dashboard.

## Overview

This project implements a complete data pipeline to capture, process, and visualize signals from an ESP32 microcontroller in real-time:

1. **ESP32 (Signal Generation)**: Generates a sine wave signal with Gaussian noise and sends it via TCP Socket
2. **Python API (FastAPI)**: Acts as a bridge, receiving data from the ESP32 and forwarding it to clients via WebSockets
3. **Web Dashboard (Dash/Plotly)**: Visualizes the incoming data stream in an interactive graph

## Project Structure

```
├── esp32/
│   ├── main.py                # MicroPython code for ESP32
│   └── wifi_config_example.py # Template for the Wi-Fi credentials (copy to wifi_config.py)
├── server/
│   ├── api.py                 # FastAPI server with WebSocket endpoint
│   └── api_fft.py             # Same server, sending each sample with its timestamp
├── frontend/
│   ├── frontend.py            # Dash/Plotly web dashboard
│   └── frontend_fft.py        # Dashboard with live signal and FFT spectrum
├── .gitignore                 # Keeps esp32/wifi_config.py out of Git
├── README.md
└── LICENSE
```

## Installation

### Requirements

- Python 3.7+
- ESP32 with MicroPython firmware
- Required Python packages:
  ```
  fastapi
  uvicorn
  dash
  plotly
  websockets
  numpy        # only for the FFT dashboard
  ```

### Installation Steps

1. Clone this repository:
   ```bash
   git clone https://github.com/yourusername/esp32-realtime-visualization.git
   cd esp32-realtime-visualization
   ```

2. Install required Python packages:
   ```bash
   pip install fastapi uvicorn dash plotly websockets numpy
   ```

3. Upload `esp32/main.py` and your `esp32/wifi_config.py` (see below) to your ESP32 device (using tools like mpremote, ampy, rshell, or Thonny IDE)

## Usage

### 1. ESP32 Setup

1. Create your Wi-Fi configuration from the template and fill in your network:
   ```bash
   cp esp32/wifi_config_example.py esp32/wifi_config.py
   ```
   `wifi_config.py` is listed in `.gitignore`, so your credentials never go into the repository.

2. Run the code on the ESP32. It will:
   - Connect to WiFi
   - Start a TCP server on port 1234
   - Generate and send a sine wave signal with noise

### 2. Start the Backend API

Run the FastAPI server:
```bash
cd server
python api.py
```

The server will:
- Connect to the ESP32 via TCP socket on port 1234
- Process incoming data
- Expose a WebSocket endpoint at `ws://localhost:8001/ws`

### 3. Launch the Web Dashboard

Start the Dash frontend:
```bash
cd frontend
python frontend.py
```

Access the dashboard at: http://localhost:8050

### FFT version

To see the spectrum as well, run `python api_fft.py` (in `server/`) and `python frontend_fft.py` (in `frontend/`) instead. The dashboard shows the live signal and its FFT (Hann window, magnitude in dB), with the sampling rate estimated from the sample timestamps.

## How It Works

1. The ESP32 generates a sine wave with Gaussian noise, sampled at 50 Hz, and sends it through a TCP socket
2. The FastAPI server receives this data, processes it, and forwards it through a WebSocket connection
3. The Dash frontend connects to the WebSocket, receives the data, and updates the graph in real-time

## Fallback Mode

If the API can't connect to the ESP32, it automatically enters a simulation mode, generating synthetic data that mimics the ESP32's output.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgements

- [FastAPI](https://fastapi.tiangolo.com/) for the high-performance API framework
- [Dash/Plotly](https://dash.plotly.com/) for the interactive visualization
- [MicroPython](https://micropython.org/) for ESP32 programming
