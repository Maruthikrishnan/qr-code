#!/usr/bin/env python3
"""
qr_qt_app.py
A minimal Qt GUI for generating, previewing and saving QR‑code PNGs.

Run:
    python qr_qt_app.py
"""

# ----------------------------------------------------------------------
# ─── Imports ───────────────────────────────────────────────────────────
# ----------------------------------------------------------------------
import sys
import pathlib
import secrets
from typing import Optional

# ----- Qt (choose one) -------------------------------------------------
# Uncomment the line that matches the binding you installed.
#   pip install PySide6   → use PySide6
#   pip install PyQt5    → use PyQt5
# ----------------------------------------------------------------------
# from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout,
#                                QFormLayout, QLineEdit, QComboBox,
#                                QSpinBox, QPushButton, QLabel,
#                                QFileDialog, QMessageBox)
# from PySide6.QtGui import QPixmap, QIntValidator, QIcon
# from PySide6.QtCore import Qt

from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout,
                             QFormLayout, QLineEdit, QComboBox,
                             QSpinBox, QPushButton, QLabel,
                             QFileDialog, QMessageBox)
from PyQt5.QtGui import QPixmap, QIntValidator, QIcon
from PyQt5.QtCore import Qt
# ----------------------------------------------------------------------

import qrcode
from qrcode.constants import (
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
    ERROR_CORRECT_H,
)

# ----------------------------------------------------------------------
# ─── Helper: QR code generation ----------------------------------------
# ----------------------------------------------------------------------
def generate_qr(
    data: str,
    *,
    version: Optional[int] = None,
    error_correction: str = "M",
    box_size: int = 10,
    border: int = 4,
    fill_color: str = "black",
    back_color: str = "white",
    out_path: pathlib.Path,
) -> pathlib.Path:
    """
    Create a QR‑code PNG and write it to *out_path*.
    Returns the absolute path of the saved file.
    """
    ec_map = {"L": ERROR_CORRECT_L,
              "M": ERROR_CORRECT_M,
              "Q": ERROR_CORRECT_Q,
              "H": ERROR_CORRECT_H}
    if error_correction not in ec_map:
        raise ValueError("error_correction must be one of L, M, Q, H")

    qr = qrcode.QRCode(
        version=version,
        error_correction=ec_map[error_correction],
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color=fill_color, back_color=back_color)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


