# main.py
import sys
import os
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QListWidget,
    QMessageBox,
    QListWidgetItem,
    QComboBox,
)
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtCore import QSize

# Import our custom modules
from config import PACK_FORMATS
import settings
from core import PaintingManager


class PaintingDeployerUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Minecraft Custom Painting Deployer")
        self.resize(650, 700)

        self.manager = None
        self.recent_worlds = settings.load_recent_worlds()

        self.setup_ui()

        # Auto-load last world
        if self.recent_worlds:
            self.set_world(self.recent_worlds[0])

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # --- 1. World Selection ---
        layout.addWidget(QLabel("<b>1. Select or Choose a Recent Minecraft World:</b>"))
        save_layout = QHBoxLayout()
        self.save_combo = QComboBox()
        self.update_combo_ui()
        self.save_combo.activated.connect(self.on_recent_selected)

        self.btn_browse_save = QPushButton("Browse New...")
        self.btn_browse_save.clicked.connect(self.browse_save)

        save_layout.addWidget(self.save_combo, stretch=1)
        save_layout.addWidget(self.btn_browse_save)
        layout.addLayout(save_layout)

        layout.addWidget(QLabel("-" * 80))

        # --- Container for UI ---
        self.ui_container = QWidget()
        self.ui_layout = QVBoxLayout(self.ui_container)
        layout.addWidget(self.ui_container)
        self.ui_container.setEnabled(False)

        # --- Version Selection ---
        version_layout = QHBoxLayout()
        version_layout.addWidget(QLabel("Target Minecraft Version:"))
        self.version_combo = QComboBox()
        for version, format_num in reversed(PACK_FORMATS.items()):
            self.version_combo.addItem(
                f"{version} (Format: {format_num})", userData=format_num
            )
        version_layout.addWidget(self.version_combo, stretch=1)
        self.ui_layout.addLayout(version_layout)

        # --- Existing Paintings ---
        self.ui_layout.addWidget(QLabel("<b>Existing Paintings in this World:</b>"))
        self.painting_list = QListWidget()
        self.painting_list.setIconSize(QSize(64, 64))
        self.ui_layout.addWidget(self.painting_list)

        # --- New Painting Inputs ---
        self.ui_layout.addWidget(QLabel("<b>Add New Painting:</b>"))

        img_layout = QHBoxLayout()
        self.img_input = QLineEdit()
        self.img_input.setReadOnly(True)
        self.btn_browse_img = QPushButton("Select Image")
        self.btn_browse_img.clicked.connect(self.browse_image)
        img_layout.addWidget(self.img_input)
        img_layout.addWidget(self.btn_browse_img)
        self.ui_layout.addLayout(img_layout)

        title_layout = QHBoxLayout()
        title_layout.addWidget(QLabel("Painting Title:"))
        self.title_input = QLineEdit()
        title_layout.addWidget(self.title_input)
        self.ui_layout.addLayout(title_layout)

        author_layout = QHBoxLayout()
        author_layout.addWidget(QLabel("Author:"))
        self.author_input = QLineEdit()
        author_layout.addWidget(self.author_input)
        self.ui_layout.addLayout(author_layout)

        dim_layout = QHBoxLayout()
        dim_layout.addWidget(QLabel("Dimensions (Blocks W x H):"))
        self.width_input = QLineEdit("2")
        self.height_input = QLineEdit("2")
        dim_layout.addWidget(self.width_input)
        dim_layout.addWidget(QLabel("x"))
        dim_layout.addWidget(self.height_input)
        self.ui_layout.addLayout(dim_layout)

        # --- Action Button ---
        self.btn_add = QPushButton("Process, Add, & Deploy to World")
        self.btn_add.setStyleSheet(
            "background-color: #2e7d32; color: white; font-weight: bold; padding: 10px;"
        )
        self.btn_add.clicked.connect(self.process_and_deploy)
        self.ui_layout.addWidget(self.btn_add)

    # --- UI Logic ---
    def update_combo_ui(self):
        self.save_combo.blockSignals(True)
        self.save_combo.clear()
        if self.recent_worlds:
            self.save_combo.addItems(self.recent_worlds)
        else:
            self.save_combo.addItem("No recent worlds...")
        self.save_combo.blockSignals(False)

    def on_recent_selected(self, index):
        if self.recent_worlds and index < len(self.recent_worlds):
            self.set_world(self.recent_worlds[index])

    def browse_save(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Minecraft Save Folder")
        if folder:
            self.set_world(folder)

    def set_world(self, folder):
        self.manager = PaintingManager(folder)

        if not self.manager.is_valid_world():
            QMessageBox.warning(self, "Invalid Folder", "Could not find 'level.dat'.")
            if folder in self.recent_worlds:
                self.recent_worlds.remove(folder)
                settings.save_recent_worlds(self.recent_worlds)
                self.update_combo_ui()
            return

        # Update History
        if folder in self.recent_worlds:
            self.recent_worlds.remove(folder)
        self.recent_worlds.insert(0, folder)
        self.recent_worlds = self.recent_worlds[:5]
        settings.save_recent_worlds(self.recent_worlds)
        self.update_combo_ui()
        self.save_combo.setCurrentIndex(0)

        self.check_and_init_world()

    def check_and_init_world(self):
        assert self.manager is not None, "self.manager is None"
        if not self.manager.is_initialized():
            reply = QMessageBox.question(
                self,
                "Init Required",
                "Initialize cache structure for custom paintings?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.manager.initialize()
            else:
                self.ui_container.setEnabled(False)
                return

        self.ui_container.setEnabled(True)
        self.refresh_painting_list()

    def refresh_painting_list(self):
        assert self.manager is not None, "self.manager is None"
        self.painting_list.clear()
        metadata = self.manager.load_metadata()

        for name, data in metadata.items():
            display_title = data.get("title", name)
            display_author = data.get("author", "Unknown")

            item = QListWidgetItem(
                f'"{display_title}" by {display_author} ({data["width"]}x{data["height"]})'
            )

            img_path = self.manager.get_cached_image_path(name)
            if os.path.exists(img_path):
                item.setIcon(QIcon(QPixmap(img_path)))

            self.painting_list.addItem(item)

    def browse_image(self):
        file, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.webp)"
        )
        if file:
            self.img_input.setText(file)
            base_name = os.path.splitext(os.path.basename(file))[0]
            self.title_input.setText(base_name.replace("_", " ").title())

    def process_and_deploy(self):
        img_path = self.img_input.text()
        raw_title = self.title_input.text().strip()
        raw_author = self.author_input.text().strip() or "Unknown"

        if not img_path or not raw_title:
            QMessageBox.warning(
                self, "Error", "Please select an image and provide a Title."
            )
            return

        width = int(self.width_input.text() or "1")
        height = int(self.height_input.text() or "1")
        selected_format = self.version_combo.currentData()

        try:
            assert self.manager is not None, "self.manager is None"
            self.manager.process_and_deploy(
                img_path, raw_title, raw_author, width, height, selected_format
            )
            QMessageBox.information(self, "Success", f'"{raw_title}" added and packed!')
            self.img_input.clear()
            self.title_input.clear()
            self.refresh_painting_list()
        except Exception as e:
            QMessageBox.critical(self, "Deployment Error", str(e))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PaintingDeployerUI()
    window.show()
    sys.exit(app.exec())
