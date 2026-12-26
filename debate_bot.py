import asyncio
import logging
import os
import random
import time
from datetime import datetime

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import JOIN_TRANSITION, ChatMemberUpdatedFilter, Command, CommandStart
from aiogram.types import (BotCommand, BotCommandScopeAllGroupChats,
                           BotCommandScopeAllPrivateChats, ChatMemberUpdated, Message)
from openai import AsyncOpenAI

from config import (ANSWER, ANECDOTE, CHANCE, CLEANUP_INTERVAL, COMMANDS, CONTEXT_CHARS,
                    FALLBACK, HELP, JOKE, JOKE_CHANCE, MENU, MODEL, NAME, PAUSE,
                    REFUSAL, REPLY_PAUSE, SMART, SMART_CHANCE, STATE_TTL, TZ)
from db import Store

dp = Dispatcher()
last_auto, last_answer = {}, {}
_last_prune = time.monotonic()
store = None


def prune_states(now):
    global _last_prune
    if now - _last_prune < CLEANUP_INTERVAL:
        return
    _last_prune = now
    for state in (last_auto, last_answer):
        for key in [k for k, v in state.items() if now - v > STATE_TTL]:
            del state[key]


@dp.my_chat_member(ChatMemberUpdatedFilter(JOIN_TRANSITION),
                   F.chat.type.in_({"group", "supergroup"}))
async def added(event: ChatMemberUpdated, bot: Bot):
    await store.change("DELETE FROM quiet WHERE chat_id=?", event.chat.id)
    await bot.send_message(event.chat.id, "Здарова, Демоны!")


@dp.message(CommandStart())
@dp.message(Command("help"))
async def show_help(message: Message):
    await message.answer(HELP, reply_markup=MENU if message.chat.type == "private" else None)


@dp.message(Command("off"))
async def off(message: Message):
    ids = (message.chat.id, message.from_user.id)
    await store.change("INSERT OR IGNORE INTO muted VALUES (?, ?)", *ids)
    await store.change("DELETE FROM messages WHERE chat_id=? AND user_id=?", *ids)
    await message.answer("Ваши сообщения больше не читаю, сохранённые удалил. Вернуть: /on")


@dp.message(Command("on"))
async def on(message: Message):
    await store.change("DELETE FROM muted WHERE chat_id=? AND user_id=?",
                       message.chat.id, message.from_user.id)
    await message.answer("Вы снова в игре.")


@dp.message(Command("quiet"))
async def quiet(message: Message):
    await store.change("INSERT OR IGNORE INTO quiet VALUES (?)", message.chat.id)
    await store.change("DELETE FROM messages WHERE chat_id=?", message.chat.id)
    await message.answer("Молчу и не записываю, переписку удалил. Разбудить: /talk")


@dp.message(Command("talk"))
async def talk(message: Message):
    await store.change("DELETE FROM quiet WHERE chat_id=?", message.chat.id)
    await message.answer("Здарова, я вернулся!")


@dp.message(F.chat.type == "private")
async def private(message: Message):
    await message.answer(HELP, reply_markup=MENU)


@dp.message(F.chat.type.in_({"group", "supergroup"}), F.text, ~F.text.startswith("/"))
async def chatter(message: Message, bot: Bot, ai: AsyncOpenAI):
    chat_id, user = message.chat.id, message.from_user
    if await store.found("SELECT 1 FROM quiet WHERE chat_id=?", chat_id):
        return
    if await store.found("SELECT 1 FROM muted WHERE chat_id=? AND user_id=?", chat_id, user.id):
        return
    await store.save(chat_id, user.id, user.first_name, message.text)

    reply_to = message.reply_to_message
    to_bot = bool(reply_to and reply_to.from_user and reply_to.from_user.id == bot.id)
    to_bot = to_bot or bool(NAME.search(message.text))
    now = time.monotonic()
    prune_states(now)
    if to_bot:
        if now - last_answer.get(chat_id, -REPLY_PAUSE) < REPLY_PAUSE:
            await message.reply("Не так быстро дорогой, попробуй чуть позже.")
            return
    elif now - last_auto.get(chat_id, -PAUSE) < PAUSE or random.random() > CHANCE:
        return
    if not await store.take_quota():
        if to_bot:
            await message.reply("На сегодня мой лимит кончился.")
        return

    if to_bot:
        last_answer[chat_id] = now
        system = ANSWER
        context = await store.transcript(chat_id, max(500, CONTEXT_CHARS - len(system)))
        context += f"\n\nСейчас {datetime.now(TZ):%d.%m %H:%M}. Обращается {user.first_name}."
    else:
        last_auto[chat_id] = now
        r = random.random()
        system = SMART if r < SMART_CHANCE else (ANECDOTE if r < SMART_CHANCE + JOKE_CHANCE else JOKE)
        context = await store.transcript(chat_id, max(500, 1500 - len(system)))

    try:
        response = await ai.chat.completions.create(
            model=MODEL, max_completion_tokens=1500, reasoning_effort="low",
            temperature=0.3 if to_bot else 1.1,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": context}],
        )
        text = (response.choices[0].message.content or "").strip()
    except Exception:
        logging.exception("Ошибка API модели")
        await store.refund_quota()
        if to_bot:
            await message.reply("Не смог ответить, попробуй чуть позже.")
        return
    if REFUSAL.search(text):
        logging.warning("Модель refused: %s", text[:120])
        await store.refund_quota()
        if to_bot:
            await message.reply(random.choice(FALLBACK))
        return
    if not text or (not to_bot and "SKIP" in text.upper()):
        await store.refund_quota()
        return
    await store.save(chat_id, bot.id, "Банни", text)
    if to_bot:
        await message.reply(text[:2000])
    else:
        await message.answer(text[:1000])


@dp.errors()
async def errors(update: types.Update, exception: Exception):
    logging.exception("Ошибка обработки обновления", exc_info=exception)
    return True


async def main():
    global store
    store = Store(os.environ.get("DB_PATH") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "bot.db"))
    try:
        async with (Bot(os.environ["BOT_TOKEN"]) as bot,
                    AsyncOpenAI(api_key=os.environ["GROQ_API_KEY"],
                                base_url="https://api.groq.com/openai/v1",
                                timeout=30.0, max_retries=0) as ai):
            commands = [BotCommand(command=c, description=d) for c, d in COMMANDS]
            for scope in (BotCommandScopeAllPrivateChats(), BotCommandScopeAllGroupChats()):
                await bot.set_my_commands(commands, scope=scope)
            await dp.start_polling(bot, ai=ai, close_bot_session=False)
    finally:
        store.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