# ----------------------------------------------------------------------
# ─── Main Window --------------------------------------------------------
# ----------------------------------------------------------------------
class QRGeneratorWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QR Code Generator")
        self.setWindowIcon(QIcon.fromTheme("qrcode"))   # optional, works on many Linux desktops
        self.resize(420, 560)

        # ------------------------------------------------------------------
        # UI layout
        # ------------------------------------------------------------------
        main_layout = QVBoxLayout(self)

        # --- Form for user input -------------------------------------------------
        form = QFormLayout()
        self.txt_data = QLineEdit()
        self.txt_data.setPlaceholderText("e.g. https://example.com")
        form.addRow("Data to encode:", self.txt_data)

        # Optional version (1‑40). Empty → auto.
        self.spn_version = QLineEdit()
        self.spn_version.setValidator(QIntValidator(1, 40, self))
        self.spn_version.setPlaceholderText("auto")
        form.addRow("QR version (1‑40):", self.spn_version)

        # Error‑correction level
        self.cmb_error = QComboBox()
        self.cmb_error.addItems(["L", "M", "Q", "H"])
        self.cmb_error.setCurrentText("M")
        form.addRow("Error‑correction:", self.cmb_error)

        # Box size (pixel per module)
        self.spn_box = QSpinBox()
        self.spn_box.setRange(1, 20)
        self.spn_box.setValue(10)
        form.addRow("Box size (px):", self.spn_box)

        # Border width (modules)
        self.spn_border = QSpinBox()
        self.spn_border.setRange(0, 10)
        self.spn_border.setValue(4)
        form.addRow("Border (modules):", self.spn_border)

        # Colours – we keep it simple with plain text entries (any Pillow colour works)
        self.txt_fill = QLineEdit("black")
        form.addRow("Fill colour:", self.txt_fill)

        self.txt_back = QLineEdit("white")
        form.addRow("Background colour:", self.txt_back)

        # Buttons
        self.btn_generate = QPushButton("Generate QR")
        self.btn_save = QPushButton("Save as PNG")
        self.btn_save.setEnabled(False)   # only after a QR exists
        btn_layout = QVBoxLayout()
        btn_layout.addWidget(self.btn_generate)
        btn_layout.addWidget(self.btn_save)

        # Add the form + buttons to the main layout
        main_layout.addLayout(form)
        main_layout.addLayout(btn_layout)

        # --- Preview area ---------------------------------------------------------
        self.lbl_preview = QLabel(alignment=Qt.AlignCenter)
        self.lbl_preview.setStyleSheet("border: 1px solid #aaa; background:#fff;")
        self.lbl_preview.setFixedSize(300, 300)   # keeps UI tidy
        main_layout.addWidget(QLabel("Preview:", alignment=Qt.AlignCenter))
        main_layout.addWidget(self.lbl_preview, alignment=Qt.AlignCenter)

        # ------------------------------------------------------------------
        # Connections
        # ------------------------------------------------------------------
        self.btn_generate.clicked.connect(self.on_generate)
        self.btn_save.clicked.connect(self.on_save)

        # Keep track of the latest generated file so we can re‑use it for saving
        self._last_png_path: Optional[pathlib.Path] = None

    # ------------------------------------------------------------------
    # Slot: generate QR
    # ------------------------------------------------------------------
    def on_generate(self):
        data = self.txt_data.text().strip()
        if not data:
            QMessageBox.warning(self, "Missing data", "Please enter something to encode.")
            return

        # Optional version
        version_text = self.spn_version.text().strip()
        version = int(version_text) if version_text.isdigit() else None

        # Gather the rest of the options
        error = self.cmb_error.currentText()
        box_size = self.spn_box.value()
        border = self.spn_border.value()
        fill = self.txt_fill.text().strip() or "black"
        back = self.txt_back.text().strip() or "white"

        # Build a temporary file name inside the user's temp folder
        temp_dir = pathlib.Path.cwd() / "temp_qr"
        temp_dir.mkdir(parents=True, exist_ok=True)
        filename = f"qr_{secrets.token_hex(5)}.png"
        out_path = temp_dir / filename

        try:
            generate_qr(
                data,
                version=version,
                error_correction=error,
                box_size=box_size,
                border=border,
                fill_color=fill,
                back_color=back,
                out_path=out_path,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Generation error", f"Failed to create QR code:\n{exc}")
            return

        # Load the PNG into a QPixmap for preview
        pix = QPixmap(str(out_path))
        if pix.isNull():
            QMessageBox.critical(self, "Image error", "Could not load the generated PNG.")
            return

        # Scale the pixmap to fit the preview label while keeping aspect ratio
        preview = pix.scaled(
            self.lbl_preview.width(),
            self.lbl_preview.height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.lbl_preview.setPixmap(preview)

        # Remember the file path for the "Save" button
        self._last_png_path = out_path
        self.btn_save.setEnabled(True)

    # ------------------------------------------------------------------
    # Slot: save PNG
    # ------------------------------------------------------------------
    def on_save(self):
        if not self._last_png_path or not self._last_png_path.is_file():
            QMessageBox.warning(self, "No QR", "Generate a QR code first.")
            return

        # Ask user where to store the PNG
        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Save QR Code",
            "qr_code.png",
            "PNG Image (*.png);;All Files (*)"
        )
        if not dest:
            # user cancelled
            return

        try:
            # Copy the temporary PNG to the user‑chosen location
            pathlib.Path(dest).write_bytes(self._last_png_path.read_bytes())
            QMessageBox.information(self, "Saved", f"QR code saved to:\n{dest}")
        except Exception as exc:
            QMessageBox.critical(self, "Save error", f"Could not write file:\n{exc}")


# ----------------------------------------------------------------------
# ─── Entry point -------------------------------------------------------
# ----------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    window = QRGeneratorWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()