"""Установить portable NGINX для Windows внутрь активной conda-среды."""
import hashlib
import io
import os
from pathlib import Path
import sys
from urllib.request import urlopen
from zipfile import ZipFile

VERSION = '1.28.0'
SHA256 = 'db8c7a529f84c819702bd1c50926b27d961a48b4f72fc7c46b30314fc2bbfd7c'

def main():
    if sys.platform != 'win32':
        raise SystemExit('Этот установщик для Windows. В Linux/macOS установите NGINX средствами своей ОС.')
    prefix = Path(sys.prefix).resolve()
    active = os.environ.get('CONDA_PREFIX')
    if not active or Path(active).resolve() != prefix:
        raise SystemExit('Сначала conda activate webdevelopment-lesson4, затем запустите python install_nginx.py')
    root = prefix / 'Library' / 'opt'
    target = root / ('nginx-' + VERSION)
    if (target / 'nginx.exe').is_file():
        print('NGINX уже установлен:', target)
        return
    url = f'https://nginx.org/download/nginx-{VERSION}.zip'
    print('Скачивание', url)
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise SystemExit('SHA256 не совпал; архив не будет распакован')
    root.mkdir(parents=True, exist_ok=True)
    with ZipFile(io.BytesIO(data)) as archive:
        for member in archive.infolist():
            resolved = (root / member.filename).resolve()
            if not resolved.is_relative_to(target):
                raise SystemExit('Недопустимый путь в архиве')
        archive.extractall(root)
    print('NGINX установлен:', target)

if __name__ == '__main__':
    main()
