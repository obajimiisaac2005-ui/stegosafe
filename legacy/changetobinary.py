from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes
import binascii

def text_to_binary(text):
    return ''.join(format(ord(char), '08b') for char in text)

def binary_to_text(binary_str):
    chars = [binary_str[i:i+8] for i in range(0, len(binary_str), 8)]
    return ''.join(chr(int(char, 2)) for char in chars)

def aes_encrypt(plaintext, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_data = pad(plaintext.encode('utf-8'), AES.block_size)
    ciphertext = cipher.encrypt(padded_data)
    return ciphertext

def ciphertext_to_binary(ciphertext):
    return ''.join(format(byte, '08b') for byte in ciphertext)

def main():
    text = "Steganography is the process of hiding messages in such a way that no one, apart from the sender and  recipient, knows about the existence of the message. Steganography works by replacing bits of useless or unused data in regular computer files (such as graphics, sound, text, HTML, or even floppy disks ) with bits of different, invisible information. The information to be hidden can be plain text, cipher text, or even images. In audio Steganography system, secret messages are embedded in digital sound. The secret message is embedded by slightly altering the binary sequence of a sound file. Existing audio Steganography software can embed messages in WAV, AU, and even MP3 sound files. Embedding secret messages in digital sound is usually a more difficult process than embedding messages in other media, such as digital images."
    print("Original text:", text)

    text_binary = text_to_binary(text)
    print("\nText to binary:")
    print(text_binary)

    # Generate random 16-byte AES key and IV
    key = get_random_bytes(16)
    iv = get_random_bytes(16)
    print(f"\nRandom AES key (hex): {binascii.hexlify(key).decode()}")
    print(f"Random AES IV (hex): {binascii.hexlify(iv).decode()}")

    ciphertext = aes_encrypt(text, key, iv)
    print("\nCiphertext (hex):")
    print(binascii.hexlify(ciphertext).decode())

    ciphertext_binary = ciphertext_to_binary(ciphertext)
    print("\nCiphertext to binary:")
    print(ciphertext_binary)

    cipher = AES.new(key, AES.MODE_CBC, iv)
    decrypted_padded = cipher.decrypt(ciphertext)
    decrypted = unpad(decrypted_padded, AES.block_size).decode('utf-8')
    print("\nDecrypted text:")
    print(decrypted)

if __name__ == '__main__': 
    main()
