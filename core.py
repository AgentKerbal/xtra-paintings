# core.py
import os
import json
import re
import shutil
import zipfile
import subprocess
from config import NAMESPACE, CACHE_DIR_NAME, META_FILE


class PaintingManager:
    def __init__(self, world_path):
        self.world_path = world_path
        self.cache_path = os.path.join(world_path, CACHE_DIR_NAME)
        self.meta_path = os.path.join(self.cache_path, META_FILE)
        self.metadata = {}

    def is_valid_world(self):
        return os.path.exists(os.path.join(self.world_path, "level.dat"))

    def is_initialized(self):
        return os.path.exists(self.cache_path)

    def initialize(self):
        os.makedirs(self.cache_path, exist_ok=True)
        with open(self.meta_path, "w") as f:
            json.dump({}, f)

    def load_metadata(self):
        if os.path.exists(self.meta_path):
            with open(self.meta_path, "r") as f:
                self.metadata = json.load(f)
        return self.metadata

    def get_cached_image_path(self, clean_name):
        return os.path.join(self.cache_path, f"{clean_name}.png")

    @staticmethod
    def sanitize_name(name):
        name = name.lower().strip()
        name = re.sub(r"[^a-z0-9_]", "_", name)
        name = re.sub(r"_+", "_", name)
        return name

    def process_and_deploy(
        self, img_path, raw_title, raw_author, width, height, pack_format
    ):
        clean_name = self.sanitize_name(raw_title)
        dest_png = self.get_cached_image_path(clean_name)

        # 1. Run ImageMagick
        subprocess.run(["magick", img_path, dest_png], check=True)

        # 2. Update Metadata
        self.load_metadata()
        self.metadata[clean_name] = {
            "width": width,
            "height": height,
            "title": raw_title,
            "author": raw_author,
        }
        with open(self.meta_path, "w") as f:
            json.dump(self.metadata, f, indent=4)

        # 3. Build Zip in Memory
        temp_zip_path = os.path.join(self.world_path, "temp_pack.zip")
        try:
            with zipfile.ZipFile(temp_zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                # Meta & Tags
                mcmeta = {
                    "pack": {
                        "description": "XTP Custom Paintings",
                        "pack_format": pack_format,
                    }
                }
                zf.writestr("pack.mcmeta", json.dumps(mcmeta, indent=4))
                placeable_data = {
                    "values": [f"{NAMESPACE}:{name}" for name in self.metadata.keys()]
                }
                zf.writestr(
                    "data/minecraft/tags/painting_variant/placeable.json",
                    json.dumps(placeable_data, indent=4),
                )

                # Individual Paintings
                for name, data in self.metadata.items():
                    variant_json = {
                        "asset_id": f"{NAMESPACE}:{name}",
                        "width": data["width"],
                        "height": data["height"],
                        "title": data.get("title", name),
                        "author": data.get("author", "Unknown"),
                    }
                    zf.writestr(
                        f"data/{NAMESPACE}/painting_variant/{name}.json",
                        json.dumps(variant_json, indent=4),
                    )

                    cached_png = os.path.join(self.cache_path, f"{name}.png")
                    if os.path.exists(cached_png):
                        zf.write(
                            cached_png,
                            f"assets/{NAMESPACE}/textures/painting/{name}.png",
                        )

            # 4. Copy to Datapacks & World Root
            dp_dir = os.path.join(self.world_path, "datapacks")
            os.makedirs(dp_dir, exist_ok=True)
            shutil.copy2(
                temp_zip_path, os.path.join(dp_dir, f"{NAMESPACE}_paintings.zip")
            )
            shutil.move(temp_zip_path, os.path.join(self.world_path, "resources.zip"))

        finally:
            if os.path.exists(temp_zip_path):
                os.remove(temp_zip_path)
