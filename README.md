
## Локальный запуск

1. **Склонируйте репозиторий:**
   ```bash
   git clone <ссылка-на-репозиторий>
   cd <директория-проекта>
   ```

2. **Создайте и активируйте виртуальное окружение:**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

3. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Переменные окружения:**
   Переименуйте файл `.env.example` в `.env` и заполните его данными для подключения к вашему серверу PostgreSQL:
   ```env
   SECRET_KEY=your-secret-key
   DEBUG=True
   DB_NAME=your_db_name
   DB_USER=your_db_user
   DB_PASSWORD=your_db_password
   DB_HOST=127.0.0.1
   DB_PORT=5432
   ```

5. **Примените миграции:**
   ```bash
   python manage.py migrate
   ```

6. **Запустите локальный сервер разработки:**
   ```bash
   python manage.py runserver
   ```
   Откройте `http://localhost:8000/` в браузере.

---

## Деплой проекта (Nginx + Gunicorn)

Ниже представлена пошаговая инструкция по развертыванию приложения Django на Linux-сервере (например, Ubuntu) с использованием Nginx и Gunicorn.

### 1. Настройка Gunicorn

Создайте файл службы (сервиса) systemd для Gunicorn:
```bash
sudo nano /etc/systemd/system/gunicorn.service
```

Добавьте следующую конфигурацию (замените `/path/to/project`, `your_user` и `your_group` на ваши реальные значения):

```ini
[Unit]
Description=gunicorn daemon for Django JSON Importer
After=network.target

[Service]
User=your_user
Group=your_group
WorkingDirectory=/path/to/project
EnvironmentFile=/path/to/project/.env
ExecStart=/path/to/project/venv/bin/gunicorn \
          --access-logfile - \
          --workers 3 \
          --bind unix:/path/to/project/django_app.sock \
          config.wsgi:application

[Install]
WantedBy=multi-user.target
```

Запустите сервис и добавьте его в автозагрузку:
```bash
sudo systemctl start gunicorn
sudo systemctl enable gunicorn
```

### 2. Настройка Nginx

Создайте новый файл конфигурации серверного блока для Nginx:
```bash
sudo nano /etc/nginx/sites-available/django_app
```

Вставьте следующую конфигурацию (не забудьте указать ваш `your_domain_or_IP` и путь к проекту `/path/to/project`):

```nginx
server {
    listen 80;
    server_name your_domain_or_IP;

    location = /favicon.ico { access_log off; log_not_found off; }

    # Раздача статических файлов
    location /static/ {
        root /path/to/project;
    }

    # Проксирование всех остальных запросов к Gunicorn
    location / {
        include proxy_params;
        proxy_pass http://unix:/path/to/project/django_app.sock;
    }
}
```

Активируйте сайт и проверьте конфигурацию на ошибки:
```bash
sudo ln -s /etc/nginx/sites-available/django_app /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx
```
