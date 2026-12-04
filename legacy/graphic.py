import os
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

from cryptography.exceptions import InvalidTag

import stego_core as core


class LSBStegoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LSB Audio Steganography — AES-256-GCM")
        self.geometry("720x560")
        self._create_widgets()

    def _create_widgets(self):
        notebook = ttk.Notebook(self)
        notebook.pack(expand=True, fill='both')

        # ---------------- Tab 1: Embed & Encrypt ----------------
        tab_embed = ttk.Frame(notebook)
        notebook.add(tab_embed, text="Embed & Encrypt")

        embed_frame = ttk.LabelFrame(tab_embed, text="Embed Message & Encrypt")
        embed_frame.pack(padx=10, pady=10, fill='both', expand=True)

        ttk.Label(embed_frame, text="Select WAV Audio (16-bit PCM):").grid(
            row=0, column=0, sticky="w", padx=5, pady=5)
        self.embed_audio_path = tk.StringVar()
        ttk.Entry(embed_frame, textvariable=self.embed_audio_path, width=50).grid(
            row=0, column=1, padx=5, pady=5)
        ttk.Button(embed_frame, text="Browse...", command=self._browse_embed_audio).grid(
            row=0, column=2, padx=5, pady=5)

        ttk.Label(embed_frame, text="Secret Message:").grid(
            row=1, column=0, sticky="nw", padx=5, pady=5)
        self.message_text = scrolledtext.ScrolledText(embed_frame, width=50, height=5)
        self.message_text.grid(row=1, column=1, columnspan=2, padx=5, pady=5)

        ttk.Label(embed_frame, text="Password:").grid(
            row=2, column=0, sticky="w", padx=5, pady=5)
        self.embed_password = tk.StringVar()
        ttk.Entry(embed_frame, textvariable=self.embed_password, width=40, show="*").grid(
            row=2, column=1, sticky="w", padx=5, pady=5)

        ttk.Label(embed_frame, text="Confirm Password:").grid(
            row=3, column=0, sticky="w", padx=5, pady=5)
        self.embed_password_confirm = tk.StringVar()
        ttk.Entry(embed_frame, textvariable=self.embed_password_confirm, width=40, show="*").grid(
            row=3, column=1, sticky="w", padx=5, pady=5)

        ttk.Button(embed_frame, text="Embed & Encrypt", command=self._embed_and_encrypt).grid(
            row=4, column=1, pady=10)

        info = ("The output .bin file is self-contained (salt + nonce + "
                 "ciphertext) — you only need to remember the password to "
                 "decrypt it later. Nothing else to copy down.")
        ttk.Label(embed_frame, text=info, wraplength=620, foreground="#555").grid(
            row=5, column=0, columnspan=3, sticky="w", padx=5, pady=(10, 5))

        # ---------------- Tab 2: Decrypt & Extract ----------------
        tab_extract = ttk.Frame(notebook)
        notebook.add(tab_extract, text="Decrypt & Extract")

        extract_frame = ttk.LabelFrame(tab_extract, text="Decrypt & Extract Hidden Message")
        extract_frame.pack(padx=10, pady=10, fill='both', expand=True)

        ttk.Label(extract_frame, text="Select Encrypted File:").grid(
            row=0, column=0, sticky="w", padx=5, pady=5)
        self.encrypted_path = tk.StringVar()
        ttk.Entry(extract_frame, textvariable=self.encrypted_path, width=50).grid(
            row=0, column=1, padx=5, pady=5)
        ttk.Button(extract_frame, text="Browse...", command=self._browse_encrypted_file).grid(
            row=0, column=2, padx=5, pady=5)

        ttk.Label(extract_frame, text="Password:").grid(
            row=1, column=0, sticky="w", padx=5, pady=5)
        self.decrypt_password = tk.StringVar()
        ttk.Entry(extract_frame, textvariable=self.decrypt_password, width=40, show="*").grid(
            row=1, column=1, sticky="w", padx=5, pady=5)

        ttk.Button(extract_frame, text="Decrypt & Extract", command=self._decrypt_and_extract).grid(
            row=2, column=1, pady=10)

        ttk.Label(extract_frame, text="Recovered Message:").grid(
            row=3, column=0, sticky="nw", padx=5, pady=5)
        self.recovered_text = scrolledtext.ScrolledText(
            extract_frame, width=50, height=8, state="disabled")
        self.recovered_text.grid(row=3, column=1, columnspan=2, padx=5, pady=5)

    # ---------------- File pickers ----------------

    def _browse_embed_audio(self):
        file_path = filedialog.askopenfilename(
            title="Select WAV Audio", filetypes=[("WAV Files", "*.wav")])
        if file_path:
            self.embed_audio_path.set(file_path)

    def _browse_encrypted_file(self):
        file_path = filedialog.askopenfilename(
            title="Select Encrypted File",
            filetypes=[("Binary Files", "*.bin"), ("All Files", "*.*")])
        if file_path:
            self.encrypted_path.set(file_path)

    # ---------------- Embed & Encrypt ----------------

    def _embed_and_encrypt(self):
        wav_path = self.embed_audio_path.get()
        if not wav_path or not os.path.isfile(wav_path):
            messagebox.showerror("Error", "Please select a valid WAV file.")
            return

        message = self.message_text.get("1.0", tk.END).rstrip("\n")
        if not message:
            messagebox.showerror("Error", "Please enter a secret message.")
            return

        password = self.embed_password.get()
        confirm = self.embed_password_confirm.get()
        if not password:
            messagebox.showerror("Error", "Please enter a password.")
            return
        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match.")
            return

        temp_path = None
        try:
            # 1) Embed the message into LSBs (length-prefixed, no delimiter)
            params, samples = core.read_wav_samples(wav_path)
            modified_samples = core.embed_message(samples, message.encode("utf-8"))

            temp_fd, temp_path = tempfile.mkstemp(suffix=".wav")
            os.close(temp_fd)
            core.write_wav_samples(temp_path, params, modified_samples)

            # 2) Encrypt the stego WAV with AES-256-GCM (password-derived key)
            with open(temp_path, 'rb') as f:
                plaintext = f.read()
            ciphertext_blob = core.encrypt_bytes(plaintext, password)

            save_path = filedialog.asksaveasfilename(
                defaultextension=".bin",
                filetypes=[("Binary Files", "*.bin")],
                title="Save Encrypted File As")
            if not save_path:
                return

            with open(save_path, 'wb') as out_f:
                out_f.write(ciphertext_blob)

            messagebox.showinfo(
                "Success",
                f"Stego file embedded and encrypted:\n{save_path}\n\n"
                "Keep your password safe — it's the only thing needed "
                "(and the only thing that works) to decrypt this file."
            )
            self.embed_password.set("")
            self.embed_password_confirm.set("")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to embed/encrypt:\n{e}")
        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)

    # ---------------- Decrypt & Extract ----------------

    def _decrypt_and_extract(self):
        enc_path = self.encrypted_path.get()
        if not enc_path or not os.path.isfile(enc_path):
            messagebox.showerror("Error", "Please select a valid encrypted file.")
            return

        password = self.decrypt_password.get()
        if not password:
            messagebox.showerror("Error", "Please enter the password.")
            return

        temp_wav_path = None
        try:
            with open(enc_path, 'rb') as f:
                blob = f.read()

            # 1) Decrypt AES-256-GCM (raises InvalidTag on wrong password/tampering)
            plaintext = core.decrypt_bytes(blob, password)

            temp_fd, temp_wav_path = tempfile.mkstemp(suffix=".wav")
            os.close(temp_fd)
            with open(temp_wav_path, 'wb') as temp_wav:
                temp_wav.write(plaintext)

            # 2) Extract length-prefixed LSB message
            _, samples = core.read_wav_samples(temp_wav_path)
            message_bytes = core.extract_message(samples)
            message = message_bytes.decode("utf-8", errors="replace")

            self.recovered_text.config(state="normal")
            self.recovered_text.delete("1.0", tk.END)
            self.recovered_text.insert(tk.END, message)
            self.recovered_text.config(state="disabled")

            messagebox.showinfo("Success", "Decryption and extraction complete.")
            self.decrypt_password.set("")
        except InvalidTag:
            messagebox.showerror(
                "Error",
                "Decryption failed: wrong password, or the file has been "
                "corrupted/tampered with."
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to decrypt/extract:\n{e}")
        finally:
            if temp_wav_path and os.path.exists(temp_wav_path):
                os.remove(temp_wav_path)


if __name__ == "__main__":
    app = LSBStegoApp()
    app.mainloop()