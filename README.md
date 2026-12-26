# Шпаргалка по боту Банни

## Что умеет

- При добавлении в новую группу здоровается: «Здарова, Демоны!»
- Иногда сам вставляет шутки и анекдоты.
- Отзывается на «Банни», «Banny», «бот» и на ответ (reply) ему.
- Отвечает по переписке: «Банни, кто едет на дачу завтра?»
- В личке показывает меню команд.

## Команды в Telegram

| Команда | Что делает |
|---|---|
| `/help` | что умеет бот |
| `/quiet` | замолчать и не записывать; переписка чата удаляется |
| `/talk` | снова говорить |
| `/off` | не читать мои сообщения; сохранённые удаляются |
| `/on` | снова читать |

## Настройка в @BotFather

`/setprivacy` → выбрать бота → **Disable**. Если бот уже был в группе, удалите его и добавьте заново.

## Переписка и приватность

Бот хранит сообщения в `/root/mybot/bot.db` до 7 дней, не больше 500 на чат. Часть переписки отправляется в Groq. Предупредите участников. Сообщения, написанные до запуска этой версии, боту недоступны.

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

Чтобы выбрать модель побольше, добавьте туда же:

```
Environment=GROQ_MODEL=openai/gpt-oss-120b
```

Настройки в начале `debate_bot.py`:

| Настройка | Что меняет |
|---|---|
| `TZ` | часовой пояс чата |
| `CHANCE` | вероятность самовольной реплики |
| `PAUSE` | пауза между самовольными репликами, сек. |
| `JOKE_CHANCE` | доля анекдотов |
| `REPLY_PAUSE` | пауза между ответами на обращения, сек. |
| `DAY_LIMIT` | запросов к модели в сутки |
| `KEEP_DAYS`, `KEEP_MESSAGES` | сколько хранить переписку |
| `CONTEXT_CHARS` | сколько истории видит модель |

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
| `NameError: name 're'` | на сервере неверная копия файла, загрузить заново |
| Бот молчит в группе | проверить privacy mode и `/talk`; часть сообщений он пропускает намеренно |

Токен и ключи никому не присылайте. Если токен утёк, выпустите новый командой `/revoke` в @BotFather.