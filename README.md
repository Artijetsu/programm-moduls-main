# Flaskr

## Запуск в Windows (PyCharm или CMD)

1. Откройте корневую папку проекта — ту, где лежат `flaskr/`, `instance/` и `requirements.txt`.
2. Откройте терминал в этой папке.
3. Создайте виртуальное окружение (один раз):
   ```bat
   py -m venv .venv
   ```
4. Активируйте его:
   ```bat
   .venv\Scripts\activate
   ```
5. Установите зависимости:
   ```bat
   python -m pip install -r requirements.txt
   ```
6. Подготовьте базу данных. Для новой базы выполните `flask --app flaskr init-db`. Если база уже содержит данные, используйте `flask --app flaskr migrate-db`.
7. Запустите сайт: `flask --app flaskr run --debug`
8. Откройте `http://127.0.0.1:5000` в браузере. Остановка — `Ctrl+C`.

`init-db` не удаляет существующие таблицы и данные. Зарегистрируйтесь на странице Register, войдите и создайте публикацию.

## PyCharm

Выберите `.venv` в `Settings → Project → Python Interpreter`, затем выполните команды установки и запуска в терминале PyCharm.
