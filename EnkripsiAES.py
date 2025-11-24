from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QLabel,
    QStackedWidget, QFileDialog, QTextEdit, QMessageBox, QLineEdit,
    QHBoxLayout, QFrame, QListWidget, QListWidgetItem, QProgressBar, QPlainTextEdit
)
from PyQt5.QtGui import QIcon, QPalette, QColor
from PyQt5.QtCore import Qt
import sys, os, secrets, re, hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding, hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

class Sidebar(QWidget):
    def __init__(self, main_widget):
        super().__init__()
        self.main_widget = main_widget
        self.buttons = []
        self.active_index = 0

        layout = QVBoxLayout()

        self.button_data = [
            ("Upload", "📄", "Upload File"),
            ("Encrypt", "🔐", "Encrypt File"),
            ("Decrypt", "🔓", "Decrypt File")
        ]

        for index, (text, emoji, tooltip) in enumerate(self.button_data):
            btn = QPushButton(f"{emoji}  {text}")
            btn.setToolTip(tooltip)
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.clicked.connect(lambda _, i=index: self.switch_page(i))
            self.buttons.append(btn)
            layout.addWidget(btn)

        self.update_button_styles()

        layout.addStretch()

        frame = QFrame()
        frame.setLayout(layout)
        frame.setFrameShape(QFrame.StyledPanel)
        frame.setStyleSheet("background-color: #b2ebf2; border-radius: 10px; padding: 10px;")

        outer_layout = QVBoxLayout()
        outer_layout.addWidget(frame)
        self.setLayout(outer_layout)

    def switch_page(self, index):
        self.main_widget.setCurrentIndex(index)
        self.active_index = index
        self.update_button_styles()

    def update_button_styles(self):
        for i, btn in enumerate(self.buttons):
            if i == self.active_index:
                btn.setStyleSheet("""
                    QPushButton {
                        padding: 12px;
                        font-weight: bold;
                        font-size: 13pt;
                        border-radius: 8px;
                        background-color: #0288d1;
                        color: white;
                        border-left: 5px solid #01579b;
                        text-align: left;
                    }
                """)
                btn.setChecked(True)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        padding: 12px;
                        font-weight: bold;
                        font-size: 13pt;
                        border-radius: 8px;
                        background-color: #e0f7fa;
                        color: black;
                        border-left: none;
                        text-align: left;
                    }
                """)
                btn.setChecked(False)

class UploadPage(QWidget):
    def __init__(self, main_widget):
        super().__init__()
        self.main_widget = main_widget
        self.file_path = None

        self.setAcceptDrops(True)

        layout = QVBoxLayout()

        self.label = QLabel("\U0001F4C2 Upload a file to begin:\n\n(Drag & Drop your file here)")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("border: 2px dashed #2196f3; padding: 40px; background-color: #e3f2fd;")
        layout.addWidget(self.label)

        self.select_button = QPushButton("Select File")
        self.select_button.setIcon(QIcon.fromTheme("document-open"))
        self.select_button.setStyleSheet("padding: 10px; font-size: 11pt; background-color: #dcedc8; border-radius: 6px;")
        self.select_button.clicked.connect(self.select_file)
        layout.addWidget(self.select_button)

        self.setLayout(layout)

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File")
        if file_path:
            self.process_file(file_path)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.label.setText("📂 Drop the file here...")
            self.label.setStyleSheet("border: 2px dashed #64b5f6; padding: 40px; background-color: #fffde7;")

    def dragLeaveEvent(self, event):
        self.reset_label()

    def dropEvent(self, event):
        self.reset_label()
        if event.mimeData().hasUrls():
            file_path = event.mimeData().urls()[0].toLocalFile()
            if os.path.isfile(file_path):
                self.process_file(file_path)

    def reset_label(self):
        self.label.setText("\U0001F4C2 Upload a file to begin:\n\n(Drag & Drop your file here)")
        self.label.setStyleSheet("border: 2px dashed #2196f3; padding: 40px; background-color: #e3f2fd;")

    def process_file(self, file_path):
        self.file_path = file_path
        self.label.setText(f"\u2705 File Selected:\n{file_path}")
        self.label.setStyleSheet("border: 2px dashed #43a047; padding: 40px; background-color: #f1f8e9;")

        self.main_widget.widget(1).file_path = file_path
        self.main_widget.widget(2).file_path = file_path

class EncryptPage(QWidget):
    def __init__(self, main_widget):
        super().__init__()
        self.main_widget = main_widget
        self.file_path = None

        layout = QVBoxLayout()

        self.label = QLabel("\U0001F510 Encrypt Page")
        layout.addWidget(self.label)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.textChanged.connect(self.check_password_strength)
        layout.addWidget(self.password_input)

        self.strength_bar = QProgressBar()
        self.strength_bar.setRange(0, 100)
        self.strength_bar.setTextVisible(True)
        self.strength_bar.setFormat("Strength: %p%")
        layout.addWidget(self.strength_bar)

        self.encrypt_button = QPushButton("Encrypt File")
        self.encrypt_button.setIcon(QIcon.fromTheme("document-encrypt"))
        self.encrypt_button.setStyleSheet("padding: 10px; font-size: 11pt; background-color: #ffe082; border-radius: 6px;")
        self.encrypt_button.clicked.connect(self.encrypt_file)
        layout.addWidget(self.encrypt_button)

        self.hash_label = QLabel("SHA-256 Hash:")
        layout.addWidget(self.hash_label)

        self.hash_display = QPlainTextEdit()
        self.hash_display.setReadOnly(True)
        self.hash_display.setMaximumHeight(50)
        layout.addWidget(self.hash_display)

        self.setLayout(layout)

    def check_password_strength(self, password):
        score = 0
        length = len(password)

        if length >= 8:
            score += 20
        if re.search(r'[A-Z]', password):
            score += 20
        if re.search(r'[a-z]', password):
            score += 20
        if re.search(r'\d', password):
            score += 20
        if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            score += 20

        self.strength_bar.setValue(score)

        if score < 40:
            self.strength_bar.setStyleSheet("QProgressBar::chunk { background-color: red; }")
        elif score < 80:
            self.strength_bar.setStyleSheet("QProgressBar::chunk { background-color: orange; }")
        else:
            self.strength_bar.setStyleSheet("QProgressBar::chunk { background-color: green; }")

    def encrypt_file(self):
        if not self.file_path:
            QMessageBox.warning(self, "Error", "No file selected.")
            return
        password = self.password_input.text()
        if not password:
            QMessageBox.warning(self, "Error", "Enter a password.")
            return

        salt = secrets.token_bytes(16)
        key = self.derive_key(password.encode(), salt)
        iv = secrets.token_bytes(16)

        with open(self.file_path, 'rb') as f:
            data = f.read()

        original_hash = hashlib.sha256(data).digest()

        padder = padding.PKCS7(algorithms.AES.block_size).padder()
        padded_data = padder.update(data) + padder.finalize()
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(padded_data) + encryptor.finalize()

        encrypted_path = self.file_path + ".enc"
        with open(encrypted_path, 'wb') as f:
            f.write(salt + iv + original_hash + encrypted)

        QMessageBox.information(self, "Encrypted", f"File encrypted: {encrypted_path}")
        self.file_path = encrypted_path
        self.main_widget.widget(2).file_path = encrypted_path

        self.hash_display.setPlainText(original_hash.hex())

    def derive_key(self, password, salt):
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        return kdf.derive(password)

class DecryptPage(QWidget):
    def __init__(self, main_widget):
        super().__init__()
        self.main_widget = main_widget
        self.file_path = None

        layout = QVBoxLayout()

        self.label = QLabel("\U0001F513 Decrypt Page")
        layout.addWidget(self.label)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)

        self.decrypt_button = QPushButton("Decrypt File")
        self.decrypt_button.setIcon(QIcon.fromTheme("document-decrypt"))
        self.decrypt_button.setStyleSheet("padding: 10px; font-size: 11pt; background-color: #ffccbc; border-radius: 6px;")
        self.decrypt_button.clicked.connect(self.decrypt_file)
        layout.addWidget(self.decrypt_button)

        self.hash_label = QLabel("SHA-256 Hash:")
        layout.addWidget(self.hash_label)

        self.hash_display = QPlainTextEdit()
        self.hash_display.setReadOnly(True)
        self.hash_display.setMaximumHeight(50)
        layout.addWidget(self.hash_display)

        self.check_label = QLabel("")
        layout.addWidget(self.check_label)

        self.setLayout(layout)

    def decrypt_file(self):
        if not self.file_path:
            QMessageBox.warning(self, "Error", "No file selected.")
            return
        password = self.password_input.text()
        if not password:
            QMessageBox.warning(self, "Error", "Enter a password.")
            return

        with open(self.file_path, 'rb') as f:
            file_data = f.read()

        salt, iv, stored_hash, enc = file_data[:16], file_data[16:32], file_data[32:64], file_data[64:]
        key = self.derive_key(password.encode(), salt)

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(enc) + decryptor.finalize()

        unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
        data = unpadder.update(padded_data) + unpadder.finalize()

        new_hash = hashlib.sha256(data).digest()
        self.hash_display.setPlainText(new_hash.hex())

        if new_hash == stored_hash:
            self.check_label.setText("✅ Hash cocok, file valid.")
            self.check_label.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.check_label.setText("❌ Hash tidak cocok!")
            self.check_label.setStyleSheet("color: red; font-weight: bold;")
            return

        out_path = self.file_path.replace(".enc", "_decrypted")
        with open(out_path, 'wb') as f:
            f.write(data)
        QMessageBox.information(self, "Decrypted", f"File decrypted and verified: {out_path}")

    def derive_key(self, password, salt):
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        return kdf.derive(password)

class MainApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AES File Encryption System")
        self.setGeometry(300, 200, 600, 400)

        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#f0f8ff"))
        self.setPalette(palette)

        self.stacked_widget = QStackedWidget()
        self.upload_page = UploadPage(self.stacked_widget)
        self.encrypt_page = EncryptPage(self.stacked_widget)
        self.decrypt_page = DecryptPage(self.stacked_widget)

        self.stacked_widget.addWidget(self.upload_page)
        self.stacked_widget.addWidget(self.encrypt_page)
        self.stacked_widget.addWidget(self.decrypt_page)

        main_layout = QHBoxLayout()
        sidebar = Sidebar(self.stacked_widget)

        content_layout = QVBoxLayout()
        header = QLabel("\U0001F4BB AES File Encryptor Dashboard")
        header.setStyleSheet("font-size: 18pt; font-weight: bold;")
        header.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(header)
        content_layout.addWidget(self.stacked_widget)

        main_layout.addWidget(sidebar)
        main_layout.addLayout(content_layout)
        self.setLayout(main_layout)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon.fromTheme("security-high"))
    window = MainApp()
    window.show()
    sys.exit(app.exec_())