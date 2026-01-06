import speech_recognition as sr
import pyttsx3
import json
import base64
import qrcode
import os
from datetime import datetime
import secrets

# Initialize recognizer and text-to-speech engine
recognizer = sr.Recognizer()
tts_engine = pyttsx3.init()


class RemoteCaesarCipher:
    def __init__(self):
        self.messages_file = "encrypted_messages.json"
        self.ensure_message_file()

    def ensure_message_file(self):
        if not os.path.exists(self.messages_file):
            with open(self.messages_file, 'w') as f:
                json.dump([], f)

    def speak(self, text):
        print(f"TTS >> {text}")
        tts_engine.say(text)
        tts_engine.runAndWait()

    def get_voice_input(self):
        with sr.Microphone() as source:
            self.speak("Please speak your message now.")
            recognizer.adjust_for_ambient_noise(source)
            try:
                audio = recognizer.listen(source, timeout=10)
                text = recognizer.recognize_google(audio)
                print(f"Recognized >> {text}")
                return text
            except sr.WaitTimeoutError:
                self.speak("No speech detected in time.")
            except sr.UnknownValueError:
                self.speak("Sorry, I could not understand your voice.")
            except sr.RequestError:
                self.speak("Speech recognition service is unavailable.")
        return None

    def caesar_encrypt(self, text, shift):
        result = ""
        for char in text:
            if char.isalpha():
                offset = 65 if char.isupper() else 97
                result += chr((ord(char) - offset + shift) % 26 + offset)
            else:
                result += char
        return result

    def caesar_decrypt(self, text, shift):
        return self.caesar_encrypt(text, -shift)

    def generate_message_id(self):
        return secrets.token_hex(8)

    def create_shareable_package(self, encrypted_text, shift, message_id, original_text=None):
        package = {
            "message_id": message_id,
            "encrypted_text": encrypted_text,
            "shift": shift,
            "timestamp": datetime.now().isoformat(),
            "original_text": original_text if original_text else "Hidden"
        }
        return package

    def save_message_to_file(self, package):
        try:
            with open(self.messages_file, 'r') as f:
                messages = json.load(f)
            messages.append(package)
            with open(self.messages_file, 'w') as f:
                json.dump(messages, f, indent=2)
            print(f"Message saved to {self.messages_file}")
            return True
        except Exception as e:
            print(f"Error saving message: {e}")
            return False

    def create_qr_code(self, package):
        try:
            qr_data = {
                "id": package["message_id"],
                "msg": package["encrypted_text"],
                "key": package["shift"]
            }
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(json.dumps(qr_data))
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            filename = f"message_{package['message_id']}_qr.png"
            img.save(filename)
            print(f"QR code saved as {filename}")
            return filename
        except Exception as e:
            print(f"Error creating QR code: {e}")
            return None

    def create_shareable_text(self, package):
        return f"""
🔐 ENCRYPTED MESSAGE 🔐
Message ID: {package['message_id']}
Encrypted Text: {package['encrypted_text']}
Shift Key: {package['shift']}
Timestamp: {package['timestamp']}

📱 TO DECRYPT:
1. Run the Caesar cipher program
2. Choose option 3 (Decrypt received message)
3. Enter the encrypted text and shift key above
        """

    def export_for_sharing(self, package):
        message_id = package['message_id']
        shareable_text = self.create_shareable_text(package)
        text_filename = f"share_{message_id}.txt"
        with open(text_filename, 'w') as f:
            f.write(shareable_text)
        qr_filename = self.create_qr_code(package)
        json_filename = f"message_{message_id}.json"
        with open(json_filename, 'w') as f:
            json.dump(package, f, indent=2)
        return {
            'text_file': text_filename,
            'qr_file': qr_filename,
            'json_file': json_filename
        }

    def load_message_from_file(self, message_id):
        try:
            with open(self.messages_file, 'r') as f:
                messages = json.load(f)
            for msg in messages:
                if msg['message_id'] == message_id:
                    return msg
            return None
        except Exception as e:
            print(f"Error loading message: {e}")
            return None

    def list_saved_messages(self):
        try:
            with open(self.messages_file, 'r') as f:
                messages = json.load(f)
            if not messages:
                print("No saved messages found.")
                return []
            print("\n📋 SAVED MESSAGES:")
            for i, msg in enumerate(messages, 1):
                print(f"{i}. ID: {msg['message_id']} | Time: {msg['timestamp'][:19]}")
                print(f"   Encrypted: {msg['encrypted_text'][:50]}...")
            return messages
        except Exception as e:
            print(f"Error listing messages: {e}")
            return []

    def encrypt_and_share_mode(self):
        try:
            shift = int(input("Enter Caesar cipher shift (1-25): "))
            if not (1 <= shift <= 25):
                self.speak("Invalid shift. It should be between 1 and 25.")
                return
            message = self.get_voice_input()
            if not message:
                self.speak("No valid input received. Exiting.")
                return
            message_id = self.generate_message_id()
            encrypted = self.caesar_encrypt(message, shift)
            self.speak("Message encrypted successfully!")
            package = self.create_shareable_package(encrypted, shift, message_id, message)
            self.save_message_to_file(package)
            files = self.export_for_sharing(package)
            print(f"\n✅ MESSAGE ENCRYPTED AND READY TO SHARE!")
            print(f"Message ID: {message_id}")
            print(f"Encrypted Text: {encrypted}")
            print(f"\n📤 SHARING OPTIONS CREATED:")
            print(f"1. Text file: {files['text_file']}")
            print(f"2. QR code: {files['qr_file']}")
            print(f"3. JSON file: {files['json_file']}")
            self.speak(f"Your message has been encrypted with ID {message_id}.")
        except Exception as e:
            self.speak(f"An error occurred: {str(e)}")

    def decrypt_received_mode(self):
        try:
            print("\n🔓 DECRYPT RECEIVED MESSAGE")
            print("1. Enter encrypted text and shift manually")
            print("2. Load from saved message ID")
            print("3. Import from JSON file")
            choice = input("Choose option (1-3): ")
            if choice == "1":
                encrypted_text = input("Enter encrypted text: ")
                shift = int(input("Enter shift key (1-25): "))
                decrypted = self.caesar_decrypt(encrypted_text, shift)
                print(f"\n✅ DECRYPTED MESSAGE: {decrypted}")
                self.speak(f"Decrypted message is: {decrypted}")
            elif choice == "2":
                self.list_saved_messages()
                message_id = input("Enter message ID: ")
                package = self.load_message_from_file(message_id)
                if package:
                    decrypted = self.caesar_decrypt(package['encrypted_text'], package['shift'])
                    print(f"\n✅ DECRYPTED MESSAGE: {decrypted}")
                    self.speak(f"Decrypted message is: {decrypted}")
                else:
                    print("Message not found!")
            elif choice == "3":
                filename = input("Enter JSON filename: ")
                try:
                    with open(filename, 'r') as f:
                        package = json.load(f)
                    decrypted = self.caesar_decrypt(package['encrypted_text'], package['shift'])
                    print(f"\n✅ DECRYPTED MESSAGE: {decrypted}")
                    self.speak(f"Decrypted message is: {decrypted}")
                except FileNotFoundError:
                    print("File not found!")
                except json.JSONDecodeError:
                    print("Invalid JSON file!")
        except Exception as e:
            self.speak(f"An error occurred: {str(e)}")

    def simple_encrypt_decrypt_mode(self):
        try:
            shift = int(input("Enter Caesar cipher shift (1-25): "))
            if not (1 <= shift <= 25):
                self.speak("Invalid shift. It should be between 1 and 25.")
                return
            message = self.get_voice_input()
            if not message:
                self.speak("No valid input received. Exiting.")
                return
            encrypted = self.caesar_encrypt(message, shift)
            self.speak(f"Encrypted message is: {encrypted}")
            decrypted = self.caesar_decrypt(encrypted, shift)
            self.speak(f"Decrypted message is: {decrypted}")
        except Exception as e:
            self.speak(f"An error occurred: {str(e)}")

    def main_menu(self):
        while True:
            print("\n" + "=" * 50)
            print("🔐 REMOTE CAESAR CIPHER SYSTEM 🔐")
            print("=" * 50)
            print("1. Simple Encrypt/Decrypt (Local)")
            print("2. Encrypt & Create Shareable Message")
            print("3. Decrypt Received Message")
            print("4. List Saved Messages")
            print("5. Exit")
            choice = input("\nChoose option (1-5): ")
            if choice == "1":
                self.simple_encrypt_decrypt_mode()
            elif choice == "2":
                self.encrypt_and_share_mode()
            elif choice == "3":
                self.decrypt_received_mode()
            elif choice == "4":
                self.list_saved_messages()
            elif choice == "5":
                print("Goodbye!")
                break
            else:
                print("Invalid option. Please try again.")


def main():
    cipher_system = RemoteCaesarCipher()
    cipher_system.main_menu()


if __name__ == "__main__":
    main()
