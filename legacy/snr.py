import wave
import numpy as np
def read_wav_samples(path):
    """Reads a 16-bit PCM WAV file and returns a NumPy array of samples."""
    with wave.open(path, 'rb') as wf:
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64)
 
def calculate_snr(original_samples, modified_samples):
    """
    Calculates the Signal-to-Noise Ratio (SNR) in decibels between
    the original and modified signals.
    SNR = 10 * log10(signal_power / noise_power)
    """
    n = min(len(original_samples), len(modified_samples))
    orig = original_samples[:n]
    mod  = modified_samples[:n]
    signal_power = np.mean(orig ** 2)
    noise_power  = np.mean((orig - mod) ** 2)
    if noise_power == 0:
        return float('inf')  
    return 10 * np.log10(signal_power / noise_power)

if __name__ == "__main__":
    orig_path  = "lsb_carrier_20s.wav"
    stego_path = "lsb_stego_output.wav"
    
    orig_samples  = read_wav_samples(orig_path)
    stego_samples = read_wav_samples(stego_path)
    snr_value = calculate_snr(orig_samples, stego_samples)
    print(f"SNR between original and stego: {snr_value:.2f} dB")
