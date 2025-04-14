import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import threading
import asyncio
import websockets
from collections import deque
import time
import numpy as np

# Buffer circular com tamanho máximo para armazenar os últimos N pontos
data_buffer = deque(maxlen=200)
time_buffer = deque(maxlen=200)
start_time = time.time()

# Buffer para a FFT - precisa ser maior para análise de frequência adequada
fft_buffer = deque(maxlen=512)  # Tamanho da FFT (potência de 2 para eficiência)
fft_update_interval = 1.0  # Segundos entre atualizações da FFT
last_fft_update = 0

# Calcular a frequência de amostragem baseada nos dados recebidos
sampling_rate_estimates = deque(maxlen=100)
sampling_rate = 50  # valor inicial

last_remote_timestamp = None


async def websocket_receiver():
    global sampling_rate
    uri = "ws://localhost:8001/ws"
    while True:
        try:
            async with websockets.connect(uri) as websocket:
                print("Conectado ao servidor WebSocket")
                while True:
                    msg = await websocket.recv()
                    if ":" not in msg:
                        continue
                    try:
                        remote_time_str, value_str = msg.split(":")
                        remote_time = float(remote_time_str)
                        value = float(value_str)

                        # Atualiza buffers
                        data_buffer.append(value)
                        time_buffer.append(time.time() - start_time)
                        fft_buffer.append(value)

                        # Calcular taxa com base no tempo entre amostras do lado servidor
                        global last_remote_timestamp
                        if last_remote_timestamp is not None:
                            delta = remote_time - last_remote_timestamp
                            if delta > 0:
                                rate = 1.0 / delta
                                sampling_rate_estimates.append(rate)
                                sampling_rate = sum(sampling_rate_estimates) / len(
                                    sampling_rate_estimates
                                )
                        last_remote_timestamp = remote_time
                    except ValueError:
                        print(f"Valor inválido recebido: {msg}")
        except Exception as e:
            print(f"Erro no WebSocket: {e}")
            await asyncio.sleep(1)


# Thread para executar o loop assíncrono
def websocket_thread():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(websocket_receiver())


# Função para calcular a FFT
def calculate_fft():
    if len(fft_buffer) < 64:  # Precisamos de pelo menos alguns pontos
        return [], []

    # Converte o buffer para array numpy
    signal = np.array(list(fft_buffer))

    # Aplica janela Hanning para reduzir vazamento espectral
    window = np.hanning(len(signal))
    signal_windowed = signal * window

    # Calcula a FFT
    fft_result = np.fft.rfft(signal_windowed)

    # Obtém as magnitudes (em dB para melhor visualização)
    magnitudes = 20 * np.log10(np.abs(fft_result) + 1e-10)  # Evita log(0)

    # Calcula as frequências correspondentes
    freqs = np.fft.rfftfreq(len(signal), d=1 / sampling_rate)

    print(f"[INFO] sampling_rate usado na FFT: {sampling_rate:.2f} Hz")

    return freqs, magnitudes


# Inicia a thread do WebSocket
threading.Thread(target=websocket_thread, daemon=True).start()

# Configuração do app Dash
app = dash.Dash(__name__)
app.layout = html.Div(
    [
        html.H2("Análise de Sinal em Tempo Real"),
        # Gráfico do Sinal no Tempo
        html.Div(
            [
                html.H3("Sinal no Domínio do Tempo"),
                dcc.Graph(id="live-graph"),
            ]
        ),
        # Gráfico da FFT
        html.Div(
            [
                html.H3("Espectro de Frequência (FFT)"),
                dcc.Graph(id="fft-graph"),
            ]
        ),
        dcc.Interval(id="interval-component", interval=200, n_intervals=0),
    ]
)


# Callback para atualizar os gráficos
@app.callback(
    [Output("live-graph", "figure"), Output("fft-graph", "figure")],
    [Input("interval-component", "n_intervals")],
)
def update_graphs(n):
    global last_fft_update

    # Figura do sinal no tempo
    time_fig = go.Figure()
    if len(data_buffer) > 0:
        time_fig.add_trace(
            go.Scatter(
                x=list(time_buffer), y=list(data_buffer), mode="lines", name="Sinal"
            )
        )

        time_fig.update_layout(
            xaxis=dict(title="Tempo (s)"),
            yaxis=dict(title="Amplitude"),
            height=400,
            margin=dict(l=50, r=50, t=30, b=50),
        )

    # Figura da FFT (atualizada periodicamente)
    fft_fig = go.Figure()
    current_time = time.time()

    # Atualiza a FFT apenas em intervalos específicos para não sobrecarregar
    if current_time - last_fft_update >= fft_update_interval and len(fft_buffer) > 64:
        last_fft_update = current_time
        freqs, magnitudes = calculate_fft()

        fft_fig.add_trace(go.Scatter(x=freqs, y=magnitudes, mode="lines", name="FFT"))

        fft_fig.update_layout(
            xaxis=dict(
                title="Frequência (Hz)",
                range=[0, sampling_rate / 2],  # Frequência de Nyquist
            ),
            yaxis=dict(title="Magnitude (dB)"),
            height=400,
            margin=dict(l=50, r=50, t=30, b=50),
        )
    else:
        # Se não for hora de atualizar, apenas reutiliza a última FFT
        freqs, magnitudes = calculate_fft()
        fft_fig.add_trace(go.Scatter(x=freqs, y=magnitudes, mode="lines", name="FFT"))

        fft_fig.update_layout(
            xaxis=dict(
                title="Frequência (Hz)",
                range=[0, sampling_rate / 2],  # Frequência de Nyquist
            ),
            yaxis=dict(title="Magnitude (dB)"),
            height=400,
            margin=dict(l=50, r=50, t=30, b=50),
        )

    return time_fig, fft_fig


if __name__ == "__main__":
    app.run(debug=False, port=8050)
