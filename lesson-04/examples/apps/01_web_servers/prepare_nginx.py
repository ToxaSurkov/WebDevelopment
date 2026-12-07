"""Создать полный nginx.conf с абсолютными путями для Windows/macOS/Linux."""
import argparse
import shutil
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--nginx-dir', required=True, type=Path, help='Каталог с conf/mime.types')
parser.add_argument('--runtime-dir', type=Path, default=Path(sys.prefix) / 'var' / 'webdev-lesson04-nginx')
args = parser.parse_args()
here = Path(__file__).resolve().parent
root = here / 'frontend' / 'dist'
mime = args.nginx_dir.resolve() / 'conf' / 'mime.types'
if not (root / 'index.html').is_file():
    parser.error('Сначала выполните npm ci и npm run build в frontend')
if not mime.is_file():
    parser.error('Не найден conf/mime.types в --nginx-dir')
runtime = args.runtime_dir.resolve()
if not str(runtime).isascii() or not str(mime).isascii():
    parser.error('Для Windows NGINX укажите ASCII-пути в --runtime-dir и --nginx-dir')
runtime.mkdir(parents=True, exist_ok=True)
(runtime / 'temp').mkdir(exist_ok=True)
# Windows NGINX использует системную кодировку аргументов: выносим файлы из кириллического пути.
shutil.copytree(root, runtime / 'dist', dirs_exist_ok=True)
root = runtime / 'dist'
logs = runtime / 'logs'
logs.mkdir(exist_ok=True)
config = (here / 'nginx.conf.template').read_text(encoding='utf-8')
for token, path in [('DIST', root), ('MIME', mime), ('LOGS', logs)]:
    config = config.replace('@' + token + '@', path.as_posix())
target = runtime / 'nginx.conf'
target.write_text(config, encoding='utf-8')
print(target)
