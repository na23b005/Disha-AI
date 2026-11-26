# Fake phone call for testing without Twilio. It talks to the running server over the same
# websocket Twilio uses (8 kHz mu-law audio in 20 ms frames).
#
#   python sim_call.py --mic                     speak into the laptop mic, hear the replies on the speakers
#   python sim_call.py <caller.wav> [reply.wav]  stream a WAV file, save what the caller hears
#
# Start the server first:  python -m backend.main_server
import asyncio, audioop, base64, json, sys, threading, time, wave
import websockets

URL = "ws://127.0.0.1:5001/twilio/stream"
START = json.dumps({"event": "start", "start": {
    "streamSid": "SIM-1", "customParameters": {"caller": "+910000000001"}}})
STOP = json.dumps({"event": "stop"})

def media(pcm8k):
    """8 kHz 16-bit PCM -> a Twilio media message (mu-law, base64)."""
    payload = base64.b64encode(audioop.lin2ulaw(pcm8k, 2)).decode()
    return json.dumps({"event": "media", "media": {"payload": payload}})

def decode(msg):
    """A server media message -> 8 kHz 16-bit PCM (None for other messages)."""
    data = json.loads(msg)
    if data.get("event") != "media":
        return None
    return audioop.ulaw2lin(base64.b64decode(data["media"]["payload"]), 2)


async def from_file(wav_path, out_path):
    async with websockets.connect(URL) as ws:
        await ws.send(START)
        w = wave.open(wav_path)
        pcm8k, _ = audioop.ratecv(w.readframes(w.getnframes()), 2, 1, w.getframerate(), 8000, None)
        audio = pcm8k + b"\x00\x00" * 8000 * 2          # + 2 s silence so the VAD ends the utterance

        heard = bytearray()
        async def receive():
            try:
                while True:                              # stop after 60 s of no audio from the server
                    pcm = decode(await asyncio.wait_for(ws.recv(), timeout=60))
                    if pcm:
                        heard.extend(pcm)
            except (asyncio.TimeoutError, websockets.ConnectionClosed):
                pass

        rx = asyncio.create_task(receive())
        for i in range(0, len(audio), 320):              # 20 ms frames, like Twilio
            await ws.send(media(audio[i:i + 320]))
            await asyncio.sleep(0.02)
        print(f"sent {len(audio) / 16000:.1f}s of caller audio, waiting for the reply...")
        await rx
        await ws.send(STOP)
        print(f"received {len(heard) / 16000:.1f}s of audio from the server")

        with wave.open(out_path, "wb") as out:
            out.setnchannels(1); out.setsampwidth(2); out.setframerate(8000)
            out.writeframes(bytes(heard))
        print("saved what the caller hears to", out_path)


async def from_mic():
    import sounddevice as sd
    loop = asyncio.get_running_loop()
    mic = asyncio.Queue()
    speaker = bytearray()                 # 16 kHz PCM waiting to be played
    lock = threading.Lock()
    last_sound = [0.0]                    # when the speaker last played audio
    hang_up = asyncio.Event()

    def on_mic(indata, frames, t, status):
        loop.call_soon_threadsafe(mic.put_nowait, bytes(indata))

    def on_speaker(outdata, frames, t, status):
        n = frames * 2
        with lock:
            chunk = bytes(speaker[:n])
            del speaker[:n]
        if chunk:
            last_sound[0] = time.time()
        outdata[:] = chunk.ljust(n, b"\0")

    def wait_for_enter():
        try:
            input()
        except EOFError:                  # no keyboard attached: stay on the call
            return
        loop.call_soon_threadsafe(hang_up.set)

    async with websockets.connect(URL) as ws:
        async def send_mic():
            state, muted = None, None
            while True:
                pcm8k, state = audioop.ratecv(await mic.get(), 2, 1, 16000, 8000, state)
                # Laptop speakers feed into the mic, so the assistant would hear itself.
                # Send silence while it is talking (and for 0.5 s after), like a walkie-talkie.
                with lock:
                    busy = len(speaker) > 0
                busy = busy or time.time() - last_sound[0] < 0.5
                if busy != muted:
                    muted = busy
                    print("   (assistant speaking, mic muted)" if busy else ">> listening, speak now")
                await ws.send(media(bytes(len(pcm8k)) if busy else pcm8k))

        async def receive():
            state = None
            try:
                async for msg in ws:
                    pcm8k = decode(msg)
                    if pcm8k:
                        pcm16k, state = audioop.ratecv(pcm8k, 2, 1, 8000, 16000, state)
                        with lock:
                            speaker.extend(pcm16k)
            finally:
                loop.call_soon_threadsafe(hang_up.set)

        await ws.send(START)
        with sd.RawInputStream(samplerate=16000, channels=1, dtype="int16", blocksize=320, callback=on_mic), \
             sd.RawOutputStream(samplerate=16000, channels=1, dtype="int16", blocksize=320, callback=on_speaker):
            print("Connected. Wait for the welcome message, then ask in Malayalam.")
            print("Each answer takes about 40 s on this laptop. Press Enter to hang up.\n")
            threading.Thread(target=wait_for_enter, daemon=True).start()
            tasks = [asyncio.create_task(send_mic()), asyncio.create_task(receive())]
            await hang_up.wait()
            for task in tasks:
                task.cancel()
        try:
            await ws.send(STOP)
        except websockets.ConnectionClosed:
            pass
    print("Call ended.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--mic":
        asyncio.run(from_mic())
    elif len(sys.argv) > 1:
        asyncio.run(from_file(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "sim_reply.wav"))
    else:
        print(__doc__ or "usage: python sim_call.py --mic   |   python sim_call.py <caller.wav> [reply.wav]")
