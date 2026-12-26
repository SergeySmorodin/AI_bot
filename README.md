# Шпаргалка по боту-болтуну

## Команды в Telegram

| Команда | Что делает |
|---|---|
| `/quiet` | бот замолкает в этом чате |
| `/talk` | бот снова говорит |
| `/off` | не читать мои сообщения |
| `/on` | снова читать |

Бот сам иногда вставляет шутки. Если ответить ему (reply), он отзовётся. Для этого в @BotFather отключите privacy mode (`/setprivacy` → Disable) и заново добавьте бота в группу.

## Управление ботом на сервере

```bash
systemctl start debatebot     # запустить
systemctl stop debatebot      # остановить
systemctl restart debatebot   # перезапустить
systemctl status debatebot    # состояние
systemctl enable debatebot    # включить автозапуск
systemctl disable debatebot   # выключить автозапуск
```

## Логи

```bash
journalctl -u debatebot -n 30 --no-pager   # последние 30 строк
journalctl -u debatebot -f                 # в реальном времени, выход Ctrl+C
```

## Файлы

```bash
cd /root/mybot
ls
nano debate_bot.py            # сохранить Ctrl+O, Enter; выйти Ctrl+X
systemctl restart debatebot
```

Загрузить новую версию (на своём компьютере):

```bash
scp debate_bot.py root@45.15.142.182:/root/mybot/
```

## Библиотеки

```bash
/root/mybot/venv/bin/pip install aiogram openai
```

## Ключи и настройки

```bash
nano /etc/systemd/system/debatebot.service
systemctl daemon-reload
systemctl restart debatebot
```

Нужные строки в разделе `[Service]`:

```
Environment=BOT_TOKEN=токен_из_BotFather
Environment=GROQ_API_KEY=ключ_из_console.groq.com
```

Частота реплик задаётся в начале `debate_bot.py`: `CHANCE` (вероятность), `PAUSE` (пауза в секундах), `DAY_LIMIT` (запросов в сутки).

## Частые ошибки

| В логе или в чате | Что делать |
|---|---|
| `TokenValidationError` | проверить формат токена в файле службы |
| `Unauthorized` от Telegram | взять действующий токен в @BotFather |
| `Conflict` | остановить вторую копию бота |
| `KeyError: 'GROQ_API_KEY'` | добавить ключ в файл службы |
| `401` от Groq | проверить ключ Groq |
| `429` от Groq | исчерпан лимит, подождать |
| `ModuleNotFoundError: openai` | установить библиотеки |
| Бот молчит в группе | проверить privacy mode и `/talk`; часть сообщений он пропускает намеренно |

Токен и ключи никому не присылайте. Если токен утёк, выпустите новый командой `/revoke` в @BotFather.