"""API объявлены раньше mount('/'), поэтому StaticFiles не перехватывает их."""
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from catalog import app

DIST = Path(__file__).resolve().parents[1] / 'frontend' / 'dist'

class SPAFiles(StaticFiles):
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            # Только навигация SPA: отсутствующие JS/CSS и API должны вернуть 404.
            relative = Path(path).as_posix().lstrip('/')
            if error.status_code == 404 and not relative.startswith(('api/', 'assets/')) and '.' not in relative.rsplit('/', 1)[-1]:
                return await super().get_response('index.html', scope)
            raise

if DIST.is_dir():
    app.mount('/', SPAFiles(directory=DIST, html=True), name='frontend')
