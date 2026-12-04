import wave
import numpy as np
import matplotlib.pyplot as plt

# === Step 1: Load the audio file ===
file_path = "lsb_stego_output.wav"  # or your own WAV file path

with wave.open(file_path, 'rb') as wf:
    n_channels = wf.getnchannels()
    samp_width = wf.getsampwidth()
    framerate = wf.getframerate()
    n_frames = wf.getnframes()
    audio_bytes = wf.readframes(n_frames)

# === Step 2: Convert audio to samples ===
samples = np.frombuffer(audio_bytes, dtype=np.int16)

# === Step 3: Basic info ===
print("Channels:", n_channels)
print("Sample Width:", samp_width, "bytes")
print("Frame Rate:", framerate, "Hz")
print("Duration (sec):", n_frames / framerate)
print("Sample Count:", len(samples))

# === Step 4: Extract LSBs ===
lsb_bits = samples & 1  # Bitwise AND to get least significant bit

# === Step 5: Plot Waveform ===
plt.figure(figsize=(12, 4))
plt.plot(samples[:2000])
plt.title("Waveform of First 2000 Samples")
plt.xlabel("Sample Index")
plt.ylabel("Amplitude")
plt.grid(True)
plt.show()

# === Step 6: Plot LSB Bit Pattern ===
plt.figure(figsize=(12, 2))
plt.step(range(2000), lsb_bits[:2000], where='mid')
plt.title("LSB Bit Pattern of First 2000 Samples")
plt.xlabel("Sample Index")
plt.ylabel("LSB (0 or 1)")
plt.yticks([0, 1])
plt.grid(True)
plt.show()

# === Optional: Print first 32 LSBs as binary ===
print("First 32 LSBs:", lsb_bits[:32].tolist())









