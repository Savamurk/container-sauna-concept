# Баня из морского контейнера

[Открыть концепт на GitHub Pages](https://savamurk.github.io/container-sauna-concept/)

Геометрия разреза, схемы и подписей берётся из `layout/geometry.py`. Чтобы пересобрать обе проекции плана, запусти `python layout/draw_plan.py` в окружении с Pillow. Перспективный разрез рендерится через Blender Python: `python layout/render.py <путь к PNG>` в окружении с `bpy`. Графика на сайте лежит в `docs/assets`.

Шаблон страницы лежит в `index.template.html`. После его правки или изменения CSS запусти `python build.py`. Скрипт обновляет размеры и хеши CSS-файлов в `docs/index.html`. GitHub Pages публикует папку `docs` ветки `main`. Визуальные решения и исходные размеры описаны в `DESIGN.md`.
