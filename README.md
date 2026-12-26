# Бот Банни: запуск и управление

## 1. Настройка бота в Telegram

1. В @BotFather отправьте `/newbot` и получите токен (если бот уже создан, пропустите).
2. `/setprivacy` → выберите бота → **Disable**.
3. Добавьте бота в группу (если он там уже был, удалите и добавьте заново).
4. Создайте ключ Groq: https://console.groq.com/keys

## 2. Подготовка сервера (один раз)

```bash
apt update && apt install -y docker.io docker-compose-v2 git
mkdir -p /root/mybot/data
git init --bare -b main /root/bot.git

cat > /root/bot.git/hooks/post-receive << 'HOOK'
#!/bin/sh
set -e
git --work-tree=/root/mybot --git-dir=/root/bot.git checkout -f main
cd /root/mybot
docker compose up -d --build
docker image prune -f
HOOK
chmod +x /root/bot.git/hooks/post-receive
```

## 3. Файл .env на сервере

```bash
nano /root/mybot/.env
```

```
BOT_TOKEN=токен_из_BotFather
GROQ_API_KEY=ключ_из_console.groq.com
GROQ_MODEL=openai/gpt-oss-120b
```

Третья строка необязательна. Без кавычек и пробелов вокруг `=`.

```bash
chmod 600 /root/mybot/.env
```

## 4. Переход со службы systemd (если она ещё есть)

Сначала создайте `.env`, затем:

```bash
systemctl disable --now debatebot
cp /root/mybot/bot.db /root/mybot/data/ 2>/dev/null || true
rm /etc/systemd/system/debatebot.service
systemctl daemon-reload
```

## 5. Первый запуск (на своём компьютере)

Распакуйте `banny_project.zip`, откройте терминал в этой папке:

```bash
git init -b main
git add .
git commit -m "Banny в Docker"
git remote add server root@45.15.142.182:/root/bot.git
git push server main
```

Если Git просит представиться:

```bash
git config --global user.name "Имя"
git config --global user.email "you@example.com"
```

## 6. Обновление бота

Меняйте код на своём компьютере, затем:

```bash
git add .
git commit -m "что изменил"
git push server main
```

Сервер сам пересоберёт и перезапустит бота. Правки кода прямо на сервере следующий push затрёт.

## 7. Управление на сервере

```bash
cd /root/mybot
docker compose ps               # состояние
docker compose logs --tail 30   # последние строки лога
docker compose logs -f          # лог в реальном времени, выход Ctrl+C
docker compose restart          # перезапуск
docker compose stop             # остановить
docker compose up -d            # запустить; также после изменения .env
docker compose up -d --build    # пересобрать после изменения кода
df -h                           # свободное место
docker system df                # сколько занимает Docker
docker builder prune -f         # очистить кэш сборки
```

## 8. Команды в Telegram

| Команда | Что делает |
|---|---|
| `/help` | что умеет бот |
| `/quiet` | замолчать и не записывать; переписка чата удаляется |
| `/talk` | снова говорить |
| `/off` | не читать мои сообщения; сохранённые удаляются |
| `/on` | снова читать |

Позвать бота: «Банни», «Banny», «бот» или ответ (reply) на его сообщение.
Пример: «Банни, кто едет на дачу завтра?»

## 9. Переписка

Хранится в `/root/mybot/data/bot.db` до 7 дней, не больше 500 сообщений на чат. Часть отправляется в Groq. Предупредите участников.

Резервная копия базы:

```bash
cd /root/mybot
docker compose stop
cp data/bot.db ~/bot-backup.db
docker compose start
```

## 10. Частые ошибки

| Ошибка | Что делать |
|---|---|
| `TokenValidationError`, `Unauthorized` | проверить `BOT_TOKEN` в `.env` |
| `KeyError: 'GROQ_API_KEY'` | добавить ключ в `.env` |
| `401` от Groq | проверить ключ Groq |
| `429` от Groq | лимит исчерпан, подождать |
| `400` от Groq | проверить название модели в `GROQ_MODEL` |
| `Conflict` | запущена вторая копия бота, остановить её |
| `env file .env not found` | создать `/root/mybot/.env` |
| `git push` прошёл, а бот не обновился | прочитать вывод push после строк `remote:` |
| Бот молчит в группе | проверить privacy mode и `/talk` |

Токен и ключи никому не присылайте и не добавляйте в Git. Если токен утёк: `/revoke` в @BotFather.