"""
scripts/fake_twilio.py
Local test harness to simulate a Twilio WebSocket voice call stream.
Usage: python scripts/fake_twilio.py [optional_path_to_wav]
"""
import asyncio
import json
import base64
import sys
import wave
import audioop
import websockets

async def simulate_call(wav_path=None):
    uri = "ws://localhost:5001/twilio/stream"
    print(f"🔌 Connecting to {uri}...")
    
    try:
        async with websockets.connect(uri) as ws:
            # 1. Send start event
            start_event = {
                "event": "start",
                "start": {
                    "streamSid": "test_stream_12345",
                    "customParameters": {"caller": "+919999999999"}
                }
            }
            await ws.send(json.dumps(start_event))
            print("🚀 Sent 'start' event. Listening for welcome audio...")
            
            # Listen task for responses from backend
            received_frames = []
            async def listen():
                try:
                    while True:
                        msg = await ws.recv()
                        data = json.loads(msg)
                        if data.get("event") == "media":
                            payload = base64.b64decode(data["media"]["payload"])
                            # Decode mulaw 8k -> pcm 8k
                            pcm_8k = audioop.ulaw2lin(payload, 2)
                            received_frames.append(pcm_8k)
                            print("🔊 Received audio chunk from backend...", end="\r")
                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    print(f"\nListener closed: {e}")

            listener_task = asyncio.create_task(listen())
            
            # Give backend 3 seconds to send welcome audio
            await asyncio.sleep(3.0)
            
            # 2. Send audio chunks if WAV provided, otherwise send synthetic silence/speech
            if wav_path and os.path.exists(wav_path):
                print(f"\n🎙️ Streaming audio from {wav_path}...")
                with wave.open(wav_path, "rb") as wf:
                    framerate = wf.getframerate()
                    sampwidth = wf.getsampwidth()
                    channels = wf.getnchannels()
                    raw_pcm = wf.readframes(wf.getnframes())
                    
                    # Convert to mono 8kHz if needed
                    if channels > 1:
                        raw_pcm = audioop.tomono(raw_pcm, sampwidth, 1, 1)
                    if framerate != 8000:
                        raw_pcm, _ = audioop.ratecv(raw_pcm, sampwidth, 1, framerate, 8000, None)
                    
                    # Encode to mulaw
                    mulaw_data = audioop.lin2ulaw(raw_pcm, 2)
                    
                    # Stream 20ms chunks (160 bytes at 8kHz mulaw)
                    chunk_size = 160
                    for i in range(0, len(mulaw_data), chunk_size):
                        chunk = mulaw_data[i:i+chunk_size]
                        payload = base64.b64encode(chunk).decode("utf-8")
                        await ws.send(json.dumps({
                            "event": "media",
                            "media": {"payload": payload}
                        }))
                        await asyncio.sleep(0.02)
            
            # Send 1 second of silence (80 chunks = 1.6s) to trigger VAD end of sentence
            print("\n⏳ Sending trailing silence to trigger VAD completion...")
            silent_chunk = base64.b64encode(audioop.lin2ulaw(b"\x00"*320, 2)).decode("utf-8")
            for _ in range(80):
                await ws.send(json.dumps({
                    "event": "media",
                    "media": {"payload": silent_chunk}
                }))
                await asyncio.sleep(0.02)
            
            # Wait a few seconds for turn execution
            print("⏳ Waiting for backend pipeline turn execution...")
            await asyncio.sleep(5.0)
            
            # Clean up
            await ws.send(json.dumps({"event": "stop"}))
            listener_task.cancel()
            
            if received_frames:
                out_path = "test_reply.wav"
                all_pcm = b"".join(received_frames)
                with wave.open(out_path, "wb") as out_wf:
                    out_wf.setnchannels(1)
                    out_wf.setsampwidth(2)
                    out_wf.setframerate(8000)
                    out_wf.writeframes(all_pcm)
                print(f"\n✅ Saved reply audio to {out_path} ({len(all_pcm)} bytes)")
            else:
                print("\n⚠️ No reply audio received.")

    except Exception as e:
        print(f"❌ Connection error: {e}")

if __name__ == "__main__":
    import os
    default_wav = "disha_ai_native_success.wav" if os.path.exists("disha_ai_native_success.wav") else None
    wav_arg = sys.argv[1] if len(sys.argv) > 1 else default_wav
    asyncio.run(simulate_call(wav_arg))
