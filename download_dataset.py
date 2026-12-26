from pathlib import Path
from urllib.request import urlretrieve
import zipfile

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "dataset"

URL = (
    "https://d2ufls9ug2ki79.cloudfront.net/uploaded/"
    "1797832421911-twiggy_genie_v1.zip"
)

DATA_DIR.mkdir(exist_ok=True)

required = ["restaurants.json", "dishes.json", "intents.json"]

if all(len(list(DATA_DIR.rglob(name))) == 1 for name in required):
    print("Dataset already available.")
else:
    archive = ROOT / "twiggy_dataset.zip"

    print("Downloading official dataset...")
    urlretrieve(URL, archive)

    with zipfile.ZipFile(archive) as z:
        z.extractall(DATA_DIR)

    archive.unlink()

    for name in required:
        if len(list(DATA_DIR.rglob(name))) != 1:
            raise RuntimeError(f"Missing or duplicate file: {name}")

    print("Dataset downloaded successfully.")